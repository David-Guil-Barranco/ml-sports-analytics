"""Random-portfolio benchmark and max-hit calibration for official cards."""
from __future__ import annotations

from math import comb
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
Q = ROOT / "data/quiniela"
PRED = Q / "predicciones_tarjetas_oficiales_walk_forward.csv"
CARD_RESULTS = Q / "backtest_premios_modelo_por_tarjeta.csv"
OUT_RANDOM = Q / "baseline_azar_premios_2024_2026.csv"
OUT_MAX = Q / "calibracion_maximo_aciertos_2024_2026.csv"
OUT_MARKET = Q / "benchmark_favoritos_mercado_2024_2026.csv"
REPORT = ROOT / "docs/quiniela/comparacion_baselines_2024_2026.md"
SEED = 20261019
RANDOM_REPS = 10_000
MAX_MC_PER_CARD = 400
PRICE = 0.75
BUDGETS = (10, 100, 1000)


def random_portfolio_baseline(cards: pd.DataFrame, results: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    hit_counts = np.arange(15)
    probabilities = np.array([
        comb(14, h) * 2 ** (14 - h) / 3**14 for h in hit_counts
    ], dtype=float)
    records = []
    model_summary = results[
        results.model.eq("Elo + forma/goles")
        & results.strategy.eq("Máxima probabilidad conjunta")
        & results.budget_eur.gt(0)
    ].set_index("budget_eur")

    for budget in BUDGETS:
        max_columns = budget // PRICE
        columns_per_card = int(max_columns)
        aggregate_payout = np.zeros(RANDOM_REPS, dtype=float)
        payout_by_card = np.zeros((RANDOM_REPS, cards.card_id.nunique()), dtype=float)
        for card_index, card in enumerate(cards.itertuples(index=False)):
            prizes = np.array([getattr(card, f"prize{h}_eur") for h in hit_counts], dtype=float)
            # For a uniform random 14-sign column, matches against any fixed
            # official result follow Binomial(14, 1/3). Multinomial draws give
            # the exact category-count law for the portfolio (with replacement).
            counts = rng.multinomial(columns_per_card, probabilities, size=RANDOM_REPS)
            payout = counts @ prizes
            payout_by_card[:, card_index] = payout
            aggregate_payout += payout
        total_cost = columns_per_card * PRICE * len(cards.card_id.unique())
        random_net = aggregate_payout - total_cost
        model = model_summary.loc[budget]
        records.append({
            "budget_eur_per_card": budget,
            "cards": len(cards.card_id.unique()),
            "columns_per_card": columns_per_card,
            "random_repetitions": RANDOM_REPS,
            "total_cost_eur": total_cost,
            "random_mean_prize_eur": float(aggregate_payout.mean()),
            "random_median_prize_eur": float(np.median(aggregate_payout)),
            "random_prize_p05_eur": float(np.quantile(aggregate_payout, .05)),
            "random_prize_p95_eur": float(np.quantile(aggregate_payout, .95)),
            "random_mean_net_eur": float(random_net.mean()),
            "random_median_net_eur": float(np.median(random_net)),
            "random_roi_p05": float(np.quantile(random_net / total_cost, .05)),
            "random_roi_p95": float(np.quantile(random_net / total_cost, .95)),
            "model_prize_eur": float(model.total_prize_eur),
            "model_net_eur": float(model.total_net_eur),
            "model_roi": float(model.roi),
            "random_portfolios_at_least_model_roi": float(np.mean(random_net >= model.total_net_eur)),
            "random_portfolios_at_least_model_prize": float(np.mean(aggregate_payout >= model.total_prize_eur)),
        })
    return pd.DataFrame(records)


def max_hit_model_check(predictions: pd.DataFrame, results: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 1)
    matches_per_card = predictions.groupby("card_id").size()
    if not matches_per_card.eq(14).all():
        raise ValueError("El análisis de máximo de aciertos requiere 14 signos por tarjeta.")
    observed = results[
        results.model.eq("Elo + forma/goles")
        & results.strategy.eq("Máxima probabilidad conjunta")
        & results.budget_eur.gt(0)
    ].pivot(index="card_id", columns="budget_eur", values="actual_max_hits")
    output = []
    for budget in BUDGETS:
        n_columns = budget // PRICE
        per_card_distributions = []
        observed_values = []
        for card_id, frame in predictions.groupby("card_id", sort=True):
            frame = frame.sort_values("match_number")
            p = frame[["p_1", "p_X", "p_2"]].to_numpy(float)
            actual = frame.official_sign.map({"1": 0, "X": 1, "2": 2}).to_numpy(int)
            # Construct the exact portfolio used by the primary backtest.
            ranked = np.argsort(p, axis=1)[:, ::-1]
            logp = np.log(np.clip(p, 1e-15, 1.0))
            start = (0,) * 14
            import heapq

            def state_logprob(state):
                return float(sum(logp[i, ranked[i, rank]] for i, rank in enumerate(state)))

            heap = [(-state_logprob(start), start)]
            seen = {start}
            cols = []
            while heap and len(cols) < n_columns:
                _, state = heapq.heappop(heap)
                cols.append([ranked[i, rank] for i, rank in enumerate(state)])
                for i, rank in enumerate(state):
                    if rank >= 2:
                        continue
                    nxt = state[:i] + (rank + 1,) + state[i + 1:]
                    if nxt not in seen:
                        seen.add(nxt)
                        heapq.heappush(heap, (-state_logprob(nxt), nxt))
            columns = np.asarray(cols, dtype=np.int8)
            observed_values.append(int((columns == actual[None, :]).sum(axis=1).max()))

            samples = rng.random((MAX_MC_PER_CARD, 14))
            cumulative = np.cumsum(p, axis=1)
            outcomes = (samples[:, :, None] > cumulative[None, :, :]).sum(axis=2).astype(np.int8)
            maxima = np.empty(MAX_MC_PER_CARD, dtype=np.int8)
            # Chunk simulation to bound temporary memory.
            for start_idx in range(0, MAX_MC_PER_CARD, 32):
                end_idx = min(start_idx + 32, MAX_MC_PER_CARD)
                hits = (outcomes[start_idx:end_idx, None, :] == columns[None, :, :]).sum(axis=2)
                maxima[start_idx:end_idx] = hits.max(axis=1)
            per_card_distributions.append(maxima)

        distributions = np.stack(per_card_distributions)  # card x replicate
        observed_values = np.asarray(observed_values)
        # Empirical predictive distribution for the 62-card mean; each card
        # is sampled from its own model-implied distribution (paired by card).
        aggregate_reps = 5000
        sample_idx = rng.integers(0, MAX_MC_PER_CARD, size=(aggregate_reps, distributions.shape[0]))
        simulated_means = distributions[np.arange(distributions.shape[0])[None, :], sample_idx].mean(axis=1)
        observed_mean = float(observed_values.mean())
        output.append({
            "budget_eur_per_card": budget,
            "cards": len(observed_values),
            "mc_draws_per_card": MAX_MC_PER_CARD,
            "observed_mean_max_hits": observed_mean,
            "model_predicted_mean_max_hits": float(distributions.mean()),
            "predictive_mean_p05": float(np.quantile(simulated_means, .05)),
            "predictive_mean_p95": float(np.quantile(simulated_means, .95)),
            "predictive_probability_mean_le_observed": float(np.mean(simulated_means <= observed_mean)),
            "observed_cards_13plus": int((observed_values >= 13).sum()),
            "model_expected_cards_13plus": float((distributions >= 13).mean(axis=1).sum()),
        })
    return pd.DataFrame(output)


def top_joint_columns(probabilities: np.ndarray, count: int) -> list[tuple[int, ...]]:
    import heapq

    ranked = np.argsort(probabilities, axis=1)[:, ::-1]
    logp = np.log(np.clip(probabilities, 1e-15, 1.0))

    def score(state: tuple[int, ...]) -> float:
        return float(sum(logp[i, ranked[i, rank]] for i, rank in enumerate(state)))

    initial = (0,) * 14
    heap = [(-score(initial), initial)]
    seen = {initial}
    columns = []
    while heap and len(columns) < count:
        _, state = heapq.heappop(heap)
        columns.append(tuple(int(ranked[i, rank]) for i, rank in enumerate(state)))
        for i, rank in enumerate(state):
            if rank == 2:
                continue
            nxt = state[:i] + (rank + 1,) + state[i + 1:]
            if nxt not in seen:
                seen.add(nxt)
                heapq.heappush(heap, (-score(nxt), nxt))
    return columns


def market_favorites(predictions: pd.DataFrame) -> pd.DataFrame:
    import sys

    sys.path.insert(0, str(ROOT / "src/laliga"))
    import evaluar_historico_sp1_sp2 as base  # noqa: E402

    odds = pd.read_csv(Q / "football_data_odds_2021-2026.csv")
    odds = odds[odds.Season.isin(["2024-2025", "2025-2026"])
                & odds.Division.isin(["SP1", "SP2"])].copy()
    odds["home_odds_key"] = odds.HomeTeam.map(base.common.team_key)
    odds["away_odds_key"] = odds.AwayTeam.map(base.common.team_key)
    games = predictions.copy()
    games["odds_season"] = games.season_card
    games["home_odds_key"] = games.home_team_canonical.map(base.common.team_key)
    games["away_odds_key"] = games.away_team_canonical.map(base.common.team_key)
    aliases = {
        "real sociedad": "sociedad", "racing ferrol": "ferrol",
        "cd castellon": "castellon", "deportivo": "deportivo la coruna",
        "racing santander": "santander", "sporting": "sp gijon",
        "fc andorra": "andorra", "athletic club": "athletic bilbao",
    }
    games["home_odds_key"] = games.home_odds_key.replace(aliases)
    games["away_odds_key"] = games.away_odds_key.replace(aliases)
    games = games.merge(
        odds[["Season", "Division", "home_odds_key", "away_odds_key", "AvgH", "AvgD", "AvgA"]],
        left_on=["odds_season", "division", "home_odds_key", "away_odds_key"],
        right_on=["Season", "Division", "home_odds_key", "away_odds_key"],
        how="left", validate="one_to_one",
    )
    if games[["AvgH", "AvgD", "AvgA"]].isna().any().any():
        raise ValueError("El cruce de cuotas no cubre todos los partidos; se detiene el benchmark.")
    implied = 1.0 / games[["AvgH", "AvgD", "AvgA"]].to_numpy(float)
    games[["market_p1", "market_px", "market_p2"]] = implied / implied.sum(axis=1, keepdims=True)
    # Closing odds for postponed fixtures occur after the original Quiniela
    # cutoff, so exclude every card containing one from this market comparison.
    delayed = games.groupby("card_id").postponed_or_rescheduled.any()
    eligible = games[~games.card_id.isin(delayed[delayed].index)].copy()
    if eligible.card_id.nunique() != 56:
        raise ValueError(f"Esperábamos 56 tarjetas sin aplazados; hay {eligible.card_id.nunique()}.")
    prizes = pd.read_csv(Q / "premios_apuestaquiniela_2024_2026.csv", sep=";")
    prizes["card_id"] = prizes.season.astype(str) + "-J" + prizes.round_id.astype(str)
    prize_lookup = prizes.set_index("card_id")
    rows = []
    for card_id, frame in eligible.groupby("card_id", sort=True):
        frame = frame.sort_values("match_number")
        p = frame[["market_p1", "market_px", "market_p2"]].to_numpy(float)
        actual = frame.official_sign.map({"1": 0, "X": 1, "2": 2}).to_numpy(int)
        prizes_card = prize_lookup.loc[card_id]
        for budget in BUDGETS:
            columns = top_joint_columns(p, budget // PRICE)
            hits = (np.asarray(columns, dtype=np.int8) == actual[None, :]).sum(axis=1)
            payout = sum(
                int((hits == h).sum()) * float(prizes_card[f"prize{h}_eur"])
                for h in range(10, 15)
            )
            rows.append({
                "card_id": card_id, "budget_eur_per_card": budget,
                "columns": len(columns), "market_max_hits": int(hits.max()),
                "market_13plus": int((hits >= 13).any()),
                "cost_eur": len(columns) * PRICE, "prize_eur": payout,
                "net_eur": payout - len(columns) * PRICE,
            })
    return pd.DataFrame(rows)


def main() -> None:
    predictions = pd.read_csv(PRED)
    results = pd.read_csv(CARD_RESULTS)
    raw_prizes = pd.read_csv(Q / "premios_apuestaquiniela_2024_2026.csv", sep=";")
    raw_prizes["card_id"] = raw_prizes.season.astype(str) + "-J" + raw_prizes.round_id.astype(str)
    card_prizes = raw_prizes[["card_id"] + [f"prize{h}_eur" for h in range(10, 15)]].copy()
    for h in range(10):
        card_prizes[f"prize{h}_eur"] = 0.0
    card_prizes = card_prizes[["card_id"] + [f"prize{h}_eur" for h in range(15)]]
    random_result = random_portfolio_baseline(card_prizes, pd.read_csv(Q / "backtest_premios_modelo_resumen.csv"))
    max_result = max_hit_model_check(predictions, results)
    random_result.to_csv(OUT_RANDOM, index=False)
    max_result.to_csv(OUT_MAX, index=False)
    market_result = market_favorites(predictions)
    market_summary = market_result.groupby("budget_eur_per_card", as_index=False).agg(
        cards=("card_id", "nunique"), mean_max_hits=("market_max_hits", "mean"),
        cards_13plus=("market_13plus", "sum"), total_cost_eur=("cost_eur", "sum"),
        total_prize_eur=("prize_eur", "sum"), total_net_eur=("net_eur", "sum"),
    )
    market_summary["roi"] = market_summary.total_net_eur / market_summary.total_cost_eur
    # Paired model figures on the exact same 56 eligible cards.
    model_rows = results[
        results.model.eq("Elo + forma/goles")
        & results.strategy.eq("Máxima probabilidad conjunta")
        & results.budget_eur.gt(0)
        & ~results.card_id.isin(predictions.loc[predictions.postponed_or_rescheduled]
                                .card_id.unique())
    ]
    model_summary = model_rows.groupby("budget_eur").agg(
        model_mean_max_hits=("actual_max_hits", "mean"),
        model_total_prize_eur=("prize_eur", "sum"), model_total_cost_eur=("cost_eur", "sum"),
        model_total_net_eur=("net_eur", "sum"),
    )
    market_summary = market_summary.join(model_summary, on="budget_eur_per_card")
    market_summary["model_roi_same_56"] = market_summary.model_total_net_eur / market_summary.model_total_cost_eur
    market_summary["mean_hit_difference_model_minus_market"] = market_summary.model_mean_max_hits - market_summary.mean_max_hits
    market_summary["net_difference_model_minus_market_eur"] = market_summary.model_total_net_eur - market_summary.total_net_eur
    market_summary.to_csv(OUT_MARKET, index=False)

    lines = [
        "# Baselines de azar y calibración del máximo de aciertos", "",
        f"Muestra pareada: 62 tarjetas oficiales, mismas jornadas y premios. La línea base aleatoria genera {RANDOM_REPS:,} carteras por presupuesto, con el mismo número de columnas por tarjeta. El número de aciertos de una columna uniforme sigue Binomial(14, 1/3); las carteras se simulan con reemplazo, aproximación cuya diferencia es despreciable a estos tamaños frente a 3^14 columnas posibles.", "",
        "## Modelo frente a carteras aleatorias", "",
        "| Presupuesto/tarjeta | ROI modelo | Premios modelo | Premio medio azar | Rango central 90% ROI azar | Fracción de carteras azar que iguala/supera el ROI modelo |", "|---:|---:|---:|---:|---:|---:|",
    ]
    for r in random_result.itertuples(index=False):
        lines.append(f"| {r.budget_eur_per_card} € | {r.model_roi:.1%} | {r.model_prize_eur:.2f} € | {r.random_mean_prize_eur:.2f} € | [{r.random_roi_p05:.1%}, {r.random_roi_p95:.1%}] | {r.random_portfolios_at_least_model_roi:.1%} |")
    lines += [
        "", "## Máximo de aciertos: predicción frente a resultado", "",
        "Se simularon resultados de los 14 partidos desde las probabilidades congeladas Elo+forma/goles, conservando las carteras de mayor probabilidad conjunta. Cada tarjeta tiene 400 realizaciones predictivas; los intervalos de la media de 62 tarjetas se obtienen remuestreando esas distribuciones por tarjeta.", "",
        "| Presupuesto/tarjeta | Máximo medio observado | Máximo medio esperado | Intervalo predictivo 90% de la media | P(media simulada ≤ observada) | 13+ observados | 13+ esperados |", "|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in max_result.itertuples(index=False):
        lines.append(f"| {r.budget_eur_per_card} € | {r.observed_mean_max_hits:.2f} | {r.model_predicted_mean_max_hits:.2f} | [{r.predictive_mean_p05:.2f}, {r.predictive_mean_p95:.2f}] | {r.predictive_probability_mean_le_observed:.1%} | {r.observed_cards_13plus}/62 | {r.model_expected_cards_13plus:.2f}/62 |")
    lines += [
        "", "## Favorito del mercado como benchmark", "",
        "Se usaron las cuotas medias 1-X-2 de Football-Data, convertidas a probabilidades implícitas y normalizadas. La cobertura fue 868/868 partidos. Para no usar cuotas de partidos jugados tras el cierre de una tarjeta, se excluyeron las seis tarjetas con aplazados: comparación pareada en las otras 56 tarjetas. Se generó la misma cartera de columnas conjuntas, con el mismo coste, usando las probabilidades del mercado. Importante: el archivo no guarda la hora exacta de cada cuota media; por eso este benchmark no puede certificarse como estrictamente disponible al cierre de cada tarjeta y debe leerse como comparación orientativa, no como backtest temporal limpio.", "",
        "| Presupuesto/tarjeta | Aciertos máximos mercado | Aciertos máximos modelo | ROI mercado | ROI modelo (mismas 56) | Diferencia neta modelo−mercado |", "|---:|---:|---:|---:|---:|---:|",
    ]
    for r in market_summary.itertuples(index=False):
        lines.append(f"| {r.budget_eur_per_card} € | {r.mean_max_hits:.2f} | {r.model_mean_max_hits:.2f} | {r.roi:.1%} | {r.model_roi_same_56:.1%} | {r.net_difference_model_minus_market_eur:.2f} € |")
    lines += [
        "", "## Límites y siguiente comparación", "",
        "La línea aleatoria responde si las carteras del modelo superan a combinaciones uniformes, no si baten al público. El benchmark de mercado usa cuotas medias sin sello horario, por lo que puede incorporar movimiento de cuotas posterior al cierre de tarjeta. El modelo de máximo aciertos asume independencia entre partidos porque así están definidas sus probabilidades marginales.", "",
        "Esto no optimiza el premio esperado: no hay una proyección fiable de cuántas columnas jugará el público en cada combinación. El Pleno al 15 sigue excluido. No se debe interpretar ninguna de estas simulaciones como recomendación de aumentar el gasto.", "",
        f"Semilla aleatoria fija: `{SEED}`. Resultados: `{OUT_RANDOM.relative_to(ROOT)}`, `{OUT_MAX.relative_to(ROOT)}` y `{OUT_MARKET.relative_to(ROOT)}`.",
    ]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(random_result.to_string(index=False))
    print(max_result.to_string(index=False))
    print(f"Informe: {REPORT}")


if __name__ == "__main__":
    import sys
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    main()
