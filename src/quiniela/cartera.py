"""Construcción de boletos de Quiniela a partir de probabilidades 1-X-2.

Selecciona sistemas de simples/dobles/triples y columnas sencillas adicionales
para maximizar la probabilidad modelada de 13+ aciertos bajo independencia
entre partidos. No estima premios ni optimiza valor esperado.

Las probabilidades se pasan como matriz (14, 3) en el orden 1, X, 2.
"""
from __future__ import annotations

import heapq
import itertools
import math

import numpy as np

PRICE_PER_COLUMN = 0.75
BUDGETS = (10, 100, 1000)
SIGN_TO_CLASS = {"1": 0, "X": 1, "2": 2}
CLASS_TO_SIGN = np.array(["1", "X", "2"])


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
