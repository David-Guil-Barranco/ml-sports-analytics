"""Compare ordinary 13+ systems with draw-prioritized doubles on Spanish matches.

Cards are consecutive chronological blocks of 14 SP1/SP2 out-of-sample matches,
not official Quiniela cards (competition mappings are incomplete).
"""
from __future__ import annotations

from pathlib import Path
import itertools
import math
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/quiniela"))
from backtest_14_signos import choose_system_13plus, expand_system  # noqa: E402

PRED = ROOT / "data/laliga/predicciones_detector_empates_walk_forward.csv"
OUT_CARDS = ROOT / "data/laliga/backtest_dobles_empate_tarjetas.csv"
OUT_SIGNS = ROOT / "data/laliga/backtest_dobles_empate_asignacion.csv"
REPORT = ROOT / "docs/laliga/backtest_dobles_priorizan_empate.md"
PRICE_PER_COLUMN = 0.75
BUDGETS = (10, 100, 1000)
SIGNS = np.array(["1", "X", "2"])


def target_system(probs: np.ndarray, p_draw: np.ndarray, max_lines: int):
    baseline_marks, lines, _ = choose_system_13plus(probs, max_lines)
    doubles = sum(len(marks) == 2 for marks in baseline_marks)
    triples = sum(len(marks) == 3 for marks in baseline_marks)
    triple_idx = set(np.argsort(-np.array([
        # Favor matches with the greatest uncertainty for full coverage.
        1.0 - np.max(row) for row in probs
    ]), kind="stable")[:triples])
    double_candidates = [i for i in np.argsort(-p_draw, kind="stable") if i not in triple_idx]
    double_idx = set(double_candidates[:doubles])
    marks = []
    for i, row in enumerate(probs):
        if i in triple_idx:
            marks.append([0, 1, 2])
        elif i in double_idx:
            favorite_non_draw = 0 if row[0] >= row[2] else 2
            marks.append([favorite_non_draw, 1])
        else:
            marks.append([int(np.argmax(row))])
    return marks, lines, double_idx, triple_idx


def max_hits(columns: list[tuple[int, ...]], actual: np.ndarray) -> int:
    return max(sum(a == s for a, s in zip(actual, col)) for col in columns)


def evaluate_card(card: pd.DataFrame) -> tuple[dict, list[dict]]:
    probs = card[["p_1", "p_X", "p_2"]].to_numpy(float)
    p_draw = card.p_X_detector.to_numpy(float)
    actual = card.target.to_numpy(int)
    row = {"season": card.season.iloc[0],
           "inicio": pd.to_datetime(card.kickoff).min().date().isoformat(),
           "partidos": len(card), "empates_reales": int((actual == 1).sum())}
    sign_rows = []
    for budget in BUDGETS:
        max_lines = int(budget // PRICE_PER_COLUMN)
        baseline_marks, baseline_lines, _ = choose_system_13plus(probs, max_lines)
        draw_marks, draw_lines, d_idx, t_idx = target_system(probs, p_draw, max_lines)
        base_columns = expand_system(baseline_marks)
        draw_columns = expand_system(draw_marks)
        covered_draws_base = sum(actual[i] == 1 and 1 in baseline_marks[i] for i in range(14))
        covered_draws_new = sum(actual[i] == 1 and 1 in draw_marks[i] for i in range(14))
        for name, marks, columns, line_count, covered_draws in (
            ("base_max_13plus", baseline_marks, base_columns, baseline_lines, covered_draws_base),
            ("dobles_priorizan_X", draw_marks, draw_columns, draw_lines, covered_draws_new),
        ):
            row[f"{name}_columnas_{budget}"] = len(columns)
            row[f"{name}_coste_{budget}"] = round(len(columns) * PRICE_PER_COLUMN, 2)
            row[f"{name}_max_aciertos_{budget}"] = max_hits(columns, actual)
            row[f"{name}_empates_cubiertos_{budget}"] = int(covered_draws)
            row[f"{name}_empates_sin_cubrir_{budget}"] = int(row["empates_reales"] - covered_draws)
            row[f"{name}_13plus_{budget}"] = int(max_hits(columns, actual) >= 13)
        if budget == 100:
            for i in range(14):
                sign_rows.append({"season": card.season.iloc[0], "inicio": row["inicio"],
                                  "partido_en_bloque": i+1, "division": card.division.iloc[i],
                                  "local": card.home_team.iloc[i], "visitante": card.away_team.iloc[i],
                                  "prob_X_base": probs[i, 1], "prob_X_detector": p_draw[i],
                                  "resultado_real": SIGNS[actual[i]],
                                  "doble_X_priorizado": i in d_idx,
                                  "triple": i in t_idx,
                                  "signos_base": "".join(SIGNS[s] for s in baseline_marks[i]),
                                  "signos_prioriza_X": "".join(SIGNS[s] for s in draw_marks[i])})
    return row, sign_rows


def main() -> None:
    data = pd.read_csv(PRED)
    data["kickoff"] = pd.to_datetime(data.kickoff)
    data = data.sort_values(["season_index", "kickoff", "division", "home_name_key"]).reset_index(drop=True)
    card_rows, sign_rows = [], []
    # Each disjoint 14-match block is made only from OOS Spanish league fixtures.
    for season, season_games in data.groupby("season", sort=True):
        season_games = season_games.reset_index(drop=True)
        full = len(season_games) // 14
        for block in range(full):
            card = season_games.iloc[block*14:(block+1)*14].reset_index(drop=True)
            summary, detail = evaluate_card(card)
            summary["bloque"] = block + 1
            card_rows.append(summary)
            sign_rows.extend(detail)
    cards = pd.DataFrame(card_rows)
    details = pd.DataFrame(sign_rows)
    cards.to_csv(OUT_CARDS, index=False)
    details.to_csv(OUT_SIGNS, index=False)

    totals = []
    for budget in BUDGETS:
        for strategy, label in (("base_max_13plus", "Dobles/triples optimizados para 13+"),
                                ("dobles_priorizan_X", "Dobles dirigidos a los partidos con mayor P(X)")):
            totals.append({
                "budget": budget, "strategy": label, "cards": len(cards),
                "mean_max_hits": cards[f"{strategy}_max_aciertos_{budget}"].mean(),
                "mean_draws_covered": cards[f"{strategy}_empates_cubiertos_{budget}"].mean(),
                "draws_covered_rate": cards[f"{strategy}_empates_cubiertos_{budget}"].sum() /
                    max(cards.empates_reales.sum(), 1),
                "draws_uncovered_mean": cards[f"{strategy}_empates_sin_cubrir_{budget}"].mean(),
                "cards_13plus": int(cards[f"{strategy}_13plus_{budget}"].sum()),
                "average_cost": cards[f"{strategy}_coste_{budget}"].mean(),
            })
    summary = pd.DataFrame(totals)
    lines = ["# Backtest de dobles priorizados para empates", "",
             f"Se comparan dos estrategias sobre {len(cards):,} bloques no solapados de 14 partidos consecutivos de Primera/Segunda, con predicciones walk-forward disponibles antes de cada partido. No son tarjetas oficiales: el archivo de Quiniela no permite verificar 14 partidos SP1/SP2 completos por jornada. Los resultados deben leerse como prueba de asignación de cobertura en bloques de 14 partidos de liga.", "",
             "Estrategia base: asignador existente que maximiza la probabilidad modelada de 13+ al elegir simples/dobles/triples. Estrategia X: conserva el número de dobles y triples que ese asignador permite para el presupuesto; fija los triples en los partidos con mayor incertidumbre, coloca los dobles restantes en los partidos con mayor P(X) del detector, y cada doble cubre X junto con el signo más probable entre 1 y 2. El coste usa 0,75 € por columna. Se comparan las columnas del sistema múltiple, sin añadir sencillas extra.", "",
             "Se mide cuántos empates reales están cubiertos (el sistema marcó X en ese partido), aciertos máximos de la cartera, frecuencia de 13+ y coste. Estas cifras no son rentabilidad ni predicción de premios.", "",
             "## Resultados agregados", "",
             "| Presupuesto por bloque | Estrategia | Coste medio | Aciertos máximos medios | Empates reales cubiertos (total) | % de empates cubiertos | Bloques con 13+ |", "|---:|---|---:|---:|---:|---:|---:|"]
    for r in summary.itertuples(index=False):
        lines.append(f"| {r.budget} € | {r.strategy} | {r.average_cost:.2f} € | {r.mean_max_hits:.2f} | {int(round(r.mean_draws_covered * r.cards))} | {r.draws_covered_rate:.2%} | {r.cards_13plus}/{r.cards} |")
    lines += ["", "## Interpretación", "",
              "El backtest pregunta si gastar dobles en partidos con mayor P(X) cubre más empates reales. Es una prueba de selección retrospectiva, no prueba una mejora del premio: cubrir empates puede desplazar dobles que mejoraban la opción de 13+, y no se modelan premios, reparto con otros acertantes, Pleno al 15 ni jornadas oficiales completas.", "",
              f"Tarjetas sintéticas: `{OUT_CARDS.relative_to(ROOT)}`. Asignación partido a partido (presupuesto 100 €): `{OUT_SIGNS.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(summary.to_string(index=False))
    print(f"Informe: {REPORT}")


if __name__ == "__main__":
    main()
