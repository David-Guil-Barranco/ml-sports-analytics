"""v1 y v2 frente al mercado (probabilidades implícitas de la cuota media sin margen). Solo referencia.

Las cuotas NO son variables de ningún modelo. Football-Data no guarda la hora de captura de la cuota media,
así que el mercado es un benchmark orientativo (probablemente más informado que lo disponible el viernes).
Lee data/laliga/v2/predicciones_v2_walk_forward.csv (generado por evaluar_v2.py). Salida: docs/laliga/v2_vs_mercado.md
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src/laliga"))
sys.path.insert(0, str(ROOT / "src/laliga/v2"))
import evaluar_historico_sp1_sp2 as ev  # noqa: E402
from evaluar_v2 import KEYS, logloss  # noqa: E402

M1, M2 = "v1 (congelado)", "Ensamble Elo2 + XGB + DC"


def boot(d, w, n=5000, seed=0):
    rng = np.random.default_rng(seed)
    bs = [np.average(d[i], weights=w[i]) for i in (rng.integers(0, len(d), len(d)) for _ in range(n))]
    return float(np.average(d, weights=w)), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def main():
    pred = pd.read_csv(ROOT / "data/laliga/v2/predicciones_v2_walk_forward.csv", parse_dates=["kickoff"])
    names = ev.load_spain()[KEYS + ["HomeTeam", "AwayTeam"]]
    pred = pred.merge(names, on=KEYS, how="left").rename(columns={"HomeTeam": "home_team", "AwayTeam": "away_team"})
    mk = ev.market_probabilities()
    d = pred.merge(mk, on=["season", "division", "home_team", "away_team"], how="inner")
    y = d.target.to_numpy(int)
    P = {"Mercado": d[["m_1", "m_X", "m_2"]].to_numpy(float),
         "v1": d[[f"{M1}|p_{s}" for s in "1X2"]].to_numpy(float),
         "v2": d[[f"{M2}|p_{s}" for s in "1X2"]].to_numpy(float)}
    d["ll_m"], d["ll_v1"], d["ll_v2"] = [-np.log(np.clip(P[k][np.arange(len(y)), y], 1e-12, 1)) for k in ("Mercado", "v1", "v2")]
    L = ["# v1 y v2 frente al mercado", "",
         "Referencia solamente: las probabilidades del mercado son la cuota media de Football-Data con el margen quitado de forma proporcional. No son variable de ningún modelo. La hora de captura de la cuota media no está registrada, por lo que el mercado puede estar más informado (cierre) que lo disponible el viernes.", "",
         f"Partidos con cuotas: {len(d):,} de {len(pred):,}. Temporadas 2009/10-2025/26.", "",
         "## Totales", "", "| División | Partidos | Mercado | v1 | v2 | v1 - mercado | v2 - mercado [IC95% bootstrap temporadas] |", "|---|---:|---:|---:|---:|---:|---|"]
    for div in (None, "SP1", "SP2"):
        s = d if div is None else d[d.division == div]
        g = s.groupby("season").agg(m=("ll_m", "mean"), a=("ll_v1", "mean"), b=("ll_v2", "mean"), n=("ll_m", "size"))
        bb = boot((g.b - g.m).to_numpy(), g.n.to_numpy(float))
        L.append(f"| {div or 'Total'} | {len(s):,} | {s.ll_m.mean():.4f} | {s.ll_v1.mean():.4f} | {s.ll_v2.mean():.4f} | "
                 f"{s.ll_v1.mean() - s.ll_m.mean():+.4f} | {bb[0]:+.4f} [{bb[1]:+.4f}, {bb[2]:+.4f}] |")
    gap = (d.ll_v1.mean() - d.ll_m.mean())
    L += ["", f"La v2 cierra {100 * (1 - (d.ll_v2.mean() - d.ll_m.mean()) / gap):.0f} % de la distancia que v1 tenía con el mercado en log loss.", "",
          "## Log loss por división y temporada", "",
          "| Temporada | División | Partidos | Mercado | v1 | v2 | v2 - mercado |", "|---|---|---:|---:|---:|---:|---:|"]
    for (se, dv), g in d.groupby(["season", "division"]):
        L.append(f"| {se} | {dv} | {len(g)} | {g.ll_m.mean():.4f} | {g.ll_v1.mean():.4f} | {g.ll_v2.mean():.4f} | {g.ll_v2.mean() - g.ll_m.mean():+.4f} |")
    # mezcla con el mercado: peso de v2 elegido solo con temporadas previas
    w = ev.market_blend_weights(d.assign(p_1=P["v2"][:, 0], p_X=P["v2"][:, 1], p_2=P["v2"][:, 2]), ["p_1", "p_X", "p_2"])
    L += ["", "## ¿Aporta v2 algo al mercado?", "",
          "Peso óptimo de v2 en una mezcla log-lineal con el mercado, elegido solo con temporadas anteriores (0 = no añade nada):", "",
          ", ".join(f"{s}: {x:.2f}" for s, x in w), "",
          f"Peso medio: {np.mean([x for _, x in w]):.3f}."]
    out = ROOT / "docs/laliga/v2_vs_mercado.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:14]), "\n...\n", "\n".join(L[-6:]))


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    main()
