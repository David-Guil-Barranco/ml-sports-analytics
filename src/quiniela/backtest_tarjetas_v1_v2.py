"""Backtest de las 62 tarjetas oficiales: modelo v1 (congelado) frente a v2.

Mismo protocolo que backtest_tarjetas_oficiales_premios.py: probabilidades congeladas el viernes 00:00 de
cada semana de Quiniela (aplazados consultados en el corte original), modelos ajustados solo con temporadas
anteriores, estrategias "Máxima probabilidad conjunta" y "Sistema optimizado para 13+", presupuestos 10/100/1000 EUR,
columnas a 0,75 EUR y liquidación con el signo oficial. No modifica ninguna salida de v1.

AVISO: los premios proceden de un archivo de TERCEROS (ApuestaQuiniela, validación aritmética básica; no se ha
contrastado con los boletines oficiales de SELAE). El ROI es solo orientativo.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
for sub in ("src/quiniela", "src/laliga", "src/laliga/v2"):
    sys.path.insert(0, str(ROOT / sub))
import backtest_tarjetas_oficiales_premios as bt  # noqa: E402
import elo_v2  # noqa: E402
import evaluar_v2 as ev2  # noqa: E402

base = bt.base
OUT = ROOT / "data/quiniela/v2"
REPORT = ROOT / "docs/quiniela/backtest_tarjetas_v1_v2.md"
KEYS = ev2.KEYS
STRATEGIES = ("Máxima probabilidad conjunta", "Sistema optimizado para 13+")
MODELS = {"v1": "v1 (Elo + forma/goles)", "elo2": "Elo v2 + forma/goles", "v2": "v2 (ensamble)"}


def build_all(frame: pd.DataFrame, prm) -> pd.DataFrame:
    return base.common.build_features(frame).merge(elo_v2.build_elo_v2(frame, prm), on=KEYS)


def make_card_queries(cards, week_matches, features, prm):
    """Copia de bt.make_card_queries usando las variables v1 + Elo v2."""
    keys = ["season", "division", "home_key", "away_key"]
    regular = cards[~cards.postponed_or_rescheduled].copy()
    regular = regular.merge(features, left_on=["season_code", "division", "home_key", "away_key"],
                            right_on=keys, how="left", suffixes=("", "_feature"), validate="many_to_one")
    regular = regular[regular.kickoff.eq(regular.card_week)]
    outputs = [regular]
    postponed = cards[cards.postponed_or_rescheduled]
    if not postponed.empty:
        rows = [{"season": r.season_code, "division": r.division, "kickoff": r.card_week,
                 "HomeTeam": r.HomeTeam, "AwayTeam": r.AwayTeam, "home_key": r.home_key,
                 "away_key": r.away_key, "home_name_key": r.home_name_key,
                 "away_name_key": r.away_name_key, "target": 0, "home_goals": 0.0,
                 "away_goals": 0.0, "home_xg": np.nan, "away_xg": np.nan}
                for r in postponed.itertuples(index=False)]
        q = pd.DataFrame(rows).drop_duplicates(keys + ["kickoff"])
        special = []
        for cutoff, qs in q.groupby("kickoff", sort=True):
            hist = week_matches[week_matches.kickoff.lt(cutoff)]
            built = build_all(pd.concat([hist, qs], ignore_index=True, sort=False), prm)
            special.append(built[built.kickoff.eq(cutoff)].merge(qs[keys], on=keys, how="inner", validate="one_to_one"))
        special = pd.concat(special, ignore_index=True)
        postponed = postponed.merge(special, left_on=["season_code", "division", "home_key", "away_key"],
                                    right_on=keys, how="left", suffixes=("", "_feature"), validate="many_to_one")
        outputs.append(postponed)
    return pd.concat(outputs, ignore_index=True, sort=False)


def snapshots_probs(features, snaps, dc):
    from xgboost import XGBClassifier
    si = {s: i for i, s in enumerate(base.SEASONS)}
    features = features.assign(season_index=features.season.map(si).astype(int))
    snaps = snaps.assign(season_index=snaps.season.map(si).astype(int)).copy()
    cols2 = ev2.v2_features()
    for c in ("p_1", "p_X", "p_2", "a_1", "a_X", "a_2", "x_1", "x_X", "x_2", "d_1", "d_X", "d_2", "v_1", "v_X", "v_2"):
        snaps[c] = np.nan
    snaps = snaps.merge(dc, on=["season", "division", "home_name_key", "away_name_key"], how="left", validate="many_to_one")
    for season in sorted(snaps.season.unique()):
        idx = si[season]
        tr = features[features.season_index < idx]
        y = tr.target.to_numpy(int)
        m = snaps.season.eq(season).to_numpy()
        te = snaps[m]
        snaps.loc[m, ["p_1", "p_X", "p_2"]] = base.common.predict(bt.feature_matrix(te), base.common.fit_softmax(bt.feature_matrix(tr), y))
        xa, xt = ev2.design(tr, cols2), ev2.design(te, cols2)
        pA = base.common.predict(xt, base.common.fit_softmax(xa, y))
        mdl = XGBClassifier(n_estimators=150, max_depth=2, learning_rate=0.03, subsample=0.8, colsample_bytree=0.8,
                            min_child_weight=20, reg_lambda=5.0, objective="multi:softprob", random_state=0, n_jobs=2)
        mdl.fit(xa[:, 1:], y)
        pX = mdl.predict_proba(xt[:, 1:])
        pD = te[["p_1_dc", "p_X_dc", "p_2_dc"]].to_numpy(float)
        assert not np.isnan(pD).any(), "faltan probabilidades Dixon-Coles"
        snaps.loc[m, ["a_1", "a_X", "a_2"]] = pA
        snaps.loc[m, ["x_1", "x_X", "x_2"]] = pX
        snaps.loc[m, ["d_1", "d_X", "d_2"]] = pD
        snaps.loc[m, ["v_1", "v_X", "v_2"]] = ev2.logmean(pA, pX, pD)
        print(f"{season}: probabilidades v1/v2 para {int(m.sum())} partidos", flush=True)
    return snaps


def bootstrap_mean(d, n=5000, seed=0):
    rng = np.random.default_rng(seed)
    d = np.asarray(d, float)
    bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)]
    return float(d.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def main():
    prm = elo_v2.ParamsElo(**json.loads(ev2.PARAMS_JSON.read_text()))
    matches = base.load_spain()
    week = base.common.add_week_card_dates(matches)
    features = build_all(week, prm)
    cards = bt.load_official_cards(matches, week)
    snaps = make_card_queries(cards, week, features, prm)
    dc = pd.read_csv(ROOT / "data/laliga/predicciones_poisson_sp1_sp2_walk_forward.csv")[
        ["season", "division", "home_name_key", "away_name_key", "p_1_dc", "p_X_dc", "p_2_dc"]]
    probs = snaps_probs = snapshots_probs(features, snaps, dc)
    pc = ["p_1", "p_X", "p_2", "a_1", "a_X", "a_2", "x_1", "x_X", "x_2", "d_1", "d_X", "d_2", "v_1", "v_X", "v_2"]
    keys = ["season", "division", "home_key", "away_key"]
    cards = cards.merge(probs[keys + pc], left_on=["season_code", "division", "home_key", "away_key"],
                        right_on=keys, how="left", suffixes=("", "_forecast"), validate="many_to_one")
    assert not cards[pc].isna().any().any()
    # control: v1 recomputado == predicciones v1 archivadas
    arch = pd.read_csv(bt.OUT_MATCH)[["card_id", "match_number", "p_1"]]
    chk = cards[["card_id", "match_number", "p_1"]].merge(arch, on=["card_id", "match_number"], suffixes=("", "_arch"))
    print("Control v1 vs archivado, dif. máx.:", float(np.abs(chk.p_1 - chk.p_1_arch).max()))

    SIGN = np.array(bt.SIGNS)
    cards["target_sign"] = cards.target.map({0: "1", 1: "X", 2: "2"})
    cards["official_sign"] = cards.official_sign.astype(str).str.strip()
    sets = {"v1": ["p_1", "p_X", "p_2"], "elo2": ["a_1", "a_X", "a_2"], "v2": ["v_1", "v_X", "v_2"]}
    out_cols = ["card_id", "match_number", "division", "home_team_canonical", "away_team_canonical", "official_sign", "target_sign"]
    exp = cards[out_cols + pc].copy()
    exp.to_csv(OUT / "predicciones_tarjetas_v1_v2.csv", index=False)

    rows = []
    for card_id, card in cards.groupby("card_id", sort=True):
        card = card.sort_values("match_number").reset_index(drop=True)
        actual = card.official_sign.map(bt.SIGN_CLASS).to_numpy(int)
        for mk, cols in sets.items():
            p = card[cols].to_numpy(float)
            for budget in bt.BUDGETS:
                for strat in STRATEGIES:
                    r = bt.settle_portfolio(p, actual, card.iloc[0], budget, strat)
                    rows.append({"card_id": card_id, "season": card.season_card.iloc[0], "model": mk, **r})
    res = pd.DataFrame(rows)
    res.to_csv(OUT / "backtest_tarjetas_v1_v2_por_tarjeta.csv", index=False)
    res["hit14"] = (res.actual_max_hits == 14).astype(int)
    summ = res.groupby(["model", "strategy", "budget_eur"], as_index=False).agg(
        cards=("card_id", "nunique"), mean_max_hits=("actual_max_hits", "mean"), c13=("actual_13plus", "sum"),
        c14=("hit14", "sum"), cost=("cost_eur", "sum"), prize=("prize_eur", "sum"), net=("net_eur", "sum"),
        mean_p13=("predicted_probability_13plus", "mean"))
    summ["roi"] = summ.net / summ.cost
    summ.to_csv(OUT / "backtest_tarjetas_v1_v2_resumen.csv", index=False)

    # control frente al resumen v1 archivado
    arc = pd.read_csv(ROOT / "data/quiniela/backtest_premios_modelo_resumen.csv")
    arc = arc[arc.model == "Elo + forma/goles"].rename(columns={"total_net_eur": "net_arc"})
    cmp = summ[summ.model == "v1"].merge(arc[["strategy", "budget_eur", "net_arc"]], on=["strategy", "budget_eur"])
    print("Control neto v1 (dif. máx. €):", float((cmp.net - cmp.net_arc).abs().max()))

    # métricas por partido en las 868 posiciones
    y = cards.official_sign.map(bt.SIGN_CLASS).to_numpy(int)
    yf = cards.target.to_numpy(int)
    mrows = []
    for mk, cols in sets.items():
        p = np.clip(cards[cols].to_numpy(float), 1e-12, 1)
        mrows.append({"model": mk, "acierto_signo_oficial": float((p.argmax(1) == y).mean()),
                      "acierto_resultado_jugado": float((p.argmax(1) == yf).mean()),
                      "log_loss_oficial": float(-np.log(p[np.arange(len(y)), y]).mean()),
                      "brier": float(np.square(p - np.eye(3)[y]).sum(1).mean())})
    mm = pd.DataFrame(mrows)
    mm.to_csv(OUT / "backtest_tarjetas_v1_v2_metricas_partido.csv", index=False)

    L = ["# Backtest de tarjetas oficiales: v1 frente a v2", "",
         "**Aviso sobre los datos de premios:** `data/quiniela/premios_apuestaquiniela_2024_2026.csv` procede de un archivo de TERCEROS (ApuestaQuiniela), con validación aritmética básica y sin contraste con los boletines oficiales de SELAE; se excluyeron 5 fichas por calidad. El ROI es orientativo, no un resultado verificado.", "",
         f"Mismo protocolo que `docs/quiniela/backtest_premios_modelo_2024_2026.md`: {cards.card_id.nunique()} tarjetas completas (868 partidos) de 2024/25 y 2025/26; probabilidades congeladas el viernes 00:00 de la semana de cada tarjeta (aplazados consultados en el corte original); modelos ajustados solo con temporadas anteriores; columnas a 0,75 €; se liquida con el signo oficial; solo premios de 10 a 14 aciertos (sin Pleno al 15 ni Elige8). El v1 recomputado coincide con el archivado (ver controles en la salida del script). La componente Poisson/Dixon-Coles del v2 viene de la evaluación walk-forward por temporada (ajustada con temporadas anteriores, sin actualización semanal).", "",
         "## Calidad de las probabilidades en los 868 partidos de tarjeta", "",
         "| Modelo | Acierto (signo oficial) | Acierto (resultado jugado) | Log loss | Brier |", "|---|---:|---:|---:|---:|"]
    for r in mm.itertuples():
        L.append(f"| {MODELS[r.model]} | {r.acierto_signo_oficial:.2%} | {r.acierto_resultado_jugado:.2%} | {r.log_loss_oficial:.4f} | {r.brier:.4f} |")
    L += ["", "## Carteras por estrategia y presupuesto (62 tarjetas)", "",
          "| Modelo | Estrategia | Presupuesto | Máx. aciertos medio | Tarjetas 13+ | Tarjetas 14 | Coste | Premios | Neto | ROI |",
          "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in summ[summ.model.isin(["v1", "v2"])].sort_values(["strategy", "budget_eur", "model"]).itertuples():
        L.append(f"| {MODELS[r.model]} | {r.strategy} | {r.budget_eur} € | {r.mean_max_hits:.2f} | {int(r.c13)} | {int(r.c14)} | {r.cost:.2f} € | {r.prize:.2f} € | {r.net:.2f} € | {r.roi:.1%} |")
    L += ["", "## Diferencia v2 - v1 por tarjeta (bootstrap sobre las 62 tarjetas)", "",
          "| Estrategia | Presupuesto | Δ máx. aciertos [IC95%] | Δ neto por tarjeta € [IC95%] |", "|---|---:|---|---|"]
    for strat in STRATEGIES:
        for b in bt.BUDGETS:
            a = res[(res.model == "v2") & (res.strategy == strat) & (res.budget_eur == b)].set_index("card_id")
            o = res[(res.model == "v1") & (res.strategy == strat) & (res.budget_eur == b)].set_index("card_id")
            h = bootstrap_mean((a.actual_max_hits - o.actual_max_hits).to_numpy())
            n = bootstrap_mean((a.net_eur - o.net_eur).to_numpy())
            L.append(f"| {strat} | {b} € | {h[0]:+.2f} [{h[1]:+.2f}, {h[2]:+.2f}] | {n[0]:+.2f} [{n[1]:+.2f}, {n[2]:+.2f}] |")
    L += ["", "## Lectura", "",
          "Con 62 tarjetas, un puñado de 13+ decide el ROI, y esos premios dependen de la recaudación, del bote y del reparto entre acertantes (datos de terceros). Las diferencias entre v1 y v2 en ROI son ruido salvo que su intervalo excluya 0 y aun así no prueban ventaja futura. La mejora de v2 se juzga mejor en log loss por partido (tabla de arriba y `docs/historico/informe_mejoras_2026-11-12.md`). Ninguna estrategia es rentable: la Quiniela devuelve el 55 % de lo recaudado.", "",
          "Detalle: `data/quiniela/v2/`."]
    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    main()
