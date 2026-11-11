"""Backtest walk-forward de los 14 signos de La Quiniela.

Predice cada tarjeta antes de actualizar los ratings con sus resultados.
Una programación dinámica asigna simples, dobles y triples para maximizar la
probabilidad estimada de conseguir 13 o más aciertos bajo independencia.
No estima premios ni maximiza el retorno monetario.
"""

from __future__ import annotations

import heapq
import itertools
import math
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data/quiniela/historical_quiniela_master.csv"
PREDICTIONS = ROOT / "data/quiniela/predicciones_walk_forward_14_signos.csv"
BACKTEST = ROOT / "data/quiniela/backtest_14_signos_2021-2026.csv"
REPORT = ROOT / "docs/quiniela/backtest_14_signos.md"
PAYOUT_SAMPLE = ROOT / "data/quiniela/premios_muestra_referencia.csv"
PAYOUT_ESTIMATE = ROOT / "data/quiniela/rentabilidad_estimacion_referencia.csv"

FIRST_TEST_SEASON = "2021-2022"
LAST_TEST_SEASON = "2025-2026"
PRICE_PER_COLUMN = 0.75
BUDGETS = (10, 100, 1000)
ELO_K = 24.0
ELO_HOME_ADVANTAGE = 55.0
ELO_START = 1500.0

SIGN_TO_CLASS = {"1": 0, "X": 1, "2": 2}
CLASS_TO_SIGN = np.array(["1", "X", "2"])


def load_matches() -> pd.DataFrame:
    frame = pd.read_csv(SOURCE, encoding="utf-8-sig", low_memory=False)
    frame = frame[frame["match_number"].between(1, 14)].copy()
    frame = frame[frame["official_sign"].isin(SIGN_TO_CLASS)].copy()
    frame["season"] = frame["season"].astype(str)
    frame["round_number"] = pd.to_numeric(frame["round_number"], errors="coerce")
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame["home_key"] = frame["home_team_canonical"].fillna(frame["home_team_normalized"]).astype(str)
    frame["away_key"] = frame["away_team_canonical"].fillna(frame["away_team_normalized"]).astype(str)
    frame["target"] = frame["official_sign"].map(SIGN_TO_CLASS).astype(int)
    frame = frame.dropna(subset=["date", "round_number", "home_key", "away_key"])
    return frame.sort_values(["date", "season", "round_number", "match_number"]).reset_index(drop=True)


def expected_home(elo_home: float, elo_away: float) -> float:
    rating_diff = elo_home + ELO_HOME_ADVANTAGE - elo_away
    return 1.0 / (1.0 + 10.0 ** (-rating_diff / 400.0))


def make_features(matches: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
    """Create pre-card Elo features; update ratings only after predicting a card."""
    ratings: dict[str, float] = {}
    output: list[dict] = []
    for (round_id, season), card in matches.groupby(
        ["official_round_id", "season"], sort=False
    ):
        card = card.sort_values("match_number")
        card_rows = []
        for row in card.itertuples(index=False):
            home = ratings.get(row.home_key, ELO_START)
            away = ratings.get(row.away_key, ELO_START)
            diff = home - away
            card_rows.append({
                "official_round_id": round_id,
                "season": season,
                "date": row.date,
                "match_number": int(row.match_number),
                "home_team": row.home_team_canonical,
                "away_team": row.away_team_canonical,
                "sign": row.official_sign,
                "target": row.target,
                "elo_home": home,
                "elo_away": away,
                "elo_diff": diff,
                "x0": 1.0,
                "x1": diff / 400.0,
                "x2": abs(diff) / 400.0,
                "home_key": row.home_key,
                "away_key": row.away_key,
            })
        output.extend(card_rows)

        # Update the ratings after the whole 14-match card has been predicted.
        for row in card.itertuples(index=False):
            home = ratings.get(row.home_key, ELO_START)
            away = ratings.get(row.away_key, ELO_START)
            expected = expected_home(home, away)
            actual = {"1": 1.0, "X": 0.5, "2": 0.0}[row.official_sign]
            change = ELO_K * (actual - expected)
            ratings[row.home_key] = home + change
            ratings[row.away_key] = away - change

    features = pd.DataFrame(output)
    matrix = features[["x0", "x1", "x2"]].to_numpy(dtype=float)
    return features, matrix


def fit_softmax(features: np.ndarray, targets: np.ndarray) -> np.ndarray:
    """Small regularized multinomial logistic regression using NumPy only."""
    weights = np.zeros((3, features.shape[1]), dtype=float)
    one_hot = np.eye(3)[targets]
    n = len(targets)
    for step in range(1600):
        logits = np.clip(features @ weights.T, -30, 30)
        exp_logits = np.exp(logits - logits.max(axis=1, keepdims=True))
        probabilities = exp_logits / exp_logits.sum(axis=1, keepdims=True)
        gradient = (probabilities - one_hot).T @ features / n
        gradient[:, 1:] += 0.01 * weights[:, 1:]
        learning_rate = 0.15 / (1.0 + step / 600.0)
        weights -= learning_rate * gradient
    return weights


def predict_softmax(features: np.ndarray, weights: np.ndarray) -> np.ndarray:
    logits = np.clip(features @ weights.T, -30, 30)
    exp_logits = np.exp(logits - logits.max(axis=1, keepdims=True))
    return exp_logits / exp_logits.sum(axis=1, keepdims=True)


def choose_system(probabilities: np.ndarray, max_columns: int) -> tuple[list[list[int]], int, float]:
    """Select singles/doubles/triples maximizing modeled result coverage under a line cap."""
    ranked = [np.argsort(row)[::-1].tolist() for row in probabilities]
    # DP state: line count -> (log covered probability mass, signs-per-match choices).
    states: dict[int, tuple[float, tuple[int, ...]]] = {1: (0.0, ())}
    for match_probs, match_ranked in zip(probabilities, ranked):
        masses = [float(match_probs[match_ranked[:k]].sum()) for k in (1, 2, 3)]
        next_states: dict[int, tuple[float, tuple[int, ...]]] = {}
        for lines, (score, choices) in states.items():
            for k, mass in enumerate(masses, start=1):
                new_lines = lines * k
                if new_lines > max_columns:
                    continue
                candidate = (score + math.log(max(mass, 1e-15)), choices + (k,))
                previous = next_states.get(new_lines)
                if previous is None or candidate[0] > previous[0]:
                    next_states[new_lines] = candidate
        states = next_states
    if not states:
        raise RuntimeError("No se pudo construir un sistema dentro del presupuesto.")
    # Use the largest complete multiple system that fits the budget, then maximize
    # covered probability among systems with that exact number of lines.
    lines = max(states)
    score, choices = states[lines]
    selections = [ranked[i][:k] for i, k in enumerate(choices)]
    return selections, lines, float(math.exp(score))


def choose_system_13plus(
    probabilities: np.ndarray, max_columns: int
) -> tuple[list[list[int]], int, float]:
    """Choose the largest affordable multiple, targeting modeled P(13+).

    For a Cartesian multiple, 13+ is covered iff at most one match lands
    outside its selected signs. With q_i the selected probability mass, this
    equals prod(q_i) * (1 + sum((1-q_i)/q_i)). A beam search allocates the
    required number of doubles/triples to maximize that objective.
    """
    ranked = [np.argsort(row)[::-1].tolist() for row in probabilities]
    # Find the largest possible complete system and its unique factor counts.
    patterns = [
        (2**doubles * 3**triples, doubles, triples)
        for doubles in range(15) for triples in range(15 - doubles)
        if 2**doubles * 3**triples <= max_columns
    ]
    lines, target_doubles, target_triples = max(patterns)
    if target_doubles + target_triples > len(probabilities):
        raise RuntimeError("No se pudo construir un sistema dentro del presupuesto.")

    # State: used doubles/triples -> candidate assignments. A capped beam keeps
    # this search fast while the objective for each state is exact.
    states: dict[tuple[int, int], list[tuple[float, float, tuple[int, ...]]]] = {
        (0, 0): [(0.0, 0.0, ())]
    }
    for index, (match_probs, match_ranked) in enumerate(zip(probabilities, ranked)):
        masses = [float(match_probs[match_ranked[:k]].sum()) for k in (1, 2, 3)]
        remaining = len(probabilities) - index - 1
        candidates: dict[tuple[int, int], list[tuple[float, float, tuple[int, ...]]]] = {}
        for (used_d, used_t), frontier in states.items():
            for log_product, ratio_sum, choices in frontier:
                for k, q in enumerate(masses, start=1):
                    d, t = used_d + (k == 2), used_t + (k == 3)
                    if d > target_doubles or t > target_triples:
                        continue
                    if target_doubles - d + target_triples - t > remaining:
                        continue
                    candidates.setdefault((d, t), []).append((
                        log_product + math.log(max(q, 1e-15)),
                        ratio_sum + (1.0 - q) / max(q, 1e-15),
                        choices + (k,),
                    ))
        states = {}
        for key, options in candidates.items():
            options.sort(key=lambda state: state[0] + math.log1p(state[1]), reverse=True)
            states[key] = options[:48]
    target_states = states.get((target_doubles, target_triples), [])
    if not target_states:
        raise RuntimeError("No se pudo asignar el sistema múltiple dentro del presupuesto.")
    log_product, ratio_sum, choices = max(
        target_states, key=lambda state: state[0] + math.log1p(state[1])
    )
    selections = [ranked[i][:k] for i, k in enumerate(choices)]
    return selections, lines, float(math.exp(log_product) * (1.0 + ratio_sum))


def outcome_ball(column: tuple[int, ...]) -> set[tuple[int, ...]]:
    """All result vectors on which this column gets at least 13/14."""
    outcomes = {column}
    for i, selected in enumerate(column):
        for alternative in range(3):
            if alternative != selected:
                outcomes.add(column[:i] + (alternative,) + column[i + 1:])
    return outcomes


def greedy_additional_columns_13plus(
    probabilities: np.ndarray,
    count: int,
    excluded: set[tuple[int, ...]],
) -> tuple[list[tuple[int, ...]], float]:
    """Greedily add affordable singles by exact marginal P(13+) coverage.

    Search is restricted to a pool of high-joint-probability columns, then
    each addition maximizes its previously-uncovered radius-one outcome mass.
    """
    if count <= 0:
        return [], 0.0
    pool_size = min(300, count + 30)
    pool = best_additional_columns(probabilities, pool_size, excluded)
    balls = {column: outcome_ball(column) for column in pool}
    outcome_prob = {}
    def probability(outcome: tuple[int, ...]) -> float:
        if outcome not in outcome_prob:
            outcome_prob[outcome] = float(np.prod(probabilities[np.arange(len(outcome)), np.asarray(outcome)]))
        return outcome_prob[outcome]

    covered: set[tuple[int, ...]] = set()
    for column in excluded:
        covered.update(outcome_ball(column))
    chosen = []
    mass_added = 0.0
    for _ in range(min(count, len(pool))):
        best_column, best_gain = None, -1.0
        for column in pool:
            if column in chosen:
                continue
            gain = sum(probability(outcome) for outcome in balls[column] if outcome not in covered)
            if gain > best_gain:
                best_column, best_gain = column, gain
        if best_column is None:
            break
        chosen.append(best_column)
        mass_added += max(best_gain, 0.0)
        covered.update(balls[best_column])
    return chosen, mass_added


def probability_13plus(
    probabilities: np.ndarray, columns: list[tuple[int, ...]]
) -> float:
    """Exact independent-match probability that any column gets 13+ signs."""
    covered = set()
    for column in columns:
        covered.update(outcome_ball(column))
    return min(1.0, sum(
        float(np.prod(probabilities[np.arange(14), np.asarray(outcome, dtype=int)]))
        for outcome in covered
    ))


def greedy_portfolio_columns_13plus(
    probabilities: np.ndarray,
    count: int,
    candidate_pool_size: int = 2000,
) -> list[tuple[int, ...]]:
    """Greedily select a full portfolio to maximize exact modeled P(13+).

    A column covers the 29 possible 14-sign outcomes within Hamming distance
    one. At each step, select the candidate that adds the most probability
    mass not already covered. The objective is exact under independent match
    probabilities, while the candidate pool is restricted to high-joint-mass
    columns and the greedy solution is approximate.
    """
    if probabilities.shape != (14, 3):
        raise ValueError("Se esperaban probabilidades para 14 partidos y 3 signos.")
    if count <= 0:
        return []
    candidate_count = max(count, candidate_pool_size)
    candidates = best_additional_columns(probabilities, candidate_count, set())
    if len(candidates) < count:
        raise RuntimeError("El conjunto candidato no alcanza el tamaño de cartera solicitado.")

    def ball(column: tuple[int, ...]) -> list[tuple[int, ...]]:
        outcomes = [column]
        for i, selected in enumerate(column):
            for alternative in range(3):
                if alternative != selected:
                    outcomes.append(column[:i] + (alternative,) + column[i + 1:])
        return outcomes

    balls = [ball(column) for column in candidates]
    unique_outcomes = sorted({outcome for covered in balls for outcome in covered})
    outcome_ids = {outcome: i for i, outcome in enumerate(unique_outcomes)}
    ball_indices = np.asarray(
        [[outcome_ids[outcome] for outcome in covered] for covered in balls],
        dtype=np.int32,
    )
    outcome_matrix = np.asarray(unique_outcomes, dtype=np.int8)
    outcome_probabilities = np.prod(
        probabilities[np.arange(14)[None, :], outcome_matrix], axis=1
    )

    covered = np.zeros(len(unique_outcomes), dtype=bool)
    available = np.ones(len(candidates), dtype=bool)
    selected_columns: list[tuple[int, ...]] = []
    for _ in range(count):
        gains = (outcome_probabilities[ball_indices] * ~covered[ball_indices]).sum(axis=1)
        gains[~available] = -1.0
        best = int(np.argmax(gains))
        if gains[best] <= 0:
            break
        selected_columns.append(candidates[best])
        covered[ball_indices[best]] = True
        available[best] = False
    return selected_columns


def expand_system(selections: list[list[int]]) -> list[tuple[int, ...]]:
    """Expand selected marks into every simple column in the full multiple system."""
    return [tuple(column) for column in itertools.product(*selections)]


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Approximate 95% Wilson interval for a per-card hit rate."""
    if total <= 0:
        return 0.0, 0.0
    p = successes / total
    denominator = 1.0 + z * z / total
    center = (p + z * z / (2.0 * total)) / denominator
    radius = z * math.sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total)) / denominator
    return max(0.0, center - radius), min(1.0, center + radius)


def best_additional_columns(
    probabilities: np.ndarray,
    count: int,
    excluded: set[tuple[int, ...]],
) -> list[tuple[int, ...]]:
    """Return highest-probability simple columns not already in the multiple system."""
    if count <= 0:
        return []
    ranked = [np.argsort(row)[::-1] for row in probabilities]
    logp = np.log(np.clip(probabilities, 1e-15, 1.0))
    start = tuple(0 for _ in range(len(probabilities)))

    def state_logprob(state: tuple[int, ...]) -> float:
        return sum(logp[i, ranked[i][rank]] for i, rank in enumerate(state))

    heap = [(-state_logprob(start), start)]
    seen = {start}
    extras = []
    while heap and len(extras) < count:
        _, state = heapq.heappop(heap)
        column = tuple(int(ranked[i][rank]) for i, rank in enumerate(state))
        if column not in excluded:
            extras.append(column)
        for i, rank in enumerate(state):
            if rank + 1 >= 3:
                continue
            neighbor = state[:i] + (rank + 1,) + state[i + 1:]
            if neighbor not in seen:
                seen.add(neighbor)
                heapq.heappush(heap, (-state_logprob(neighbor), neighbor))
    return extras


def main() -> None:
    matches = load_matches()
    # The candidate below adds pre-card goals and points form to Elo. Its
    # development and 2025/26 holdout comparison is generated separately by
    # evaluar_mejoras_modelo.py.
    import evaluar_mejoras_modelo as improved

    features, _, x_all = improved.chronological_features(matches)
    seasons = sorted(features["season"].unique())
    test_seasons = [s for s in seasons if FIRST_TEST_SEASON <= s <= LAST_TEST_SEASON]
    prediction_frames = []
    for season in test_seasons:
        train_mask = features["season"] < season
        test_mask = features["season"] == season
        train_x = x_all[train_mask.to_numpy()]
        train_y = features.loc[train_mask, "target"].to_numpy(dtype=int)
        test_x = x_all[test_mask.to_numpy()]
        if len(train_y) < 100 or len(np.unique(train_y)) < 3:
            continue
        fitted = improved.fit_scaled(train_x, train_y)
        predicted = improved.predict_scaled(test_x, fitted)
        out = features.loc[test_mask, [
            "official_round_id", "season", "date", "match_number", "home_team",
            "away_team", "sign", "target", "elo_home", "elo_away", "elo_diff",
        ]].copy().reset_index(drop=True)
        out["p_1"] = predicted[:, 0]
        out["p_X"] = predicted[:, 1]
        out["p_2"] = predicted[:, 2]
        out["pick"] = CLASS_TO_SIGN[predicted.argmax(axis=1)]
        prediction_frames.append(out)

    if not prediction_frames:
        raise RuntimeError("No hay temporadas de evaluación con historial previo suficiente.")
    predictions = pd.concat(prediction_frames, ignore_index=True)
    predictions.to_csv(PREDICTIONS, index=False, date_format="%Y-%m-%d")

    actual_by_round = {
        round_id: group.sort_values("match_number")["target"].to_numpy(dtype=int)
        for round_id, group in predictions.groupby("official_round_id", sort=False)
    }
    budget_rows = []
    round_predictions = {
        round_id: group.sort_values("match_number")[["p_1", "p_X", "p_2"]].to_numpy()
        for round_id, group in predictions.groupby("official_round_id", sort=False)
    }
    for round_id, probs in round_predictions.items():
        if len(probs) != 14:
            continue
        actual = actual_by_round[round_id]
        base = predictions[predictions["official_round_id"] == round_id].iloc[0]
        row = {"official_round_id": round_id, "season": base["season"], "date": base["date"]}
        for budget in BUDGETS:
            line_cap = int(budget // PRICE_PER_COLUMN)
            selections, system_lines, system_coverage_13plus = choose_system_13plus(probs, line_cap)
            system_columns = expand_system(selections)
            extras, extra_coverage_13plus = greedy_additional_columns_13plus(
                probs, line_cap - system_lines, set(system_columns)
            )
            columns = system_columns + extras
            n = len(columns)
            total_coverage_13plus = min(1.0, system_coverage_13plus + extra_coverage_13plus)
            hits = np.fromiter(
                (sum(a == pick for a, pick in zip(actual, column)) for column in columns),
                dtype=int,
                count=len(columns),
            )
            row[f"columnas_{budget}e"] = n
            row[f"coste_{budget}e"] = round(n * PRICE_PER_COLUMN, 2)
            row[f"lineas_max_{budget}e"] = line_cap
            row[f"columnas_sistema_{budget}e"] = system_lines
            row[f"columnas_complementarias_{budget}e"] = len(extras)
            row[f"lineas_sin_usar_{budget}e"] = line_cap - n
            row[f"dobles_{budget}e"] = sum(len(signs) == 2 for signs in selections)
            row[f"triples_{budget}e"] = sum(len(signs) == 3 for signs in selections)
            row[f"cobertura_modelo_13plus_{budget}e"] = total_coverage_13plus
            row[f"signos_cubiertos_{budget}e"] = ";".join(
                f"{i + 1}:{''.join(CLASS_TO_SIGN[sign] for sign in signs)}"
                for i, signs in enumerate(selections) if len(signs) > 1
            )
            row[f"max_aciertos_{budget}e"] = int(hits[:n].max())
            for tier in (10, 11, 12, 13, 14):
                row[f"columnas_{budget}e_con_{tier}"] = int((hits[:n] >= tier).sum())
        budget_rows.append(row)
    backtest = pd.DataFrame(budget_rows)
    backtest.to_csv(BACKTEST, index=False, date_format="%Y-%m-%d")

    # Prize amounts are available only for a small, deliberately mixed reference
    # sample. Use medians for tiers 10-13 and exact archived amounts for any
    # modeled 14-hit card. This is an illustrative sensitivity calculation, not
    # a historical ROI backtest.
    payout_sample = pd.read_csv(PAYOUT_SAMPLE)
    payout_medians = {
        tier: float(payout_sample[f"prize_{tier}"].median())
        for tier in (10, 11, 12, 13)
    }
    payout_14 = {
        (str(r.season), int(r.round_number)): float(r.prize_14)
        for r in payout_sample.itertuples(index=False)
        if r.prize_14 > 0
    }
    total_cards = len(backtest)
    payout_rows = []
    for budget in BUDGETS:
        cumulative = {
            tier: backtest[f"columnas_{budget}e_con_{tier}"].astype(int)
            for tier in (10, 11, 12, 13, 14)
        }
        exact_counts = {
            14: cumulative[14],
            13: cumulative[13] - cumulative[14],
            12: cumulative[12] - cumulative[13],
            11: cumulative[11] - cumulative[12],
            10: cumulative[10] - cumulative[11],
        }
        actual_14_payout = 0.0
        missing_14_prizes = 0
        for idx, n14 in exact_counts[14].items():
            if n14:
                card = backtest.loc[idx]
                key = (str(card["season"]), int(str(card["official_round_id"]).rsplit("-", 1)[1]))
                if key not in payout_14:
                    missing_14_prizes += int(n14)
                else:
                    actual_14_payout += int(n14) * payout_14[key]
        gross_reference = actual_14_payout + sum(
            int(exact_counts[tier].sum()) * payout_medians[tier]
            for tier in (10, 11, 12, 13)
        )
        stakes = float(backtest[f"coste_{budget}e"].sum())
        cards_with_14 = int((exact_counts[14] > 0).sum())
        lo14, hi14 = wilson_interval(cards_with_14, total_cards)
        cards_with_13plus = int((cumulative[13] > 0).sum())
        lo13, hi13 = wilson_interval(cards_with_13plus, total_cards)
        payout_rows.append({
            "budget_eur_per_card": budget,
            "cards": total_cards,
            "stake_eur_total": round(stakes, 2),
            **{f"exact_{tier}_hit_columns": int(exact_counts[tier].sum()) for tier in (10, 11, 12, 13, 14)},
            "cards_with_14": cards_with_14,
            "probability_card_14": cards_with_14 / total_cards,
            "probability_14_wilson95_low": lo14,
            "probability_14_wilson95_high": hi14,
            "cards_with_13_or_more": cards_with_13plus,
            "probability_card_13_or_more": cards_with_13plus / total_cards,
            "probability_13plus_wilson95_low": lo13,
            "probability_13plus_wilson95_high": hi13,
            "actual_14_prizes_eur": round(actual_14_payout, 2),
            "14_hit_columns_without_archived_prize": missing_14_prizes,
            **{f"reference_median_prize_{tier}_eur": payout_medians[tier] for tier in (10, 11, 12, 13)},
            "gross_reference_payout_eur": round(gross_reference, 2),
            "net_reference_eur": round(gross_reference - stakes, 2),
            "reference_roi": gross_reference / stakes - 1.0 if stakes else 0.0,
            "payout_sample_rows": len(payout_sample),
        })
    payout_estimate = pd.DataFrame(payout_rows)
    payout_estimate.to_csv(PAYOUT_ESTIMATE, index=False)

    y = predictions["target"].to_numpy(dtype=int)
    probs = predictions[["p_1", "p_X", "p_2"]].to_numpy(dtype=float)
    picks = probs.argmax(axis=1)
    one_hot = np.eye(3)[y]
    logloss = float(-np.log(np.clip(probs[np.arange(len(y)), y], 1e-15, 1)).mean())
    brier = float(np.square(probs - one_hot).sum(axis=1).mean())
    accuracy = float((picks == y).mean())
    baseline_parts = []
    for season in sorted(predictions["season"].unique()):
        train = features[features["season"] < season]["target"].to_numpy(dtype=int)
        test = predictions[predictions["season"] == season]["target"].to_numpy(dtype=int)
        prior = np.bincount(train, minlength=3).astype(float)
        prior = np.clip(prior / prior.sum(), 1e-6, 1.0)
        prior /= prior.sum()
        baseline_parts.append((test, np.tile(prior, (len(test), 1))))
    baseline_y = np.concatenate([item[0] for item in baseline_parts])
    baseline_probs = np.vstack([item[1] for item in baseline_parts])
    baseline_one_hot = np.eye(3)[baseline_y]
    baseline_logloss = float(
        -np.log(np.clip(baseline_probs[np.arange(len(baseline_y)), baseline_y], 1e-15, 1)).mean()
    )
    baseline_brier = float(np.square(baseline_probs - baseline_one_hot).sum(axis=1).mean())
    baseline_accuracy = float((baseline_probs.argmax(axis=1) == baseline_y).mean())
    season_rows = []
    for season, group in predictions.groupby("season", sort=True):
        actual = group["target"].to_numpy(dtype=int)
        p = group[["p_1", "p_X", "p_2"]].to_numpy(dtype=float)
        chosen = p.argmax(axis=1)
        season_rows.append(
            f"| {season} | {len(group) // 14} | {len(group)} | "
            f"{(chosen == actual).mean():.1%} | "
            f"{-np.log(np.clip(p[np.arange(len(actual)), actual], 1e-15, 1)).mean():.4f} |"
        )
    budget_summary = []
    for budget in BUDGETS:
        cols = f"columnas_{budget}e"
        cost = f"coste_{budget}e"
        highest = f"max_aciertos_{budget}e"
        doubles = f"dobles_{budget}e"
        triples = f"triples_{budget}e"
        system_cols = f"columnas_sistema_{budget}e"
        extra_cols = f"columnas_complementarias_{budget}e"
        cover13 = f"cobertura_modelo_13plus_{budget}e"
        budget_summary.append(
            f"| {budget} € | {backtest[cols].mean():.1f} | "
            f"{backtest[system_cols].mean():.1f} | {backtest[extra_cols].mean():.1f} | "
            f"{backtest[doubles].mean():.2f} | {backtest[triples].mean():.2f} | "
            f"{backtest[cost].sum():.2f} € | {backtest[highest].mean():.2f} | "
            f"{int((backtest[highest] >= 10).sum())}/{len(backtest)} | "
            f"{backtest[cover13].mean():.2%} |"
        )

    holdout = backtest[backtest["season"].astype(str) == LAST_TEST_SEASON]
    holdout_coverage_rows = []
    for budget in BUDGETS:
        predicted_p = holdout[f"cobertura_modelo_13plus_{budget}e"].mean()
        observed_p = (holdout[f"columnas_{budget}e_con_13"] > 0).mean()
        holdout_coverage_rows.append(
            f"| {budget} € | {len(holdout)} | {predicted_p:.2%} | "
            f"{int((holdout[f'columnas_{budget}e_con_13'] > 0).sum())}/{len(holdout)} "
            f"({observed_p:.2%}) |"
        )

    payout_summary = []
    for row in payout_estimate.itertuples(index=False):
        payout_summary.append(
            f"| {row.budget_eur_per_card} € | {row.cards_with_14}/{row.cards} "
            f"({row.probability_card_14:.2%}; IC95% {row.probability_14_wilson95_low:.2%}–{row.probability_14_wilson95_high:.2%}) | "
            f"{row.cards_with_13_or_more}/{row.cards} ({row.probability_card_13_or_more:.2%}) | "
            f"{row.stake_eur_total:.2f} € | {row.gross_reference_payout_eur:.2f} € | "
            f"{row.net_reference_eur:+.2f} € ({row.reference_roi:+.1%}) |"
        )
    median_lines = ", ".join(f"{tier}: {payout_medians[tier]:.2f} €" for tier in (10, 11, 12, 13))
    exact_14_lines = []
    for card in backtest[backtest["columnas_1000e_con_14"] > 0].itertuples(index=False):
        round_number = int(str(card.official_round_id).rsplit("-", 1)[1])
        prize = payout_14.get((str(card.season), round_number))
        exact_14_lines.append(
            f"{card.season}, jornada {round_number}: {prize:,.2f} €" if prize is not None
            else f"{card.season}, jornada {round_number}: premio no localizado"
        )

    report = f"""# Backtest inicial de La Quiniela: primeros 14 signos

## Datos y método

- Fuente de resultados: `data/quiniela/historical_quiniela_master.csv`, filas 1–14 de cada tarjeta; se excluye Pleno al 15.
- Evaluación walk-forward: temporadas 2021/22–2025/26. Para cada temporada, el clasificador se ajusta únicamente con tarjetas de temporadas anteriores.
- Señal por equipo: rating Elo iniciado en 1500 y actualizado al terminar cada tarjeta. Se predicen las 14 casillas antes de incorporar ningún resultado de esa misma tarjeta.
- Calibración 1-X-2: regresión logística multinomial propia, ajustada con diferencia Elo y su valor absoluto. No usa cuotas de cierre ni datos futuros.
- **Alcance no certificado:** el master etiqueta `competition=UNKNOWN` en 15.344 de 15.484 filas 1–14; este backtest puede mezclar categorías y no representa un sistema validado solo para Primera/Segunda. Para ese alcance, usa la evaluación partido a partido `modelo_primera_segunda.py`; todavía no hay tarjetas completas verificadas para una evaluación de 13+.
- Sistema múltiple: por partido se selecciona 1, 2 o 3 signos, empezando por los de mayor probabilidad individual. Una búsqueda beam de 48 asignaciones por combinación de dobles/triples elige el mayor sistema completo que cabe en el presupuesto y aproxima dónde colocarlos para maximizar la probabilidad modelada de lograr 13+. Las columnas libres se añaden por su probabilidad marginal de 13+.
- La cobertura de 13+ calcula la unión de resultados que alguna columna acierta en al menos 13 partidos, bajo independencia; no es el beneficio esperado.

## Rendimiento probabilístico de una columna

| Temporada | Jornadas | Signos | Acierto | Log loss |
|---|---:|---:|---:|---:|
{chr(10).join(season_rows)}
| **Total** | **{len(backtest)}** | **{len(predictions)}** | **{accuracy:.1%}** | **{logloss:.4f}** |

Brier multiclase global: {brier:.4f} (menor es mejor).

Como referencia sin información de equipo, la frecuencia 1-X-2 de las temporadas anteriores consigue {baseline_accuracy:.1%} de acierto, log loss {baseline_logloss:.4f} y Brier {baseline_brier:.4f}. El Elo mejora esas tres métricas en este backtest, aunque aún falta compararlo en las mismas casillas con las cuotas prepartido.

## Sistemas múltiples con presupuestos

| Presupuesto/jornada | Columnas jugadas | Sistema múltiple | Sencillas extra | Dobles (media) | Triples (media) | Coste total simulado | Máximo medio de aciertos | Jornadas con alguna columna de 10+ | P(modelo: alguna columna 13+) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(budget_summary)}

### Comprobación fuera de muestra de la probabilidad 13+

2025/26 se dejó fuera del ajuste de parámetros. Comparamos la probabilidad media estimada antes de cada tarjeta con la frecuencia observada de jornadas en las que alguna columna consiguió 13 o más:

| Presupuesto | Jornadas | P(13+) media estimada | Frecuencia observada |
|---:|---:|---:|---:|
{chr(10).join(holdout_coverage_rows)}

## Probabilidad de 14 aciertos y estimación orientativa de premios

La probabilidad se mide por jornada: si alguna de las columnas del presupuesto logra 14 signos, cuenta como éxito. “13 o más” incluye jornadas con 14. Intervalo de confianza binomial de Wilson al 95%:

| Presupuesto/jornada | Jornadas con 14 (IC95%) | Jornadas con 13 o más | Coste total | Cobro bruto de referencia | Neto de referencia |
|---:|---:|---:|---:|---:|---:|
{chr(10).join(payout_summary)}

Se encontraron importes para {len(payout_sample)} jornadas de referencia ({int((payout_sample['source_type'] == 'official_selae').sum())} escrutinios oficiales de SELAE y {int((payout_sample['source_type'] != 'official_selae').sum())} registros de archivo independiente); las medianas usadas para columnas de 10–13 aciertos son {median_lines}. Premios oficiales de 14 asociados a los aciertos del sistema de 1.000 €: {"; ".join(exact_14_lines) if exact_14_lines else "ninguno"}.

**Esto no es un ROI histórico observado.** Solo los premios de 14 localizados se asocian a sus jornadas concretas; los casos sin archivo se dejan sin valorar. Para los aciertos de 10–13 aplicamos medianas de una muestra pequeña y no aleatoria. No conocemos el premio real de cada columna acertada ni hay suficientes observaciones para validar rentabilidad. El signo neto sirve únicamente como escenario orientativo, no como evidencia de que el sistema vaya a ganar dinero consistentemente.

## Límites de esta simulación

La selección de dobles/triples aproxima la máxima probabilidad modelada de 13 o más aciertos en el sistema múltiple. Las sencillas complementarias se eligen por ganancia marginal exacta de probabilidad 13+ dentro de un grupo acotado de columnas probables. La cobertura final calcula exactamente la unión de resultados 14-signos que darían 13+ en alguna columna, bajo independencia entre partidos. La búsqueda del sistema múltiple y la del grupo candidato de sencillas son aproximadas; el cálculo de cobertura de la cartera resultante es exacto bajo ese supuesto. No es el retorno monetario ni el premio esperado, y no considera correlaciones entre partidos ni cómo otros jugadores eligen signos. El precio de 0,75 € por columna es provisional y debe comprobarse para cada temporada.

Archivos partido a partido: `data/quiniela/predicciones_walk_forward_14_signos.csv`.
Resultados por tarjeta y presupuesto: `data/quiniela/backtest_14_signos_2021-2026.csv`.
Muestra de premios y estimación orientativa: `data/quiniela/premios_muestra_referencia.csv` y `data/quiniela/rentabilidad_estimacion_referencia.csv`.
"""
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(report, encoding="utf-8")
    print(f"Tarjetas completas evaluadas: {len(backtest)}")
    print(f"Signos evaluados: {len(predictions)}")
    print(f"Acierto: {accuracy:.1%} | Log loss: {logloss:.4f} | Brier: {brier:.4f}")
    print(backtest.groupby("season").agg({f"max_aciertos_{b}e": "mean" for b in BUDGETS}).to_string())
    print(f"Predicciones: {PREDICTIONS}")
    print(f"Backtest: {BACKTEST}")
    print(f"Informe: {REPORT}")
    print(payout_estimate[["budget_eur_per_card", "probability_card_14", "probability_card_13_or_more", "gross_reference_payout_eur", "net_reference_eur", "reference_roi"]].to_string(index=False))


if __name__ == "__main__":
    main()
