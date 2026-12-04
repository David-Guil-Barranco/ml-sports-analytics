"""Compara v1, v2 y el componente Dixon-Coles con fuentes externas, en SIGNO (1X2) y MARCADOR MODAL.

Fuentes (cada una se evalua sobre la INTERSECCION de partidos con v2 y se compara con v2 en esos mismos partidos):
  - Mercado medio (Avg/BbAv), Bet365, Pinnacle (PS*), Pinnacle cierre (PSC*), Mercado medio cierre (AvgC*): Football-Data.
  - SPI de FiveThirtyEight (data/externos/spi/spi_matches_espana_2016-2020.csv, instantanea hasta 2019/20).
Marcador modal: v1/v2 NO dan marcador; se usa el componente Dixon-Coles (lambda_home/away y rho de
data/laliga/predicciones_poisson_sp1_sp2_walk_forward.csv). SPI solo publica goles esperados (proj_score): se construye una
Poisson independiente con ellos (aproximacion). Las cuotas de Football-Data no incluyen marcador exacto.
IC95 %: bootstrap por temporada (remuestreo de temporadas completas, ponderado por partidos).

Uso (raiz):  python -I src/laliga/v2/comparar_modelos_publicos.py     Salida: docs/laliga/comparativa_modelos_<fecha>_tablas.md
"""
from __future__ import annotations

import datetime as dt
import difflib
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import gammaln

warnings.filterwarnings("ignore")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src/laliga"))
import evaluar_historico_sp1_sp2 as ev  # noqa: E402
import modelo_base as common  # noqa: E402

KEYS = ["kickoff", "division", "home_key", "away_key"]
V1, V2 = "v1 (congelado)", "Ensamble Elo2 + XGB + DC"
MAXG = 8
ODDS = {  # nombre -> juegos de columnas 1X2 (el primero completo de la temporada)
    "Mercado medio": [("AvgH", "AvgD", "AvgA"), ("BbAvH", "BbAvD", "BbAvA")],
    "Bet365": [("B365H", "B365D", "B365A")],
    "Pinnacle": [("PSH", "PSD", "PSA")],
    "Pinnacle cierre": [("PSCH", "PSCD", "PSCA")],
    "Mercado medio cierre": [("AvgCH", "AvgCD", "AvgCA")],
}


def cargar_cuotas() -> pd.DataFrame:
    filas = []
    for season in ev.SEASONS[1:]:
        for div in ("SP1", "SP2"):
            f = pd.read_csv(ev.input_path(div, season), encoding="latin-1").dropna(subset=["HomeTeam", "AwayTeam"])
            out = pd.DataFrame({"season": season, "division": div,
                                "home_key": "spain:" + f.HomeTeam.map(common.team_key),
                                "away_key": "spain:" + f.AwayTeam.map(common.team_key)})
            for nombre, juegos in ODDS.items():
                cols = next((c for c in juegos if set(c).issubset(f.columns)), None)
                if cols is None:
                    continue
                o = f[list(cols)].apply(pd.to_numeric, errors="coerce").to_numpy(float)
                with np.errstate(divide="ignore", invalid="ignore"):
                    inv = 1.0 / o
                    p = inv / inv.sum(axis=1, keepdims=True)
                for i, s in enumerate("1X2"):
                    out[f"{nombre}|{s}"] = p[:, i]
            filas.append(out)
    return pd.concat(filas, ignore_index=True).drop_duplicates(["season", "division", "home_key", "away_key"])


def grid_dc(lh: float, la: float, rho: float) -> np.ndarray:
    k = np.arange(MAXG + 1)
    pm = lambda r: np.exp(-r + k * np.log(max(r, 1e-8)) - gammaln(k + 1))  # noqa: E731
    g = np.outer(pm(lh), pm(la))
    if rho:
        g[0, 0] *= 1 - lh * la * rho
        g[0, 1] *= 1 + lh * rho
        g[1, 0] *= 1 + la * rho
        g[1, 1] *= 1 - rho
    return g / g.sum()


def moda(lh, la, rho=0.0):
    g = grid_dc(lh, la, rho)
    i, j = np.unravel_index(g.argmax(), g.shape)
    return int(i), int(j)


def cargar_spi(base: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Empareja por fecha y nombres, sin usar el resultado (evita fuga de información)."""
    s = pd.read_csv(ROOT / "data/externos/spi/spi_matches_espana_2016-2020.csv", parse_dates=["date"])
    s["division"] = s.league.map({"Spanish Primera Division": "SP1", "Spanish Segunda Division": "SP2"})
    s = s.dropna(subset=["division", "prob1", "probtie", "prob2"])
    b = base[["kickoff", "division", "home_key", "away_key"]].copy()
    b["fecha"] = b.kickoff.dt.normalize()
    b = b[b.fecha.between(s.date.min() - pd.Timedelta(days=1), s.date.max() + pd.Timedelta(days=1))]
    por_clave = {k: g for k, g in b.groupby("division")}
    nombre = lambda k: common.team_key(k.split(":", 1)[-1])  # noqa: E731
    sim = lambda a, c: difflib.SequenceMatcher(None, nombre(a), common.team_key(c)).ratio()  # noqa: E731
    res, usados = [], set()
    for r in s.itertuples():
        g = por_clave.get(r.division)
        if g is None:
            continue
        c = g[(g.fecha - r.date).abs() <= pd.Timedelta(days=1)]
        c = c[[idx not in usados for idx in c.index]]
        if c.empty:
            continue
        pares = [(sim(x.home_key, r.team1), sim(x.away_key, r.team2)) for x in c.itertuples()]
        pts = [a + b for a, b in pares]
        j = int(np.argmax(pts))
        if pts[j] < 1.55 or min(pares[j]) < 0.7:
            continue
        x = c.iloc[j]
        usados.add(c.index[j])
        res.append({"division": x.division, "home_key": x.home_key, "away_key": x.away_key, "kickoff": x.kickoff,
                    "SPI|1": r.prob1, "SPI|X": r.probtie, "SPI|2": r.prob2, "spi_l1": r.proj_score1, "spi_l2": r.proj_score2})
    # Fecha por nombres; la fecha tolerada es solo para diferencias de zona horaria.
    return pd.DataFrame(res), {"spi_filas": len(s), "spi_emparejadas": len(res),
                              "cobertura_spi_pct": 100 * len(res) / len(s) if len(s) else 0.0}


def metricas(P: np.ndarray, y: np.ndarray) -> dict:
    P = np.clip(P, 1e-12, 1)
    P = P / P.sum(axis=1, keepdims=True)
    oh = np.eye(3)[y]
    bins = np.minimum((P * 10).astype(int), 9).ravel()
    pf, of = P.ravel(), oh.ravel()
    ece = sum(abs(pf[bins == b].mean() - of[bins == b].mean()) * (bins == b).sum() for b in range(10) if (bins == b).any()) / len(pf)
    return {"ll": -np.log(P[np.arange(len(y)), y]), "br": np.square(P - oh).sum(axis=1),
            "ac": (P.argmax(axis=1) == y).astype(float), "ece": ece}


def ic_temporadas(df: pd.DataFrame, col: str, n=4000, seed=0):
    g = df.groupby("season").agg(v=(col, "mean"), n=(col, "size"))
    rng = np.random.default_rng(seed)
    m = len(g)
    est = [np.average(g.v.to_numpy()[i], weights=g.n.to_numpy()[i]) for i in (rng.integers(0, m, m) for _ in range(n))]
    return float(df[col].mean()), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))


def tabla(d, fuente, Pf, P2, mo_f, mo_2) -> list[str]:
    y = d.target.to_numpy(int)
    L = []
    for div in (None, "SP1", "SP2"):
        msk = np.ones(len(d), bool) if div is None else (d.division == div).to_numpy()
        if msk.sum() < 100:
            continue
        sub = d[msk].copy()
        fila = {}
        for nombre, P, mo in ((fuente, Pf, mo_f), ("v2", P2, mo_2)):
            m = metricas(P[msk], y[msk])
            sub["ll"], sub["br"], sub["ac"] = m["ll"], m["br"], m["ac"]
            fila[nombre] = (sub.ac.mean(), ic_temporadas(sub, "ll"), sub.br.mean(), m["ece"],
                            None if mo is None else float(np.nanmean(mo[msk])), m["ll"].copy())
        sub["dif"] = fila[fuente][5] - fila["v2"][5]
        di = ic_temporadas(sub, "dif")
        for nombre in (fuente, "v2"):
            a, ll, br, ece, mo, _ = fila[nombre]
            et = "v2 (mismos partidos)" if nombre == "v2" else nombre
            dif = "" if nombre == "v2" else f"{di[0]:+.4f} [{di[1]:+.4f}, {di[2]:+.4f}]"
            L.append(f"| {div or 'Total'} | {et} | {msk.sum():,} | {sub.season.nunique()} | {100 * a:.1f} % | "
                     f"{ll[0]:.4f} [{ll[1]:.4f}, {ll[2]:.4f}] | {br:.4f} | {ece:.4f} | "
                     f"{'n/d' if mo is None else f'{100 * mo:.1f} %'} | {dif} |")
    return L


def main():
    pred = pd.read_csv(ROOT / "data/laliga/v2/predicciones_v2_walk_forward.csv", parse_dates=["kickoff"])
    pred = pred.loc[:, ~pred.columns.duplicated()]
    base = ev.load_spain()
    pred = pred.merge(base[KEYS + ["home_goals", "away_goals"]], on=KEYS, how="left")
    dc = pd.read_csv(ROOT / "data/laliga/predicciones_poisson_sp1_sp2_walk_forward.csv", parse_dates=["kickoff"])
    pred = pred.merge(dc[KEYS + ["lambda_home", "lambda_away", "rho", "p_1_dc", "p_X_dc", "p_2_dc"]], on=KEYS, how="left")
    pred = pred.merge(cargar_cuotas(), on=["season", "division", "home_key", "away_key"], how="left")
    spi, cobertura_spi = cargar_spi(base)
    pred = pred.merge(spi, on=KEYS, how="left")
    hg, ag = pred.home_goals.to_numpy(float), pred.away_goals.to_numpy(float)

    def acierto_moda(a, b, rho=None):
        out = np.full(len(pred), np.nan)
        for i in range(len(pred)):
            if np.isfinite(a[i]) and np.isfinite(b[i]):
                mi, mj = moda(a[i], b[i], 0.0 if rho is None else rho[i])
                out[i] = float(mi == hg[i] and mj == ag[i])
        return out, [moda(a[i], b[i], 0.0 if rho is None else rho[i]) if np.isfinite(a[i]) else None for i in range(len(pred))]

    mod_dc, modas = acierto_moda(pred.lambda_home.to_numpy(float), pred.lambda_away.to_numpy(float), np.nan_to_num(pred.rho.to_numpy(float)))
    mod_spi, _ = acierto_moda(pred.spi_l1.to_numpy(float), pred.spi_l2.to_numpy(float))
    dist = pd.Series([f"{m[0]}-{m[1]}" for m in modas if m]).value_counts(normalize=True).head(4)
    cte10 = ((hg == 1) & (ag == 0)).astype(float)
    cte11 = ((hg == 1) & (ag == 1)).astype(float)

    cols = lambda n: [f"{n}|{s}" for s in "1X2"]  # noqa: E731
    P1 = pred[[f"{V1}|p_{s}" for s in "1X2"]].to_numpy(float)
    P2 = pred[[f"{V2}|p_{s}" for s in "1X2"]].to_numpy(float)
    PDC = pred[["p_1_dc", "p_X_dc", "p_2_dc"]].to_numpy(float)
    ok2 = np.isfinite(P2).all(axis=1)
    cab = ("| División | Fuente | Partidos | Temp. | Acierto signo | Log loss [IC95 %] | Brier | ECE | Acierto marcador modal | Δ log loss fuente - v2 [IC95 %] |\n"
           "|---|---|---:|---:|---:|---|---:|---:|---:|---|")
    L = [f"# Tablas de la comparativa de v2 con modelos y mercados públicos ({dt.date.today():%Y-%m-%d})", "",
         "Generado por `src/laliga/v2/comparar_modelos_publicos.py`. Cada bloque usa SOLO los partidos que tiene esa fuente y compara con v2 sobre exactamente esos partidos. "
         "IC95 % por bootstrap de temporadas (ponderado por partidos). ECE = error de calibración esperado (10 bins, tres signos agrupados). "
         "Δ log loss negativo = la fuente es mejor que v2.", "",
         "Marcador modal: v1/v2 no producen marcador; se usa el componente Dixon-Coles (lambdas y rho de `predicciones_poisson_sp1_sp2_walk_forward.csv`). "
         "SPI solo publica goles esperados (Poisson independiente aproximada). Football-Data no trae cuotas de marcador exacto ('n/d').", "",
         f"Partidos con predicción v2: {int(ok2.sum()):,}. Emparejado SPI por fecha y nombres (sin usar resultado): {cobertura_spi['spi_emparejadas']}/{cobertura_spi['spi_filas']} ({cobertura_spi['cobertura_spi_pct']:.1f} %). Marcador modal más frecuente del DC: "
         + ", ".join(f"{k} ({100 * v:.0f} %)" for k, v in dist.items()) + ".", ""]

    def bloque(titulo, mask, Pf, fuente, mo_f, nota=""):
        i = np.where(mask)[0]
        d = pred.iloc[i].reset_index(drop=True)
        L.extend([f"## {titulo}", ""] + ([nota, ""] if nota else []) + [cab] +
                 tabla(d, fuente, Pf[i], P2[i], None if mo_f is None else mo_f[i], mod_dc[i]) + [""])

    bloque("v1 frente a v2", ok2, P1, "v1", None)
    bloque("Dixon-Coles puro frente a v2", ok2 & np.isfinite(PDC).all(axis=1), PDC, "Dixon-Coles", mod_dc)
    for nombre in ODDS:
        if cols(nombre)[0] not in pred:
            continue
        P = pred[cols(nombre)].to_numpy(float)
        bloque(nombre, ok2 & np.isfinite(P).all(axis=1), P, nombre, None)
    Ps = pred[cols("SPI")].to_numpy(float)
    bloque("SPI de FiveThirtyEight (2016/17-2019/20)", ok2 & np.isfinite(Ps).all(axis=1), Ps, "SPI", mod_spi,
           "Pocas temporadas: el bootstrap por temporada es poco informativo (IC amplios).")
    y = pred.target.to_numpy(int)
    L += ["## Referencias de marcador modal (todos los partidos con predicción)", "",
          "| Predictor | Partidos | Acierto marcador |", "|---|---:|---:|",
          f"| Siempre 1-0 | {int(ok2.sum()):,} | {100 * np.nanmean(cte10[ok2]):.1f} % |",
          f"| Siempre 1-1 | {int(ok2.sum()):,} | {100 * np.nanmean(cte11[ok2]):.1f} % |"]
    mdc = ok2 & np.isfinite(mod_dc)
    L.append(f"| Dixon-Coles (modal) | {int(mdc.sum()):,} | {100 * np.nanmean(mod_dc[mdc]):.1f} % |")
    msp = ok2 & np.isfinite(mod_spi)
    L += [f"| Dixon-Coles (modal), solo partidos SPI | {int(msp.sum()):,} | {100 * np.nanmean(mod_dc[msp]):.1f} % |",
          f"| SPI (Poisson con proj_score) | {int(msp.sum()):,} | {100 * np.nanmean(mod_spi[msp]):.1f} % |", ""]
    msk = ok2.copy()
    for n in ("Mercado medio", "Pinnacle", "Pinnacle cierre"):
        msk &= np.isfinite(pred[cols(n)].to_numpy(float)).all(axis=1)
    L += ["## Intersección común: v1, v2, DC, Mercado medio, Pinnacle y Pinnacle cierre", "",
          "| Fuente | Partidos | Acierto | Log loss | Brier | ECE |", "|---|---:|---:|---:|---:|---:|"]
    if msk.sum():
        for nombre, P in (("v1", P1), ("v2", P2), ("Dixon-Coles", PDC)) + tuple((n, pred[cols(n)].to_numpy(float)) for n in ("Mercado medio", "Pinnacle", "Pinnacle cierre")):
            m_ = metricas(P[msk], y[msk])
            L.append(f"| {nombre} | {int(msk.sum()):,} | {100 * m_['ac'].mean():.1f} % | {m_['ll'].mean():.4f} | {m_['br'].mean():.4f} | {m_['ece']:.4f} |")
    L.append("")
    out = ROOT / f"docs/laliga/comparativa_modelos_{dt.date.today():%Y-%m-%d}_tablas.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    main()
