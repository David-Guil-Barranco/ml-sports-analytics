"""Conditional diagnostics for out-of-sample draw probabilities.

This is descriptive only: it does not fit a model or select a betting rule.
Predictions are already walk-forward forecasts; recent seasons have been
examined in previous reports and are explicitly flagged as non-pristine.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
PREDICTIONS = DATA / "predicciones_detector_empates_walk_forward.csv"
OUT = DATA / "diagnostico_condicional_x.csv"
OUT_DOUBLES = DATA / "diagnostico_condicional_x_dobles.csv"
REPORT = ROOT / "docs/laliga/diagnostico_condicional_x.md"
EXPOSED_SEASONS = {"21-22", "22-23", "23-24", "24-25", "25-26"}
MODELS = {
    "Elo + forma/goles": ("p_1", "p_X", "p_2"),
    "Dixon-Coles": ("p_1_dc", "p_X_dc", "p_2_dc"),
    "Detector X": ("p_1_detector", "p_X_detector", "p_2_detector"),
}


def ap_score(y: np.ndarray, p: np.ndarray) -> float:
    order = np.argsort(-p, kind="stable")
    ys = y[order]
    if ys.sum() == 0:
        return float("nan")
    return float((np.cumsum(ys) / np.arange(1, len(ys) + 1) * ys).sum() / ys.sum())


def bootstrap_rate_ci(grouped: pd.DataFrame, cluster_col: str, reps: int = 1200,
                      seed: int = 20261019) -> tuple[float, float]:
    """Cluster bootstrap CI for mean binary outcome, resampling match-weeks."""
    per_cluster = grouped.groupby(cluster_col, sort=False).agg(
        positives=("is_draw", "sum"), n=("is_draw", "size"))
    if len(per_cluster) < 2:
        return float("nan"), float("nan")
    pos = per_cluster.positives.to_numpy(float)
    n = per_cluster.n.to_numpy(float)
    rng = np.random.default_rng(seed)
    indexes = rng.integers(0, len(n), size=(reps, len(n)))
    estimates = pos[indexes].sum(axis=1) / n[indexes].sum(axis=1)
    return tuple(np.quantile(estimates, [0.025, 0.975]).tolist())


def bootstrap_mean_ci(grouped: pd.DataFrame, value_col: str, cluster_col: str,
                      reps: int = 1200, seed: int = 20261019) -> tuple[float, float]:
    """Cluster bootstrap CI for a mean, resampling match-weeks."""
    per_cluster = grouped.groupby(cluster_col, sort=False).agg(
        value_sum=(value_col, "sum"), n=(value_col, "size"))
    if len(per_cluster) < 2:
        return float("nan"), float("nan")
    values = per_cluster.value_sum.to_numpy(float)
    n = per_cluster.n.to_numpy(float)
    rng = np.random.default_rng(seed)
    indexes = rng.integers(0, len(n), size=(reps, len(n)))
    estimates = values[indexes].sum(axis=1) / n[indexes].sum(axis=1)
    return tuple(np.quantile(estimates, [0.025, 0.975]).tolist())


def main() -> None:
    frame = pd.read_csv(PREDICTIONS, low_memory=False)
    frame["kickoff"] = pd.to_datetime(frame.kickoff, errors="coerce")
    if frame.kickoff.isna().any():
        raise ValueError("Hay fechas kickoff inválidas.")
    frame = frame[frame.season.ne(frame.season.iloc[0])].copy()
    frame["is_draw"] = frame.target.eq(1).astype(int)
    frame["exposed_before"] = frame.season.isin(EXPOSED_SEASONS)
    frame["evaluation_period"] = np.where(
        frame.exposed_before,
        "21/22–25/26 (holdout ya examinado)",
        "hasta 20/21 (histórico)",
    )
    # Approximate league round/week block: Friday through Thursday, matching
    # the synthetic card windows already used in project backtests.
    date = frame.kickoff.dt.normalize()
    frame["week_block"] = date - pd.to_timedelta((date.dt.weekday - 4) % 7, unit="D")
    frame["goal_total"] = frame.lambda_home + frame.lambda_away
    # Source feature is Elo-difference / 400, not raw Elo points.
    frame["elo_diff_abs_points"] = frame.elo_abs.abs() * 400.0

    summaries: list[dict] = []
    bin_rows: list[dict] = []

    # Overall probability quality and modal-draw behavior by division/model.
    for (division, period), div in frame.groupby(["division", "evaluation_period"], sort=True):
        for model, (c1, cx, c2) in MODELS.items():
            p = div[[c1, cx, c2]].to_numpy(float)
            if not np.isfinite(p).all() or not np.allclose(p.sum(axis=1), 1, atol=1e-5):
                raise ValueError(f"Probabilidades inválidas: {division}, {model}")
            y = div.target.to_numpy(int)
            py = p[:, 1]
            modal_x = p.argmax(axis=1) == 1
            actual = y == 1
            summaries.append({
                "division": division, "period": period, "model": model, "n": len(div),
                "actual_draw_rate": actual.mean(), "mean_p_draw": py.mean(),
                "draw_logloss": -np.mean(actual * np.log(np.clip(py, 1e-12, 1))
                                          + (~actual) * np.log(np.clip(1-py, 1e-12, 1))),
                "draw_brier": np.mean((py - actual) ** 2),
                "draw_pr_auc": ap_score(actual, py),
                "draw_modal_rate": modal_x.mean(),
                "draw_precision_when_modal": actual[modal_x].mean() if modal_x.any() else np.nan,
                "draw_recall_when_modal": modal_x[actual].mean() if actual.any() else np.nan,
            })

    # Explanatory conditional bins for the baseline/current probability model.
    model = frame[[*MODELS["Elo + forma/goles"]]].to_numpy(float)
    frame["pX_base"] = model[:, 1]
    frame["p_non_draw_top"] = np.maximum(model[:, 0], model[:, 2])
    frame["gap_non_draw_minus_x"] = frame.p_non_draw_top - frame.pX_base
    frame["gap_1_2"] = (model[:, 0] - model[:, 2]).__abs__()
    frame["p_second_non_draw"] = np.minimum(model[:, 0], model[:, 2])
    frame["x_minus_second_non_draw"] = frame.pX_base - frame.p_second_non_draw
    frame["top_non_draw_sign"] = np.where(model[:, 0] >= model[:, 2], 0, 2)
    frame["hit_double_with_x"] = (
        frame.is_draw.eq(1) | (frame.target == frame.top_non_draw_sign)
    ).astype(int)
    frame["hit_double_12"] = frame.target.ne(1).astype(int)
    frame["double_hit_gain"] = frame.hit_double_with_x - frame.hit_double_12

    specs = {
        "P(X) modelo actual": ("pX_base", [-np.inf, .15, .20, .25, .30, .35, .40, np.inf],
                              ["<15%", "15–20%", "20–25%", "25–30%", "30–35%", "35–40%", "≥40%"]),
        "Goles esperados λ local+visitante": ("goal_total", [-np.inf, 2.2, 2.6, 3.0, np.inf],
                                              ["≤2.2", "2.2–2.6", "2.6–3.0", ">3.0"]),
        "Diferencia Elo absoluta (puntos)": ("elo_diff_abs_points", [-np.inf, 25, 50, 100, 175, np.inf],
                                             ["<25", "25–50", "50–100", "100–175", "≥175"]),
        "P(signo 1)-P(signo 2) absoluto": ("gap_1_2", [-np.inf, .05, .10, .20, .35, np.inf],
                                          ["<5 pp", "5–10 pp", "10–20 pp", "20–35 pp", "≥35 pp"]),
        "P(signo principal no-X)-P(X)": ("gap_non_draw_minus_x", [-np.inf, 0, .03, .05, .08, .15, np.inf],
                                         ["X modal", "0–3 pp", "3–5 pp", "5–8 pp", "8–15 pp", "≥15 pp"]),
        "P(X)-P(segundo entre 1 y 2), decisión de doble": (
            "x_minus_second_non_draw", [-np.inf, -.10, -.05, -.03, 0, .03, .05, .10, np.inf],
            ["≤−10 pp", "−10 a −5 pp", "−5 a −3 pp", "−3 a 0 pp", "0 a 3 pp", "3 a 5 pp", "5 a 10 pp", ">10 pp"]),
    }
    for division, div in frame.groupby("division", sort=True):
        for predictor, (col, edges, labels) in specs.items():
            bins = pd.cut(div[col], bins=edges, labels=labels, right=False,
                          include_lowest=True)
            for (period, label), g in div.assign(_bin=bins).groupby(
                    ["evaluation_period", "_bin"], observed=False, sort=False):
                if g.empty:
                    continue
                lo, hi = bootstrap_rate_ci(g, "week_block", seed=20261019 + len(bin_rows))
                if predictor == "P(X) modelo actual":
                    avg_p = g.pX_base.mean()
                else:
                    # This is descriptive calibration of the same forecast P(X)
                    # inside a feature slice; it does not claim the feature predicts X.
                    avg_p = g.pX_base.mean()
                # Compare outcomes after switching from baseline modal pick to X
                # only in the diagnostic bands where X is within 0–3/3–5/5–8 pp.
                baseline_hit = (g.target.to_numpy() == np.argmax(
                    g[["p_1", "p_X", "p_2"]].to_numpy(float), axis=1)).mean()
                x_hit = g.is_draw.mean()
                bin_rows.append({
                    "division": division, "grouping": predictor, "bin": str(label), "n": len(g),
                    "period": period,
                    "draw_rate": g.is_draw.mean(), "draw_rate_ci_low": lo, "draw_rate_ci_high": hi,
                    "mean_model_pX": avg_p, "calibration_error_actual_minus_predicted": g.is_draw.mean()-avg_p,
                    "baseline_modal_accuracy": baseline_hit, "always_X_accuracy": x_hit,
                    "mean_model_gain_X_double_vs_1_2": g.x_minus_second_non_draw.mean(),
                    "observed_hit_gain_X_double_vs_1_2": (
                        g.hit_double_with_x - g.hit_double_12
                    ).mean(),
                    "share_previously_exposed_seasons": g.exposed_before.mean(),
                })

    summary = pd.DataFrame(summaries)
    bins = pd.DataFrame(bin_rows)
    frame["double_condition"] = np.where(
        frame.x_minus_second_non_draw.gt(0), "P(X) > segundo signo 1/2",
        "P(X) ≤ segundo signo 1/2")
    double_rows = []
    for (division, period, condition), g in frame.groupby(
            ["division", "evaluation_period", "double_condition"], sort=True):
        lo, hi = bootstrap_mean_ci(g, "double_hit_gain", "week_block",
                                   seed=20261019 + len(double_rows))
        double_rows.append({
            "division": division, "period": period, "condition": condition, "n": len(g),
            "model_expected_hit_gain_pp": 100*g.x_minus_second_non_draw.mean(),
            "observed_hit_gain_pp": 100*g.double_hit_gain.mean(),
            "observed_hit_gain_ci_low_pp": 100*lo,
            "observed_hit_gain_ci_high_pp": 100*hi,
        })
    double_summary = pd.DataFrame(double_rows)
    summary.to_csv(OUT, index=False)
    bins_out = DATA / "diagnostico_condicional_x_tramos.csv"
    bins.to_csv(bins_out, index=False)
    double_summary.to_csv(OUT_DOUBLES, index=False)

    lines = [
        "# Diagnóstico condicional de la X",
        "",
        "Análisis descriptivo de probabilidades 1-X-2 ya generadas en walk-forward. No se reentrena el modelo, no se ajusta ningún umbral y no se elige una estrategia con estos resultados.",
        "",
        f"Se analizan {len(frame):,} partidos con pronósticos previos al partido en Primera y Segunda. La primera temporada disponible se excluye porque no hay temporadas previas para producir una evaluación walk-forward válida. Los intervalos del porcentaje real de empates usan bootstrap de bloques viernes–jueves (1.200 réplicas).",
        "",
        "**Cautela sobre el test:** las temporadas 2021/22–2025/26 ya aparecieron en backtests e informes anteriores; están incluidas para describir los patrones, pero no son un test independiente para seleccionar una nueva regla. Las próximas jornadas aún no evaluadas son la comprobación prospectiva más limpia.",
        "",
        "## Calidad global de P(X), separada por división",
        "",
        "PR-AUC se compara con la tasa base de empates de la división; Brier y log loss evalúan la probabilidad, mientras que la tasa modal indica con qué frecuencia X gana al argmax 1-X-2.",
        "",
        "| División | Periodo | Modelo | N | X real | media P(X) | Error medio | PR-AUC | Brier X | Log loss X | X modal | Precisión X modal | Recall X modal |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in summary.itertuples(index=False):
        precision = f"{r.draw_precision_when_modal:.2%}" if pd.notna(r.draw_precision_when_modal) else "—"
        lines.append(f"| {r.division} | {r.period} | {r.model} | {r.n:,} | {r.actual_draw_rate:.2%} | {r.mean_p_draw:.2%} | {r.mean_p_draw-r.actual_draw_rate:+.2%} | {r.draw_pr_auc:.3f} | {r.draw_brier:.4f} | {r.draw_logloss:.4f} | {r.draw_modal_rate:.2%} | {precision} | {r.draw_recall_when_modal:.2%} |")
    lines += ["", "## Empates por condiciones del partido (modelo Elo + forma/goles)", "",
              "La precisión modal de X se muestra como comparación descriptiva dentro de cada tramo; no significa que convenga cambiar a X en ese tramo. Los intervalos cuantifican la incertidumbre del porcentaje de empates observados, remuestreando semanas completas.", "",
              "| División | Periodo | Agrupación | Tramo | N | X real (IC95% por semana) | media P(X) | X real − P(X) | Acierto argmax | Acierto si siempre X | Ganancia esperada doble X vs 1+2 | Ganancia observada doble X vs 1+2 |",
              "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in bins.itertuples(index=False):
        ci = (f"{r.draw_rate_ci_low:.2%}–{r.draw_rate_ci_high:.2%}"
              if pd.notna(r.draw_rate_ci_low) and pd.notna(r.draw_rate_ci_high) else "—")
        lines.append(f"| {r.division} | {r.period} | {r.grouping} | {r.bin} | {r.n:,} | {r.draw_rate:.2%} ({ci}) | {r.mean_model_pX:.2%} | {r.calibration_error_actual_minus_predicted:+.2%} | {r.baseline_modal_accuracy:.2%} | {r.always_X_accuracy:.2%} | {r.mean_model_gain_X_double_vs_1_2:+.2%} | {r.observed_hit_gain_X_double_vs_1_2:+.2%} |")
    lines += ["", "## Qué doble es mejor para cada partido", "",
              "Si se busca maximizar la probabilidad de acertar ese partido con dos signos, el doble 1+2 cubre `P(1)+P(2)`. El doble que cubre el signo no empate más probable junto con X cubre `P(X)+max(P(1),P(2))`. La diferencia es exactamente `P(X)-min(P(1),P(2))`: se debe incluir X cuando esa diferencia es positiva. Esto no significa que X deba elegirse como signo único.", "",
              "| División | Periodo | Condición del modelo | Partidos | Ganancia esperada del doble X (pp) | Ganancia observada (pp, IC95% por semana) |",
              "|---|---|---|---:|---:|---:|"]
    for r in double_summary.itertuples(index=False):
        ci = (f"{r.observed_hit_gain_ci_low_pp:.2f}–{r.observed_hit_gain_ci_high_pp:.2f}"
              if pd.notna(r.observed_hit_gain_ci_low_pp) else "—")
        lines.append(f"| {r.division} | {r.period} | {r.condition} | {r.n:,} | {r.model_expected_hit_gain_pp:+.2f} | {r.observed_hit_gain_pp:+.2f} ({ci}) |")
    lines += ["", "## Cómo usar este diagnóstico", "",
              "1. Buscar descalibración condicional repetida y con muestra suficiente, no escoger el tramo que por casualidad favorece X.",
              "2. Si la calibración condicional es razonable pero PR-AUC apenas supera la tasa base, el límite es la capacidad de ordenar qué partidos acabarán empatados; un umbral de signo único no crea esa señal.",
              "3. La regla de elegir los dos signos con mayor probabilidad ya escoge automáticamente la mejor cobertura para acierto esperado de ese partido. La alternativa que fuerza X cuando queda cerca del segundo signo puede escoger una pareja con menor masa de probabilidad.",
              "4. Como las temporadas recientes se han consultado antes, cualquier umbral o regla que surja de este análisis debe validarse en jornadas futuras, sin reajustarse tras cada resultado.",
              "", f"Tablas completas: `{OUT.relative_to(ROOT)}`, `{bins_out.relative_to(ROOT)}` y `{OUT_DOUBLES.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(summary.to_string(index=False, formatters={
        "actual_draw_rate": "{:.2%}".format, "mean_p_draw": "{:.2%}".format,
        "draw_pr_auc": "{:.3f}".format, "draw_modal_rate": "{:.2%}".format,
    }))
    print(f"\nInforme: {REPORT}")
    print(f"Tramos: {bins_out}")


if __name__ == "__main__":
    main()
