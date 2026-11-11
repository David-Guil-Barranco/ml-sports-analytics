"""Evaluate a global P(13+) column portfolio on the five-season holdout."""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
OUT = DATA / "backtest_cartera_greedy_global_13plus_holdout.csv"
REPORT = ROOT / "docs/laliga/backtest_cartera_greedy_global_13plus.md"
PRICE = 0.75
BUDGETS = (10, 100, 1000)
CANDIDATE_POOL = 2000

sys.path.insert(0, str(ROOT / "src/laliga"))
sys.path.insert(0, str(ROOT / "src/quiniela"))
import backtest_quiniela_optimizacion_sp1_sp2 as bt  # noqa: E402
import backtest_14_signos as quiniela  # noqa: E402


def wilson(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if total == 0:
        return 0.0, 0.0
    p = successes / total
    den = 1 + z*z/total
    center = (p + z*z/(2*total)) / den
    radius = z * np.sqrt(p*(1-p)/total + z*z/(4*total*total)) / den
    return max(0.0, center-radius), min(1.0, center+radius)


def main() -> None:
    predictions, matches = bt.prepare_probabilities()
    cards = [card for card in bt.synthetic_cards(matches) if card[0][:5] in bt.HOLDOUT]
    key = ["season", "division", "home_key", "away_key"]
    indexed = predictions.set_index(key, drop=False)
    rows: list[dict] = []

    for card_number, (card_id, week, raw_card) in enumerate(cards, 1):
        card_pred = indexed.loc[
            [(r.season, r.division, r.home_key, r.away_key)
             for r in raw_card.itertuples(index=False)]
        ].reset_index(drop=True)
        # Dixon-Coles was the €1,000 model selected on the separate development
        # seasons. Keeping it fixed isolates the column-selection change.
        probabilities = card_pred[["p_1_dc", "p_X_dc", "p_2_dc"]].to_numpy(float)
        actual = raw_card.target.to_numpy(int)
        max_columns = int(1000 // PRICE)
        greedy_ranked = quiniela.greedy_portfolio_columns_13plus(
            probabilities, max_columns, CANDIDATE_POOL
        )

        for budget in BUDGETS:
            count = int(budget // PRICE)
            portfolios = {
                "Greedy global P(13+)": greedy_ranked[:count],
                "Sencillas por probabilidad conjunta": quiniela.best_additional_columns(
                    probabilities, count, set()
                ),
            }
            for strategy, columns in portfolios.items():
                hits = bt.max_hits(columns, actual)
                lo13, hi13 = wilson(int(hits >= 13), 1)
                rows.append({
                    "card_id": card_id, "season": raw_card.season.iloc[0],
                    "card_week": week.date().isoformat(), "model": "Dixon-Coles",
                    "strategy": strategy, "budget": budget, "columns": len(columns),
                    "cost_eur": len(columns) * PRICE, "max_hits": hits,
                    "hit_13plus": int(hits >= 13), "hit_14": int(hits == 14),
                    "estimated_p_13plus": quiniela.probability_13plus(probabilities, columns),
                    "actual_signs_below20": int(
                        (probabilities[np.arange(14), actual] < 0.20).sum()
                    ),
                })
        if card_number % 10 == 0:
            print(f"Evaluadas {card_number}/{len(cards)} tarjetas holdout")

    result = pd.DataFrame(rows)
    result.to_csv(OUT, index=False)
    summaries = []
    for (strategy, budget), group in result.groupby(["strategy", "budget"], sort=True):
        k = int(group.hit_13plus.sum())
        lo, hi = wilson(k, len(group))
        summaries.append({
            "strategy": strategy, "budget": budget, "cards": len(group),
            "mean_max_hits": group.max_hits.mean(), "cards_13plus": k,
            "rate_13plus": group.hit_13plus.mean(), "wilson_lo": lo,
            "wilson_hi": hi, "cards_14": int(group.hit_14.sum()),
            "mean_estimated_p13": group.estimated_p_13plus.mean(),
            "mean_actual_low20": group.actual_signs_below20.mean(),
            "total_cost_eur": group.cost_eur.sum(),
        })
    summary = pd.DataFrame(summaries)

    lines = ["# Cartera greedy para maximizar 13+", "",
             f"Evaluación temporal sobre {len(cards)} tarjetas sintéticas de 14 partidos del holdout 2021/22–2025/26. El modelo Dixon-Coles se mantiene fijo porque fue el seleccionado con temporadas anteriores para el presupuesto de 1.000 €. Se comparan columnas sencillas de mayor probabilidad conjunta con una cartera greedy que maximiza masa de probabilidad de resultados cubiertos a 13 o 14 signos.", "",
             f"Cada columna cubre su resultado exacto y los 28 vectores que difieren en un signo. La búsqueda escoge iterativamente la columna que más probabilidad nueva añade, entre las {CANDIDATE_POOL:,} columnas candidatas de mayor probabilidad conjunta. La ganancia marginal de P(13+) se calcula exactamente bajo independencia entre partidos; la solución es greedy y está restringida al conjunto candidato, así que no es el óptimo matemático sobre las 3^14 columnas.", "",
             "## Resultados holdout", "",
             "| Estrategia | Presupuesto | Tarjetas | Máx. aciertos medio | Tarjetas 13+ | % 13+ (IC95%) | Tarjetas 14 | P(13+) media estimada | Gasto total |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in summary.itertuples(index=False):
        lines.append(f"| {r.strategy} | {r.budget} € | {r.cards} | {r.mean_max_hits:.2f} | {r.cards_13plus} | {r.rate_13plus:.2%} ({r.wilson_lo:.2%}–{r.wilson_hi:.2%}) | {r.cards_14} | {r.mean_estimated_p13:.2%} | {r.total_cost_eur:.2f} € |")

    surprise = pd.read_csv(DATA / "backtest_quiniela_optimizacion_sp1_sp2_tarjetas.csv")
    surprise = surprise[surprise.season.isin(bt.HOLDOUT)].drop_duplicates(["card_id", "model"])
    lines += ["", "## Dos o más signos reales con probabilidad inferior al 20%", "",
              "| Modelo | Tarjetas | Media de signos <20% | Tarjetas con 2+ | Frecuencia observada | Frecuencia esperada por el modelo |", "|---|---:|---:|---:|---:|---:|"]
    for model, group in surprise.groupby("model", sort=True):
        n2 = int((group.actual_signs_below20 >= 2).sum())
        lines.append(f"| {model} | {len(group)} | {group.actual_signs_below20.mean():.2f} | {n2} | {n2/len(group):.2%} | {group.model_p_2plus_signs_below20.mean():.2%} |")
    lines += ["", "Las frecuencias no muestran por sí solas una jornada imposible: dos o más resultados inferiores al 20% ocurren en varias tarjetas y el modelo espera una proporción parecida. La incertidumbre sigue siendo considerable con 119 tarjetas.", "",
              f"Detalle reproducible por tarjeta y presupuesto: `{OUT.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(summary.to_string(index=False))
    print(f"Informe: {REPORT}")


if __name__ == "__main__":
    main()
