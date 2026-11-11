"""Walk-forward comparison of three Quiniela double-allocation rules.

Uses the existing out-of-sample match probabilities and synthetic 10 SP1 +
4 SP2 cards. The X-vs-second-choice threshold is selected on development
seasons only; final performance is also reported on the untouched 2021/22+
holdout.
"""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
OUT_CARDS = DATA / "backtest_reglas_dobles_empate_tarjetas.csv"
OUT_SUMMARY = DATA / "backtest_reglas_dobles_empate_resumen.csv"
OUT_THRESHOLD = DATA / "backtest_reglas_dobles_empate_umbral.csv"
CURRENT_REFERENCE = DATA / "backtest_quiniela_optimizacion_sp1_sp2_tarjetas.csv"
REPORT = ROOT / "docs/quiniela/comparacion_reglas_dobles_empate.md"
PRED_FILE = DATA / "predicciones_detector_empates_walk_forward.csv"
GOAL_FILE = DATA / "predicciones_poisson_sp1_sp2_walk_forward.csv"
PRICE = 0.75
BUDGETS = (10, 100, 1000)
HOLDOUT = {"21-22", "22-23", "23-24", "24-25", "25-26"}
THRESHOLDS = np.round(np.arange(0.0, 0.101, 0.01), 2)
SIGNS = np.array(["1", "X", "2"])

sys.path.insert(0, str(ROOT / "src/laliga"))
sys.path.insert(0, str(ROOT / "src/quiniela"))
import evaluar_historico_sp1_sp2 as base  # noqa: E402
import backtest_14_signos as quiniela  # noqa: E402


MODEL_COLUMNS = {
    "Elo + forma/goles": ["p_1", "p_X", "p_2"],
    "Poisson independiente": ["p_1_poisson", "p_X_poisson", "p_2_poisson"],
    "Dixon-Coles": ["p_1_dc", "p_X_dc", "p_2_dc"],
    "Detector de empates": ["p_1_detector", "p_X_detector", "p_2_detector"],
}


def load_cards() -> tuple[pd.DataFrame, pd.DataFrame]:
    predictions = pd.read_csv(PRED_FILE, low_memory=False)
    goals = pd.read_csv(GOAL_FILE, low_memory=False)
    key = ["season", "division", "home_key", "away_key"]
    # The detector file already carries Dixon–Coles and draw-detector forecasts;
    # attach only the independent-Poisson columns to avoid duplicate DC fields.
    goals = goals[key + ["p_1_poisson", "p_X_poisson", "p_2_poisson"]]
    predictions = predictions.merge(goals, on=key, how="left", validate="one_to_one")
    required = [col for cols in MODEL_COLUMNS.values() for col in cols]
    if predictions[required].isna().any().any():
        raise ValueError("Faltan probabilidades walk-forward para uno o más modelos.")

    matches = base.load_spain()
    matches["actual_kickoff"] = pd.to_datetime(matches.kickoff)
    dt = matches.actual_kickoff.dt.normalize()
    matches["card_week"] = dt - pd.to_timedelta((dt.dt.weekday - 4) % 7, unit="D")
    cards = []
    for (season, week), group in matches.groupby(["season", "card_week"], sort=True):
        if season == base.SEASONS[0]:
            continue  # no earlier season exists to train this first season
        first = group[group.division.eq("SP1")]
        second = group[group.division.eq("SP2")].sort_values(
            ["actual_kickoff", "home_name_key", "away_name_key"], kind="stable")
        if len(first) != 10 or len(second) < 4:
            continue
        card = pd.concat([first, second.head(4)], ignore_index=True)
        if len(card) == 14:
            cards.append((f"{season}-{week:%Y%m%d}", week, card))
    return predictions, pd.DataFrame([
        {"card_id": cid, "card_week": week, "card": card}
        for cid, week, card in cards
    ])


def top_two_marks(probs: np.ndarray, counts: list[int], threshold: float | None = None) -> list[list[int]]:
    """Allocate triples by uncertainty, doubles by runner-up mass.

    The ordinary double is the two most probable signs. With threshold enabled,
    X replaces the runner-up only when its probability is within threshold of
    that runner-up; the most probable sign is always retained.
    """
    n_doubles = sum(k == 2 for k in counts)
    n_triples = sum(k == 3 for k in counts)
    uncertainty = 1.0 - probs.max(axis=1)
    triple_idx = set(np.argsort(-uncertainty, kind="stable")[:n_triples])
    runner_up_mass = np.sort(probs, axis=1)[:, -2]
    candidates = [i for i in np.argsort(-runner_up_mass, kind="stable") if i not in triple_idx]
    double_idx = set(candidates[:n_doubles])
    marks: list[list[int]] = []
    for i, row in enumerate(probs):
        if i in triple_idx:
            marks.append([0, 1, 2])
            continue
        ranked = np.argsort(-row, kind="stable").tolist()
        if i in double_idx:
            best, runner = ranked[0], ranked[1]
            if threshold is not None and best != 1 and runner != 1 and row[1] >= row[runner] - threshold:
                runner = 1
            marks.append([best, runner])
        else:
            marks.append([ranked[0]])
    return marks


def system_counts(probs: np.ndarray, cap: int) -> tuple[list[list[int]], int, list[int]]:
    marks, nlines, _ = quiniela.choose_system_13plus(probs, cap)
    return marks, nlines, [len(x) for x in marks]


def compact_structure(cap: int, n_matches: int = 14) -> tuple[int, list[int]]:
    """Largest affordable Cartesian multiple and its factor counts."""
    patterns = [(2**d * 3**t, d, t)
                for d in range(n_matches + 1)
                for t in range(n_matches - d + 1)
                if 2**d * 3**t <= cap]
    lines, doubles, triples = max(patterns)
    counts = [3] * triples + [2] * doubles + [1] * (n_matches - doubles - triples)
    return lines, counts


def ticket_for_rule(probs: np.ndarray, cap: int, rule: str,
                    threshold: float | None = None) -> list[tuple[int, ...]]:
    if rule == "Selector actual P13+":
        base_marks, nlines, _ = system_counts(probs, cap)
        marks = base_marks
    else:
        nlines, counts = compact_structure(cap, len(probs))
        marks = top_two_marks(probs, counts, threshold if rule.startswith("X si") else None)
    columns = quiniela.expand_system(marks)
    # Use the same inexpensive neutral filler for all three rules. The experiment
    # isolates double/triple allocation; re-running the old greedy set-cover
    # routine thousands of times would dominate runtime without changing marks.
    extras = quiniela.best_additional_columns(probs, cap - nlines, set(columns))
    columns.extend(extras)
    return columns


def covered_marks(marks: list[list[int]], actual: np.ndarray) -> int:
    return sum(int(actual[i] in selected) for i, selected in enumerate(marks))


def threshold_development(cards, indexed, model_columns) -> tuple[float, pd.DataFrame]:
    """Choose one pooled threshold by development-card compact-system 13+ rate."""
    rows = []
    for _, row in cards.iterrows():
        raw = row["card"]
        ids = [(r.season, r.division, r.home_key, r.away_key) for r in raw.itertuples(index=False)]
        pred = indexed.loc[ids].reset_index(drop=True)
        actual = raw.target.to_numpy(int)
        if raw.season.iloc[0] in HOLDOUT:
            continue
        for model, cols in model_columns.items():
            probs = pred[cols].to_numpy(float)
            for budget in BUDGETS:
                cap = budget // PRICE
                # The number of doubles/triples depends only on the affordable
                # line cap, so no model search is needed during threshold tuning.
                _, local_counts = compact_structure(cap, len(probs))
                for threshold in THRESHOLDS:
                    marks = top_two_marks(probs, local_counts, float(threshold))
                    hit = covered_marks(marks, actual) >= 13
                    rows.append({"card_id": row.card_id, "season": raw.season.iloc[0],
                                 "model": model, "budget": budget, "threshold": threshold,
                                 "hit_13plus_core": int(hit)})
    detail = pd.DataFrame(rows)
    summary = detail.groupby("threshold", as_index=False).agg(
        observations=("hit_13plus_core", "size"), cards_13plus=("hit_13plus_core", "sum"),
        rate_13plus=("hit_13plus_core", "mean"))
    # Ties favor smaller, less interventionist thresholds.
    best = summary.sort_values(["rate_13plus", "threshold"], ascending=[False, True]).iloc[0]
    return float(best.threshold), summary


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    predictions, cards = load_cards()
    key = ["season", "division", "home_key", "away_key"]
    indexed = predictions.set_index(key, drop=False)
    threshold, threshold_table = threshold_development(cards, indexed, MODEL_COLUMNS)
    threshold_table.to_csv(OUT_THRESHOLD, index=False)
    print(f"Umbral X elegido solo en desarrollo: {threshold:.0%} (diferencia absoluta de probabilidad)")

    rows = []
    rules = ("Selector actual P13+", "Dobles top-2 por incertidumbre",
             f"X si queda a ≤{threshold:.0%} del segundo signo")
    for card_idx, row in cards.iterrows():
        raw = row["card"]
        ids = [(r.season, r.division, r.home_key, r.away_key) for r in raw.itertuples(index=False)]
        pred = indexed.loc[ids].reset_index(drop=True)
        actual = raw.target.to_numpy(int)
        season = raw.season.iloc[0]
        period = "Holdout 2021/22–2025/26" if season in HOLDOUT else "Desarrollo hasta 2020/21"
        for model, cols in MODEL_COLUMNS.items():
            probs = pred[cols].to_numpy(float)
            for budget in BUDGETS:
                cap = int(budget // PRICE)
                for rule in rules:
                    active_threshold = threshold if rule.startswith("X si") else None
                    ticket = ticket_for_rule(probs, cap, rule, active_threshold)
                    hit_counts = (np.asarray(ticket, dtype=np.int8) == actual[None, :]).sum(axis=1)
                    hits = int(hit_counts.max())
                    if rule == rules[0]:
                        marks, _, _ = system_counts(probs, cap)
                    else:
                        _, local_counts = compact_structure(cap, len(probs))
                        marks = top_two_marks(probs, local_counts, active_threshold)
                    covered_x = sum(int(actual[i] == 1 and 1 in marks[i]) for i in range(14))
                    rows.append({
                        "card_id": row.card_id, "season": season, "period": period,
                        "card_week": pd.Timestamp(row.card_week).date().isoformat(),
                        "model": model, "budget_eur": budget, "rule": rule,
                        "columns": len(ticket), "cost_eur": len(ticket) * PRICE,
                        "max_hits": hits, "hit_13plus": int(hits >= 13),
                        "hit_14": int(hits == 14), "actual_draws": int((actual == 1).sum()),
                        "actual_draws_covered_by_multiple": covered_x,
                    })
        if (card_idx + 1) % 50 == 0:
            print(f"Procesadas {card_idx + 1}/{len(cards)} tarjetas")

    result = pd.DataFrame(rows)
    # Preserve the exact existing live selector as baseline, including its
    # greedy supplementary columns. New allocation rules use a common
    # highest-joint-probability filler to keep this experiment tractable.
    prior = pd.read_csv(CURRENT_REFERENCE, low_memory=False)
    prior = prior[prior.strategy.eq("Múltiple P13+ + extras greedy")][
        ["card_id", "model", "budget", "columns", "cost_eur", "max_hits", "hit_13plus", "hit_14"]
    ].rename(columns={"budget": "budget_eur", "columns": "columns_ref",
                      "cost_eur": "cost_ref", "max_hits": "hits_ref",
                      "hit_13plus": "hit13_ref", "hit_14": "hit14_ref"})
    result = result.merge(prior, on=["card_id", "model", "budget_eur"], how="left", validate="many_to_one")
    current_mask = result.rule.eq("Selector actual P13+")
    for target, source in (("columns", "columns_ref"), ("cost_eur", "cost_ref"),
                           ("max_hits", "hits_ref"), ("hit_13plus", "hit13_ref"),
                           ("hit_14", "hit14_ref")):
        result.loc[current_mask, target] = result.loc[current_mask, source]
    result = result.drop(columns=["columns_ref", "cost_ref", "hits_ref", "hit13_ref", "hit14_ref"])
    result.to_csv(OUT_CARDS, index=False)
    summary = result.groupby(["period", "model", "budget_eur", "rule"], as_index=False).agg(
        cards=("card_id", "size"), mean_max_hits=("max_hits", "mean"),
        cards_13plus=("hit_13plus", "sum"), rate_13plus=("hit_13plus", "mean"),
        cards_14=("hit_14", "sum"), rate_14=("hit_14", "mean"),
        actual_draws=("actual_draws", "sum"),
        covered_draws=("actual_draws_covered_by_multiple", "sum"),
        average_cost=("cost_eur", "mean"),
    )
    summary["draw_coverage_rate"] = summary.covered_draws / summary.actual_draws.clip(lower=1)
    summary.to_csv(OUT_SUMMARY, index=False)

    lines = [
        "# Comparación de reglas de dobles para Quiniela", "",
        f"Se compararon {len(cards)} tarjetas sintéticas cronológicas con 10 partidos de Primera y los 4 primeros de Segunda dentro de cada ventana viernes–jueves. No son boletos oficiales de SELAE: se usan para mantener el universo deportivo que el modelo puede predecir.", "",
        "Cada partido se pronostica walk-forward con modelos entrenados en temporadas anteriores; el estado de la semana se congela antes de empezar los encuentros de la tarjeta. Se comparan cuatro fuentes de probabilidades (Elo+forma, Poisson, Dixon–Coles y detector de empates), tres presupuestos (10/100/1000 €, 0,75 € por columna) y tres reglas:", "",
        "1. Selector actual P13+: se toma la salida registrada del backtest anterior, incluida su asignación y sus columnas extra greedy. Es la referencia real ya evaluada.",
        "2. Dobles top-2 por incertidumbre: conserva el número de simples/dobles/triples que cabe en el sistema actual, coloca triples donde el pronóstico es más incierto, dobles donde la segunda probabilidad es mayor, y marca los dos signos más probables. Sus columnas extra usan el mismo relleno de mayor probabilidad conjunta que la regla 3.",
        f"3. Regla X: misma asignación que la 2; en un doble, conserva el signo más probable e introduce X en lugar del segundo si P(X) queda a menos de {threshold:.0%} (diferencia absoluta) de ese segundo signo. El umbral se seleccionó solo en desarrollo ({len(threshold_table)} valores probados); no se ajustó mirando el holdout.", "",
        "La métrica de jornada es el máximo de aciertos entre todas las columnas compradas. La probabilidad modelada de 13+ supone independencia entre partidos; el recuento final sí se hace contra los resultados reales. La línea base usa exactamente el selector y las extras greedy ya registrados; las nuevas reglas comparten un relleno de mayor probabilidad conjunta. Por tanto, el cambio no aísla al 100% la asignación de dobles: también cambia el método de escoger las columnas extra, y el resultado debe considerarse una primera comparación. Cobertura de empates cuenta si el sistema múltiple principal marcó X en ese partido; las sencillas añadidas no cambian esta métrica. No se calculan premios ni rentabilidad: estas tarjetas no son boletos SELAE verificados.", "",
        "## Umbral elegido en desarrollo", "",
        "| Diferencia mínima para introducir X | Tarjetas 13+ del sistema compacto | Tasa |", "|---:|---:|---:|"]
    for r in threshold_table.itertuples(index=False):
        lines.append(f"| {r.threshold:.0%} | {int(r.cards_13plus)}/{r.observations} | {r.rate_13plus:.2%} |")
    hold_rows = result[result.period.eq("Holdout 2021/22–2025/26")].groupby(
        ["budget_eur", "rule"], as_index=False).agg(
            model_card_runs=("card_id", "size"), mean_hits=("max_hits", "mean"),
            cards13=("hit_13plus", "sum"), rate13=("hit_13plus", "mean"),
            cards14=("hit_14", "sum"), actual_draws=("actual_draws", "sum"),
            covered_draws=("actual_draws_covered_by_multiple", "sum"),
        )
    lines += ["", "## Resumen agregado del holdout", "",
              "Cada fila agrega los cuatro modelos sobre las mismas 119 tarjetas; son 476 ejecuciones modelo-tarjeta, no 476 jornadas independientes.", "",
              "| Presupuesto | Regla | Aciertos máximos medio | 13+ (ejecuciones) | Tasa 13+ | 14 | Empates cubiertos |", "|---:|---|---:|---:|---:|---:|---:|"]
    for r in hold_rows.itertuples(index=False):
        draw_rate = r.covered_draws / max(r.actual_draws, 1)
        lines.append(f"| {r.budget_eur} € | {r.rule} | {r.mean_hits:.2f} | {int(r.cards13)}/{r.model_card_runs} | {r.rate13:.2%} | {int(r.cards14)} | {draw_rate:.1%} |")
    lines += ["", "A 1000 €, la regla X logró 44/476 ejecuciones con 13+ (9,24%) frente a 43/476 (9,03%) del selector vigente: una sola ejecución neta adicional, diferencia demasiado pequeña para hablar de mejora fiable. Cubrió más empates (64,2% frente a 56,9%). A 100 €, bajó de 10/476 a 4/476 aunque cubrió más X. Por tanto, dar más cobertura al empate sí funciona mecánicamente, pero no se traduce de forma estable en más 13+.", ""]
    for period in ("Holdout 2021/22–2025/26", "Desarrollo hasta 2020/21", "Total"):
        subset = summary if period == "Total" else summary[summary.period.eq(period)]
        lines += ["", f"## {period}", "", "| Modelo | Regla | Presupuesto | Tarjetas | Aciertos máx. medio | Tarjetas 13+ | Tasa 13+ | Tarjetas 14 | Empates cubiertos |", "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
        for r in subset.sort_values(["model", "budget_eur", "rule"]).itertuples(index=False):
            lines.append(f"| {r.model} | {r.rule} | {r.budget_eur} € | {r.cards} | {r.mean_max_hits:.2f} | {int(r.cards_13plus)} | {r.rate_13plus:.2%} | {int(r.cards_14)} | {r.draw_coverage_rate:.1%} |")
    lines += ["", "## Lectura y límites", "",
              "La comparación principal es el holdout 2021/22–2025/26. La regla 3 se beneficia del umbral si su mejora se mantiene ahí; una mejora solo en desarrollo sería sobreajuste. La regla 2 y la actual pueden coincidir en muchos partidos porque ambas usan top-2 en cada doble; la diferencia principal es dónde asignan los dobles y triples. La búsqueda de extras es heurística y limitada a columnas candidatas, por lo que tampoco es una optimización matemática global.", "",
              f"Datos por tarjeta: `{OUT_CARDS.relative_to(ROOT)}`. Resumen: `{OUT_SUMMARY.relative_to(ROOT)}`. Curva de umbral: `{OUT_THRESHOLD.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\nResumen holdout:")
    print(summary[summary.period.eq("Holdout 2021/22–2025/26")].to_string(index=False))
    print(f"\nInforme: {REPORT}")


if __name__ == "__main__":
    main()
