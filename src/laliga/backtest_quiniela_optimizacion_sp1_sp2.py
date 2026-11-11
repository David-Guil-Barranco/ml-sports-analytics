"""Chronological backtest of 14-sign Spanish-only synthetic Quiniela cards.

Each card uses 10 Primera matches and the first 4 Segunda matches in the same
Friday-to-Thursday window. This is deliberately not presented as an official
SELAE coupon: the historical coupon archive has no fully verified 14-match
SP1/SP2 cards. All predictions are frozen at the beginning of that window.
"""
from __future__ import annotations

from itertools import product
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
OUT = DATA / "backtest_quiniela_optimizacion_sp1_sp2_tarjetas.csv"
SUMMARY = DATA / "backtest_quiniela_optimizacion_sp1_sp2_resumen.csv"
SEASONAL = DATA / "backtest_quiniela_optimizacion_sp1_sp2_por_temporada.csv"
REPORT = ROOT / "docs/laliga/backtest_quiniela_optimizacion_sp1_sp2.md"
BUDGETS = (10, 100, 1000)
PRICE = 0.75
SIGNS = np.array(["1", "X", "2"])
HOLDOUT = {"21-22", "22-23", "23-24", "24-25", "25-26"}
DEVELOPMENT_PERIOD = "Desarrollo hasta 2020/21"
HOLDOUT_PERIOD = "Holdout 2021/22–2025/26"
BASE_FEATURES = ["elo_signed", "elo_abs", "goal_edge", "form_edge", "home_attack",
                 "away_attack", "home_defence", "away_defence", "experience"]

sys.path.insert(0, str(ROOT / "src/laliga"))
sys.path.insert(0, str(ROOT / "src/quiniela"))
import evaluar_historico_sp1_sp2 as base  # noqa: E402
import evaluar_poisson_walk_forward as goals  # noqa: E402
import evaluar_detector_empates as draw_model  # noqa: E402
import backtest_14_signos as quiniela  # noqa: E402
import backtest_dobles_empate as draw_allocator  # noqa: E402


def add_week_card_dates(matches: pd.DataFrame) -> pd.DataFrame:
    out = matches.copy()
    out["actual_kickoff"] = pd.to_datetime(out.kickoff)
    # Week begins Friday at 00:00, before its first scheduled league fixture.
    match_date = out.actual_kickoff.dt.normalize()
    out["card_week"] = match_date - pd.to_timedelta(
        (match_date.dt.weekday - 4) % 7, unit="D"
    )
    out["kickoff"] = out.card_week
    return out.sort_values(["kickoff", "actual_kickoff", "division", "home_name_key"]).reset_index(drop=True)


def prepare_probabilities() -> tuple[pd.DataFrame, pd.DataFrame]:
    matches = base.load_spain()
    week_matches = add_week_card_dates(matches)
    features = base.common.build_features(week_matches)
    features["season_index"] = features.season.map({s: i for i, s in enumerate(base.SEASONS)}).astype(int)
    features = features.rename(columns={"kickoff": "card_week"})

    key = ["season", "division", "home_key", "away_key"]
    actual_dates = week_matches[key + ["actual_kickoff", "card_week"]].drop_duplicates(key)
    features = features.merge(actual_dates, on=key + ["card_week"], how="left", validate="one_to_one")
    if features.actual_kickoff.isna().any():
        raise ValueError("No se pudieron recuperar las fechas originales de algunos partidos")

    divisions = ("SP1", "SP2")
    dummies = np.column_stack([(features.division == d).to_numpy(float) for d in divisions])
    x_full = np.column_stack([np.ones(len(features)), features[BASE_FEATURES].to_numpy(float), dummies])
    x_elo = np.column_stack([np.ones(len(features)), features[["elo_signed", "elo_abs"]].to_numpy(float), dummies])
    base_oos = []
    for season_index, season in enumerate(base.SEASONS[1:], start=1):
        train = features.season_index.lt(season_index).to_numpy()
        test = features.season_index.eq(season_index).to_numpy()
        model = base.common.fit_softmax(x_full[train], features.loc[train, "target"].to_numpy(int))
        p = base.common.predict(x_full[test], model)
        part = features.loc[test].copy().reset_index(drop=True)
        part[["p_1", "p_X", "p_2"]] = p
        part["season_index"] = season_index
        base_oos.append(part)
        print(f"Probabilidades card-aware Elo+forma {season}: {len(part):,} partidos")
    pred = pd.concat(base_oos, ignore_index=True)

    # Goal-model forecasts were already generated chronologically by season,
    # trained only on prior seasons. They therefore cannot see a same-card score.
    goal_pred = pd.read_csv(goals.OUT)
    goal_pred["season_index"] = goal_pred.season.map({s: i for i, s in enumerate(base.SEASONS)}).astype(int)
    pred = pred.merge(
        goal_pred[key + ["p_1_poisson", "p_X_poisson", "p_2_poisson", "p_1_dc", "p_X_dc", "p_2_dc",
                         "lambda_home", "lambda_away"]],
        on=key, how="left", validate="one_to_one",
    )
    if pred[["p_1_poisson", "p_X_poisson", "p_2_poisson", "p_1_dc", "p_X_dc", "p_2_dc"]].isna().any().any():
        raise ValueError("Faltan predicciones Poisson/Dixon-Coles en el cruce")

    pred["abs_p1_p2_gap"] = (pred.p_1 - pred.p_2).abs()
    pred["goal_total"] = pred.lambda_home + pred.lambda_away
    pred["goal_gap"] = (pred.lambda_home - pred.lambda_away).abs()
    pred["division_SP1"] = pred.division.eq("SP1").astype(float)
    pred["division_SP2"] = pred.division.eq("SP2").astype(float)
    detector_features = draw_model.NUMERIC_FEATURES + ["abs_p1_p2_gap", "goal_total", "goal_gap",
                                                        "division_SP1", "division_SP2"]
    pred["p_X_detector"] = pred.p_X
    pred["p_1_detector"] = pred.p_1
    pred["p_2_detector"] = pred.p_2
    for season_index in sorted(pred.season_index.unique()):
        test = pred.season_index.eq(season_index)
        train = pred.season_index.lt(season_index)
        if int(train.sum()) < 500:
            continue
        fitted = draw_model.fit_logistic(pred.loc[train, detector_features].to_numpy(float),
                                         pred.loc[train, "target"].eq(1).to_numpy(float))
        p_draw = draw_model.predict_logistic(pred.loc[test, detector_features].to_numpy(float), fitted)
        non_draw = np.maximum(pred.loc[test, "p_1"].to_numpy() + pred.loc[test, "p_2"].to_numpy(), 1e-12)
        pred.loc[test, "p_X_detector"] = p_draw
        pred.loc[test, "p_1_detector"] = (1 - p_draw) * pred.loc[test, "p_1"].to_numpy() / non_draw
        pred.loc[test, "p_2_detector"] = (1 - p_draw) * pred.loc[test, "p_2"].to_numpy() / non_draw
    return pred, matches


def synthetic_cards(matches: pd.DataFrame) -> list[tuple[str, pd.Timestamp, pd.DataFrame]]:
    dated = matches.copy()
    dated["actual_kickoff"] = pd.to_datetime(dated.kickoff)
    match_date = dated.actual_kickoff.dt.normalize()
    dated["card_week"] = match_date - pd.to_timedelta(
        (match_date.dt.weekday - 4) % 7, unit="D"
    )
    cards = []
    for (season, week), group in dated.groupby(["season", "card_week"], sort=True):
        # The first season initializes Elo/form history and has no strictly
        # prior-season probability forecast, so it cannot enter an OOS card test.
        if season not in base.SEASONS[1:]:
            continue
        first = group[group.division.eq("SP1")]
        second = group[group.division.eq("SP2")].sort_values(
            ["actual_kickoff", "home_name_key", "away_name_key"], kind="stable")
        if len(first) != 10 or len(second) < 4:
            continue
        selected = pd.concat([first, second.head(4)], ignore_index=True)
        if len(selected) != 14:
            continue
        card_id = f"{season}-{week:%Y%m%d}"
        cards.append((card_id, week, selected))
    return cards


def max_hits(columns: list[tuple[int, ...]], actual: np.ndarray) -> int:
    matrix = np.asarray(columns, dtype=np.int8)
    return int((matrix == actual[None, :]).sum(axis=1).max())


def build_ticket(probs: np.ndarray, model_name: str, strategy: str, budget: int):
    cap = int(budget // PRICE)
    if strategy == "Sencillas por probabilidad conjunta":
        columns = quiniela.best_additional_columns(probs, cap, set())
    else:
        marks, nlines, _ = quiniela.choose_system_13plus(probs, cap)
        if strategy == "Dobles priorizan empate":
            p_draw = probs[:, 1]
            marks, nlines, _, _ = draw_allocator.target_system(probs, p_draw, cap)
        columns = quiniela.expand_system(marks)
        if strategy == "Múltiple P13+ + extras greedy":
            # Each added column maximizes its exact marginal probability mass
            # for 13+ within a candidate pool; this optimizes the whole
            # portfolio's covered outcome set rather than ranking columns by
            # their standalone joint probability.
            extras, _ = quiniela.greedy_additional_columns_13plus(
                probs, cap - nlines, set(columns)
            )
        else:
            extras = quiniela.best_additional_columns(probs, cap - nlines, set(columns))
        columns.extend(extras)
    return columns


def wilson(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if total == 0:
        return 0.0, 0.0
    p = successes / total
    den = 1 + z*z/total
    center = (p + z*z/(2*total)) / den
    radius = z * np.sqrt(p*(1-p)/total + z*z/(4*total*total)) / den
    return max(0.0, center-radius), min(1.0, center+radius)


def main() -> None:
    predictions, matches = prepare_probabilities()
    cards = synthetic_cards(matches)
    print(f"Tarjetas sintéticas completas 10 SP1 + 4 SP2: {len(cards)}")
    key = ["season", "division", "home_key", "away_key"]
    indexed = predictions.set_index(key, drop=False)
    model_columns = {
        "Elo + forma/goles": ["p_1", "p_X", "p_2"],
        "Poisson independiente": ["p_1_poisson", "p_X_poisson", "p_2_poisson"],
        "Dixon-Coles": ["p_1_dc", "p_X_dc", "p_2_dc"],
        "Detector de empates": ["p_1_detector", "p_X_detector", "p_2_detector"],
    }
    strategies = ("Sencillas por probabilidad conjunta", "Múltiple P13+ + extras greedy",
                  "Dobles priorizan empate")
    rows = []
    for card_id, week, raw_card in cards:
        first_pred = indexed.loc[
            [(r.season, r.division, r.home_key, r.away_key) for r in raw_card.itertuples(index=False)]
        ].reset_index(drop=True)
        if len(first_pred) != 14:
            continue
        actual = raw_card.target.to_numpy(int)
        for model_name, cols in model_columns.items():
            probs = first_pred[cols].to_numpy(float)
            p_actual = probs[np.arange(14), actual]
            low20_count = int((p_actual < 0.20).sum())
            # Per-match chance that the eventual sign belongs to the model's
            # sub-20% outcomes, then Poisson-binomial probability of >=2 such
            # outcomes in this 14-match card.
            q_low20 = np.where(probs < 0.20, probs, 0.0).sum(axis=1)
            distribution = np.array([1.0])
            for q in q_low20:
                distribution = np.convolve(distribution, [1.0 - q, q])
            p_two_low20 = float(distribution[2:].sum())
            for budget in BUDGETS:
                for strategy in strategies:
                    ticket = build_ticket(probs, model_name, strategy, budget)
                    hits = max_hits(ticket, actual)
                    rows.append({
                        "card_id": card_id, "season": raw_card.season.iloc[0],
                        "card_week": week.date().isoformat(), "model": model_name,
                        "strategy": strategy, "budget": budget, "columns": len(ticket),
                        "cost_eur": len(ticket) * PRICE, "max_hits": hits,
                        "hit_13plus": int(hits >= 13), "hit_14": int(hits == 14),
                        "actual_draws": int((actual == 1).sum()),
                        "actual_signs_below20": low20_count,
                        "model_expected_signs_below20": float(q_low20.sum()),
                        "model_p_2plus_signs_below20": p_two_low20,
                    })
        if len(rows) and len(cards) and len(rows) % (len(model_columns)*len(BUDGETS)*len(strategies)*25) == 0:
            print(f"Evaluadas {len(rows)//(len(model_columns)*len(BUDGETS)*len(strategies))}/{len(cards)} tarjetas")

    result = pd.DataFrame(rows)
    result.to_csv(OUT, index=False)
    aggregates = []
    for period, subset in ((DEVELOPMENT_PERIOD, result[~result.season.isin(HOLDOUT)]),
                           (HOLDOUT_PERIOD, result[result.season.isin(HOLDOUT)]),
                           ("Total OOS", result)):
        for (model_name, strategy, budget), group in subset.groupby(["model", "strategy", "budget"], sort=True):
            lo13, hi13 = wilson(int(group.hit_13plus.sum()), len(group))
            lo14, hi14 = wilson(int(group.hit_14.sum()), len(group))
            aggregates.append({
                "periodo": period, "model": model_name, "strategy": strategy, "budget": budget,
                "cards": len(group), "cost_eur": group.cost_eur.sum(),
                "mean_max_hits": group.max_hits.mean(), "cards_13plus": int(group.hit_13plus.sum()),
                "rate_13plus": group.hit_13plus.mean(), "wilson_13_lo": lo13, "wilson_13_hi": hi13,
                "cards_14": int(group.hit_14.sum()), "rate_14": group.hit_14.mean(),
                "wilson_14_lo": lo14, "wilson_14_hi": hi14,
            })
    summary = pd.DataFrame(aggregates)
    summary.to_csv(SUMMARY, index=False)
    seasonal = result.groupby(["season", "model", "strategy", "budget"], sort=True).agg(
        cards=("hit_13plus", "size"), cost_eur=("cost_eur", "sum"),
        mean_max_hits=("max_hits", "mean"), cards_13plus=("hit_13plus", "sum"),
        rate_13plus=("hit_13plus", "mean"), cards_14=("hit_14", "sum"),
        rate_14=("hit_14", "mean"),
    ).reset_index()
    seasonal.to_csv(SEASONAL, index=False)

    lines = ["# Optimización de la Quiniela con tarjetas sintéticas de Primera y Segunda", "",
             f"Se evaluaron {len(cards)} tarjetas cronológicas completas de 14 signos (10 SP1 + 4 SP2). La base histórica oficial de Quiniela no tiene tarjetas completas con 14 partidos verificables solo SP1/SP2: ninguna de 1.106 tarjetas revisadas alcanza cobertura completa y el máximo verificado es 9. Para medir 13/14 sin contaminarlo con partidos de otras competiciones, se forma cada tarjeta sintética con todos los 10 partidos de Primera y los 4 primeros partidos de Segunda por fecha/hora dentro de la misma ventana viernes–jueves.", "",
             f"Predicción estrictamente temporal: cada semana se congela el estado de todos los equipos antes del primer partido de la ventana, sin usar resultados tempranos de esa misma tarjeta. Los modelos se entrenan con temporadas anteriores; {HOLDOUT_PERIOD.removeprefix('Holdout ')} se reserva como holdout y no se usa para elegir estrategias. No se usan cuotas. El test informa aciertos de tarjetas sintéticas, no premios ni ROI de SELAE.", "",
             "Estrategias comparadas: (1) comprar sencillas de mayor probabilidad conjunta; (2) cartera que asigna dobles/triples para maximizar P(13+) y añade sencillas por su ganancia marginal exacta de cobertura en un conjunto candidato; (3) alternativa heurística que prioriza empates. La búsqueda de columnas complementarias es greedy y usa un conjunto candidato limitado; no enumera las 3^14 columnas posibles. Las tres estrategias consumen el máximo de columnas permitido por el presupuesto, a 0,75 € cada una.", "",
             "Modelos: Elo+forma/goles (features reconstruidas al inicio de cada semana), Poisson independiente y Dixon-Coles (walk-forward por temporada, sin resultados de la temporada objetivo), y detector de empates reentrenado por temporada con pronósticos históricos OOS.", "",
             f"## {HOLDOUT_PERIOD}", "",
             "| Modelo | Estrategia | Presupuesto | Tarjetas | Máx. aciertos medio | Tarjetas 13+ | % 13+ (IC95%) | Tarjetas 14 | % 14 (IC95%) | Gasto simulado |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    hold = summary[summary.periodo.eq(HOLDOUT_PERIOD)]
    for r in hold.itertuples(index=False):
        lines.append(f"| {r.model} | {r.strategy} | {r.budget} € | {r.cards} | {r.mean_max_hits:.2f} | {r.cards_13plus} | {r.rate_13plus:.2%} ({r.wilson_13_lo:.2%}–{r.wilson_13_hi:.2%}) | {r.cards_14} | {r.rate_14:.2%} ({r.wilson_14_lo:.2%}–{r.wilson_14_hi:.2%}) | {r.cost_eur:.2f} € |")
    lines += ["", "## Total de temporadas fuera de muestra", "",
              "| Modelo | Estrategia | Presupuesto | Tarjetas | Máx. aciertos medio | Tarjetas 13+ | % 13+ (IC95%) | Tarjetas 14 | % 14 (IC95%) |", "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    total = summary[summary.periodo.eq("Total OOS")]
    for r in total.itertuples(index=False):
        lines.append(f"| {r.model} | {r.strategy} | {r.budget} € | {r.cards} | {r.mean_max_hits:.2f} | {r.cards_13plus} | {r.rate_13plus:.2%} ({r.wilson_13_lo:.2%}–{r.wilson_13_hi:.2%}) | {r.cards_14} | {r.rate_14:.2%} ({r.wilson_14_lo:.2%}–{r.wilson_14_hi:.2%}) |")
    lines += ["", "## Cómo interpretar el resultado", "",
              f"La comparación principal es el holdout ({HOLDOUT_PERIOD}): si un selector gana en temporadas usadas para desarrollar pero no en este periodo, no lo consideramos mejora. Los intervalos de confianza son amplios porque 13+ y 14 son sucesos raros. Aunque el modelo estime mejor las probabilidades, 1.000 € solo aumenta la cobertura; no convierte una frecuencia baja en una garantía de premio.", "",
              "No se calculan premios ni beneficio: estas tarjetas sintéticas no coinciden con las tarjetas oficiales de SELAE y los premios dependen del escrutinio real y de acertantes compartidos. Para estudiar rentabilidad hace falta enlazar premios a las tarjetas oficiales completas, pero el archivo actual no contiene 14 signos españoles verificables por tarjeta.", "",
              "## Rendimiento anual de las estrategias elegidas en desarrollo", "",
              "Para cada presupuesto se elige una combinación de modelo y estrategia usando solo el periodo de desarrollo; la fila se mantiene fija al mostrar temporadas posteriores.", ""]
    development = summary[summary.periodo.eq(DEVELOPMENT_PERIOD)]
    for budget in BUDGETS:
        candidate = development[development.budget.eq(budget)].sort_values(
            ["rate_13plus", "mean_max_hits"], ascending=False).iloc[0]
        selected = seasonal[(seasonal.budget.eq(budget)) & seasonal.model.eq(candidate.model)
                            & seasonal.strategy.eq(candidate.strategy)]
        lines += [f"### {budget} €: {candidate.model} / {candidate.strategy}", "",
                  "| Temporada | Tarjetas | Aciertos máximos medios | Tarjetas 13+ | % 13+ | Tarjetas 14 |",
                  "|---|---:|---:|---:|---:|---:|"]
        for row in selected.itertuples(index=False):
            lines.append(f"| {row.season} | {row.cards} | {row.mean_max_hits:.2f} | {row.cards_13plus} | {row.rate_13plus:.2%} | {row.cards_14} |")
    surprise_cards = result.drop_duplicates(["card_id", "model"])
    surprise_hold = surprise_cards[surprise_cards.season.isin(HOLDOUT)]
    lines += ["", f"## Resultados reales con probabilidad individual inferior al 20% ({HOLDOUT_PERIOD})", "",
              "Para cada partido se cuenta como sorpresa que el signo real tuviera menos del 20% según el modelo. La columna esperada calcula, con esas probabilidades, cuántos signos de ese tipo deberían salir y la probabilidad Poisson-binomial de ver al menos dos en una tarjeta de 14. Es una aproximación que supone independencia entre partidos.", "",
              "| Modelo | Tarjetas | Media real de signos <20% | Tarjetas con 2+ | Frecuencia observada | Frecuencia media que esperaba el modelo |", "|---|---:|---:|---:|---:|---:|"]
    for model_name, group in surprise_hold.groupby("model", sort=True):
        observed_cards = int((group.actual_signs_below20 >= 2).sum())
        expected_rate = float(group.model_p_2plus_signs_below20.mean())
        lines.append(f"| {model_name} | {len(group)} | {group.actual_signs_below20.mean():.2f} | {observed_cards} | {observed_cards/len(group):.2%} | {expected_rate:.2%} |")
    lines += ["", "No se calculan premios ni beneficio: estas tarjetas sintéticas no coinciden con las tarjetas oficiales de SELAE y los premios dependen del escrutinio real y de acertantes compartidos.", "",
              f"Detalle por tarjeta: `{OUT.relative_to(ROOT)}`. Resumen: `{SUMMARY.relative_to(ROOT)}`. Serie por temporada: `{SEASONAL.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(summary[summary.periodo.eq(HOLDOUT_PERIOD)].to_string(index=False))
    print(f"Informe: {REPORT}")


if __name__ == "__main__":
    main()
