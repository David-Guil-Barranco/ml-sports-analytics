"""Diagnose runner-up probability calibration before and after top-k selection."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
PRED = DATA / "predicciones_detector_empates_walk_forward.csv"
OUT = DATA / "calibracion_segundo_signo_todos_y_tramos.csv"
SUMMARY = DATA / "calibracion_segundo_signo_resumen.csv"
K_GAPS = DATA / "sesgo_seleccion_dobles_por_k.csv"
REPORT = ROOT / "docs/laliga/experimento_detector_y_dobles.md"
EXPOSED = {"21-22", "22-23", "23-24", "24-25", "25-26"}


def season_bootstrap(df: pd.DataFrame, reps: int = 10000, seed: int = 20261019) -> tuple[float, float]:
    by_season = df.groupby("season", sort=False).agg(
        n=("hit", "size"), hit=("hit", "mean"), pred=("p_second", "mean"))
    if len(by_season) < 2:
        return np.nan, np.nan
    n = by_season.n.to_numpy(float)
    hit = by_season.hit.to_numpy(float)
    pred = by_season.pred.to_numpy(float)
    rng = np.random.default_rng(seed)
    ix = rng.integers(0, len(n), size=(reps, len(n)))
    delta = ((hit[ix] - pred[ix]) * n[ix]).sum(1) / n[ix].sum(1)
    return tuple(np.quantile(delta, [.025, .975]).tolist())


def main() -> None:
    df = pd.read_csv(PRED, low_memory=False)
    df["season_index"] = pd.to_numeric(df.season_index)
    df = df[df.season_index > df.season_index.min()].copy()
    df["period"] = np.where(df.season.isin(EXPOSED),
                            "21/22–25/26 (ya examinado)", "hasta 20/21")
    p = df[["p_1", "p_X", "p_2"]].to_numpy(float)
    ranking = np.argsort(-p, axis=1, kind="stable")
    df["p_second"] = np.take_along_axis(p, ranking[:, 1, None], axis=1).ravel()
    df["second_sign"] = ranking[:, 1]
    df["hit"] = df.target.to_numpy(int) == df.second_sign.to_numpy(int)

    rows = []
    for (division, period), g in df.groupby(["division", "period"], sort=True):
        lo, hi = season_bootstrap(g, seed=20261019 + len(rows))
        rows.append({"division": division, "period": period, "selection": "todos los partidos",
                     "p_second_mean": g.p_second.mean(), "hit_rate": g.hit.mean(),
                     "residual_pp": 100*(g.hit.mean()-g.p_second.mean()),
                     "ci_low_pp": 100*lo, "ci_high_pp": 100*hi, "matches": len(g),
                     "seasons": g.season.nunique()})
        # Quantile calibration shows whether global miscalibration varies by
        # p2 level, which can affect the ranking and not just its reported value.
        try:
            bins = pd.qcut(g.p_second, 5, duplicates="drop")
        except ValueError:
            bins = pd.cut(g.p_second, 5, duplicates="drop")
        for interval, b in g.groupby(bins, observed=False, sort=True):
            if b.empty:
                continue
            blo, bhi = season_bootstrap(b, seed=20261019 + len(rows))
            rows.append({"division": division, "period": period, "selection": f"p2 tramo {interval}",
                         "p_second_mean": b.p_second.mean(), "hit_rate": b.hit.mean(),
                         "residual_pp": 100*(b.hit.mean()-b.p_second.mean()),
                         "ci_low_pp": 100*blo, "ci_high_pp": 100*bhi, "matches": len(b),
                         "seasons": b.season.nunique()})
    out = pd.DataFrame(rows)
    out.to_csv(OUT, index=False)

    # Add an interpretable, independent-trials MDE reference. Clustering by
    # season makes real uncertainty wider; the empirical season bootstrap is
    # the main interval reported, this is only a rough planning calculation.
    mde_rows = []
    for division, g in df.groupby("division", sort=True):
        pbar = g.p_second.mean()
        for k, n in ((1, 450), (3, 1300)):
            se = np.sqrt(pbar*(1-pbar)/n)
            mde_rows.append({"division": division, "k_reference": k, "n_assumed": n,
                             "p_second_reference": pbar, "se_pp_independent": 100*se,
                             "mde95_pp_independent": 100*1.96*se,
                             "mde80power_pp_independent": 100*(1.96+.84)*se})
    mde = pd.DataFrame(mde_rows)
    # Store separately to avoid confusing an approximate planning bound with
    # empirical cluster-bootstrap confidence intervals.
    mde.to_csv(DATA / "potencia_experimento_segundo_signo.csv", index=False)

    k_gaps = pd.read_csv(K_GAPS)
    section = ["", "## Calibración del segundo signo antes de seleccionar partidos", "",
               "En cada partido se ordenan las tres probabilidades y se mide si el resultado real coincide con el signo rankeado segundo. La fila 'todos los partidos' separa la calibración general de la selección top-k. Los intervalos se remuestrean por temporada; los tramos de p2 sirven para detectar errores que cambien según la probabilidad secundaria.", "",
               "| División | Periodo | Selección | N | p2 media | acierto real | real−p2 (pp, IC95% por temporada) |",
               "|---|---|---:|---:|---:|---:|---:|"]
    for r in out.itertuples(index=False):
        section.append(f"| {r.division} | {r.period} | {r.selection} | {r.matches:,} | {r.p_second_mean:.2%} | {r.hit_rate:.2%} | {r.residual_pp:+.2f} ({r.ci_low_pp:+.2f}–{r.ci_high_pp:+.2f}) |")
    section += ["", "### Potencia aproximada del diagnóstico", "",
                "Referencia optimista de ensayos independientes (no contempla la correlación dentro de temporada); el bootstrap por temporada es el intervalo empírico. MDE 95% es el semiancho aproximado de un IC; MDE con 80% de potencia añade el requisito de potencia estadística.", "",
                "| División | k de referencia | n aprox. | Error típico (pp) | MDE 95% (pp) | MDE con 80% potencia (pp) |",
                "|---|---:|---:|---:|---:|---:|"]
    for r in mde.itertuples(index=False):
        section.append(f"| {r.division} | {r.k_reference} | {r.n_assumed:,} | {r.se_pp_independent:.2f} | {r.mde95_pp_independent:.2f} | {r.mde80power_pp_independent:.2f} |")
    text = REPORT.read_text(encoding="utf-8")
    marker = "## Sesgo de selección: k y tamaño del entrenamiento"
    if "## Calibración del segundo signo antes de seleccionar partidos" in text:
        text = text[:text.index("## Calibración del segundo signo antes de seleccionar partidos")].rstrip() + "\n"
    i = text.index(marker)
    text = text[:i] + "\n".join(section) + "\n\n" + text[i:]
    text = text.replace(
        "`data/laliga/cobertura_jornadas_reconstruidas.csv`.",
        "`data/laliga/cobertura_jornadas_reconstruidas.csv`, `data/laliga/calibracion_segundo_signo_todos_y_tramos.csv`, `data/laliga/potencia_experimento_segundo_signo.csv`.")
    REPORT.write_text(text, encoding="utf-8")
    print(out[out.selection.eq("todos los partidos")].to_string(index=False))
    print("\nMDE aproximado (sin clustering):")
    print(mde.to_string(index=False))
    print("\nIC de top-k por P2:")
    print(k_gaps.to_string(index=False))


if __name__ == "__main__":
    main()
