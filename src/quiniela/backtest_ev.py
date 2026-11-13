"""Calibración del público estimado y backtest de carteras de máximo EV en las 62 tarjetas oficiales.

LIMITACIÓN CLAVE: el repositorio NO tiene los porcentajes de público por signo de las jornadas pasadas (solo resúmenes
agregados). Por eso el público se aproxima con q = softmax(gamma*log p + sesgo) y un factor kappa por categoría, ajustados para
reproducir el NÚMERO REAL DE ACERTANTES de cada categoría (14..10) en las 62 tarjetas. Es un backtest con público
ESTIMADO, no con los % reales de LAE: sirve para comprobar el motor de EV y estimar el orden de magnitud, no para demostrar
una ventaja. Los premios son los del archivo de TERCEROS (ApuestaQuiniela). Excluye Pleno al 15/Especial (no hay datos de
bote por tarjeta ni de los Pleno al 15).

Uso: python src/quiniela/backtest_ev.py   (reanuda desde data/quiniela/v2/backtest_ev_por_tarjeta.csv)
"""
from __future__ import annotations

import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/quiniela"))
import ev_quiniela as ev  # noqa: E402
import reglas_premios as rg  # noqa: E402

OUT = ROOT / "data/quiniela/v2"
PERCARD = OUT / "backtest_ev_por_tarjeta.csv"
CALIB = OUT / "calibracion_publico.json"
REPORT = ROOT / "docs/quiniela/backtest_ev.md"
BUDGETS = (10, 100, 1000)
MAXSEC = 150


def load():
    pr = pd.read_csv(OUT / "predicciones_tarjetas_v1_v2.csv")
    prizes = pd.read_csv(ROOT / "data/quiniela/premios_apuestaquiniela_2024_2026.csv", sep=";")
    prizes["card_id"] = prizes.season.astype(str) + "-J" + prizes.round_id.astype(str)
    cards = {}
    for cid, g in pr.groupby("card_id"):
        g = g.sort_values("match_number")
        row = prizes[prizes.card_id == cid]
        if row.empty:
            continue
        cards[cid] = {"p": g[["v_1", "v_X", "v_2"]].to_numpy(float), "r": g.official_sign.map({"1": 0, "X": 1, "2": 2}).to_numpy(int),
                      "prize": row.iloc[0]}
    return cards


def pubdist(p, th):
    z = th[0] * np.log(p) + np.array([0.0, th[1], th[2]])
    z -= z.max(1, keepdims=True)
    q = np.exp(z)
    return q / q.sum(1, keepdims=True)


def dist_aciertos(q, r):
    h = q[np.arange(14), r]
    d = np.zeros(15); d[0] = 1
    for x in h:
        d = d * (1 - x) + np.concatenate([[0], d[:-1]]) * x
    return d


def calibrar(cards):
    ids = sorted(cards)
    obs = np.array([[cards[c]["prize"][f"winners{k}"] for k in range(10, 15)] for c in ids], float)
    T = np.array([cards[c]["prize"]["bets"] for c in ids], float)

    def pred(th):
        out = np.zeros((len(ids), 5))
        for i, c in enumerate(ids):
            d = dist_aciertos(pubdist(cards[c]["p"], th), cards[c]["r"])
            out[i] = T[i] * d[10:15] * np.exp(th[3:8])
        return out

    def loss(th):
        return float(np.sum((np.log1p(pred(th)) - np.log1p(obs)) ** 2))

    best = None
    for g0 in (1.0, 1.4):
        r = minimize(loss, np.r_[g0, 0, 0, np.zeros(5)], method="Powell", options={"maxiter": 4000, "xtol": 1e-3, "ftol": 1e-6})
        if best is None or r.fun < best.fun:
            best = r
    th = best.x
    pr = pred(th)
    res = {"gamma": float(th[0]), "bias_X": float(th[1]), "bias_2": float(th[2]), "kappa": [float(np.exp(x)) for x in th[3:8]],
           "rmse_log": float(np.sqrt(np.mean((np.log1p(pr) - np.log1p(obs)) ** 2))),
           "corr_log_por_categoria": {int(k): float(np.corrcoef(np.log1p(pr[:, j]), np.log1p(obs[:, j]))[0, 1]) for j, k in enumerate(range(10, 15))},
           "ganadores_medios_obs": {int(k): float(obs[:, j].mean()) for j, k in enumerate(range(10, 15))},
           "ganadores_medios_pred": {int(k): float(pr[:, j].mean()) for j, k in enumerate(range(10, 15))},
           "n_tarjetas": len(ids), "theta": th.tolist()}
    # referencia: sin calibrar (gamma=1, sin sesgos, kappa=1)
    th0 = np.r_[1.0, 0, 0, np.zeros(5)]
    pr0 = pred(th0)
    res["rmse_log_sin_calibrar"] = float(np.sqrt(np.mean((np.log1p(pr0) - np.log1p(obs)) ** 2)))
    res["ganadores_medios_pred_sin_calibrar"] = {int(k): float(pr0[:, j].mean()) for j, k in enumerate(range(10, 15))}
    # factor de concentración del público: acertantes reales / predichos con público independiente q=p (k=10..14)
    res["escala_concentracion"] = [float(obs[:, j].mean() / pr0[:, j].mean()) for j in range(5)]
    return res


def liquidar(cols, r, prize):
    hits = (np.asarray(cols, np.int8) == r[None, :]).sum(1)
    pay = sum(int((hits == k).sum()) * float(prize[f"prize{k}_eur"]) for k in range(10, 15))
    return pay, int(hits.max())


def main():
    import json
    OUT.mkdir(parents=True, exist_ok=True)
    cards = load()
    cal = calibrar(cards)
    CALIB.write_text(json.dumps(cal, indent=1))
    th = np.array(cal["theta"])
    done = pd.read_csv(PERCARD) if PERCARD.exists() else pd.DataFrame()
    hechos = set(done.card_id) if len(done) else set()
    rows = done.to_dict("records") if len(done) else []
    t0 = time.time()
    for cid in sorted(cards):
        if cid in hechos:
            continue
        if time.time() - t0 > MAXSEC:
            print("Tiempo agotado; vuelve a ejecutar para continuar.", len(hechos), "/", len(cards)); break
        c = cards[cid]
        q = pubdist(c["p"], th)
        T = float(c["prize"]["bets"])
        m = ev.ModeloEV(c["p"], q, T, lam_escala=np.array(cal["kappa"]))
        for b in BUDGETS:
            n = int(b // rg.PRECIO_COLUMNA)
            cp, ce = ev.columnas_max_prob(m, n), ev.columnas_max_ev(m, n)
            for nombre, cols in (("max_prob", cp), ("max_ev", ce)):
                pay, mh = liquidar(cols, c["r"], c["prize"])
                evp = m.ev_exacto(cols) if b <= 100 else float(m.ev_columnas(cols).sum())
                rows.append({"card_id": cid, "budget": b, "estrategia": nombre, "columnas": len(cols), "coste": len(cols) * rg.PRECIO_COLUMNA,
                             "premio_real": pay, "max_aciertos": mh, "ev_modelo": evp})
        hechos.add(cid)
        pd.DataFrame(rows).to_csv(PERCARD, index=False)
    if len(hechos) < len(cards):
        print(f"Progreso {len(hechos)}/{len(cards)}"); return
    df = pd.DataFrame(rows)
    df["neto"] = df.premio_real - df.coste
    s = df.groupby(["budget", "estrategia"]).agg(tarjetas=("card_id", "nunique"), coste=("coste", "sum"), premio=("premio_real", "sum"),
                                                 ev_modelo=("ev_modelo", "sum"), max_aciertos=("max_aciertos", "mean")).reset_index()
    s["roi_real"] = s.premio / s.coste - 1
    s["roi_ev_modelo"] = s.ev_modelo / s.coste - 1
    s.to_csv(OUT / "backtest_ev_resumen.csv", index=False)
    rng = np.random.default_rng(0)
    L = ["# Backtest de carteras de máximo EV (público ESTIMADO)", "",
         "**Aviso de datos:** los premios y ganadores proceden del archivo de TERCEROS (ApuestaQuiniela); no hay porcentajes de público por signo de jornadas pasadas en el repositorio. El público se aproxima con un modelo ajustado al número real de acertantes por categoría (ver abajo). No se incluye Pleno al 15 / Categoría Especial. Resultado orientativo.", "",
         "## Calibración del público estimado", "",
         f"q = softmax(gamma*log p + sesgo), gamma = {cal['gamma']:.2f}, sesgo X = {cal['bias_X']:+.2f}, sesgo 2 = {cal['bias_2']:+.2f}; factores kappa (acertantes reales / predichos) para 14..10 aciertos: " + ", ".join(f"{k:.2f}" for k in cal["kappa"][::-1]) + ". "
         f"Error cuadrático medio en log(1+acertantes): {cal['rmse_log']:.2f} calibrado frente a {cal['rmse_log_sin_calibrar']:.2f} sin calibrar.", "",
         "| Categoría | Acertantes medios reales | Predichos calibrados | Predichos sin calibrar | Correlación (log) |", "|---|---:|---:|---:|---:|"]
    for k in (14, 13, 12, 11, 10):
        L.append(f"| {k} | {cal['ganadores_medios_obs'][k]:,.1f} | {cal['ganadores_medios_pred'][k]:,.1f} | {cal['ganadores_medios_pred_sin_calibrar'][k]:,.1f} | {cal['corr_log_por_categoria'][k]:.2f} |")
    L += ["", "Que el modelo con público independiente sin calibrar se desvíe de los acertantes reales confirma que el público real está más concentrado (correlacionado) que el supuesto independiente: sin calibrar, el EV de columnas casi modales estaría sobreestimado.", "",
          "## Resultado (62 tarjetas; premios reales; columnas a 0,75 €)", "",
          "| Presupuesto | Estrategia | Coste | Premios reales | ROI real | EV del modelo (ROI) | Máx. aciertos medio |", "|---:|---|---:|---:|---:|---:|---:|"]
    for r in s.itertuples():
        L.append(f"| {r.budget} € | {r.estrategia} | {r.coste:,.0f} € | {r.premio:,.0f} € | {r.roi_real:+.1%} | {r.roi_ev_modelo:+.1%} | {r.max_aciertos:.2f} |")
    L += ["", "## Diferencia max_ev - max_prob por tarjeta (bootstrap sobre tarjetas)", "", "| Presupuesto | Δ premio real por tarjeta € [IC95%] |", "|---:|---|"]
    for b in BUDGETS:
        a = df[(df.budget == b) & (df.estrategia == "max_ev")].set_index("card_id").premio_real
        o = df[(df.budget == b) & (df.estrategia == "max_prob")].set_index("card_id").premio_real
        d = (a - o).to_numpy()
        bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(5000)]
        L.append(f"| {b} € | {d.mean():+.2f} [{np.percentile(bs, 2.5):+.2f}, {np.percentile(bs, 97.5):+.2f}] |")
    L += ["", "## Lectura", "", "Ver la sección de conclusiones de `docs/quiniela/ev_pari_mutuel.md`. Un ROI real positivo en estas 62 tarjetas no se interpreta como ventaja salvo que se mantenga con públicos reales y fuera de muestra."]
    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    main()
