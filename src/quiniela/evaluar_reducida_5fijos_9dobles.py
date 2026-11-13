"""Test the remembered 5-singles + 9-doubles / 9-column Quiniela wheel."""
from __future__ import annotations

from itertools import combinations, product
from math import comb
from pathlib import Path
import heapq

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
Q = ROOT / "data/quiniela"
PRED = Q / "predicciones_tarjetas_oficiales_walk_forward.csv"
PRIZES = Q / "premios_apuestaquiniela_2024_2026.csv"
OUT = Q / "backtest_5fijos_9dobles_9columnas.csv"
SUMMARY = Q / "resumen_5fijos_9dobles_9columnas.csv"
REPORT = ROOT / "docs/quiniela/sistema_5fijos_9dobles_9columnas.md"
PRICE = 0.75
SIGNS = ("1", "X", "2")


def encode(outcomes: np.ndarray) -> np.ndarray:
    weights = (3 ** np.arange(13, -1, -1)).astype(np.int64)
    return outcomes.astype(np.int64) @ weights


def neighborhood(columns: np.ndarray, radius: int) -> np.ndarray:
    """All 1X2 outcomes within Hamming radius of one or more columns."""
    all_outcomes = []
    for column in columns:
        outcomes = [column.copy()]
        for distance in range(1, radius + 1):
            for positions in combinations(range(14), distance):
                for replacements in product((0, 1), repeat=distance):
                    changed = column.copy()
                    for position, replacement in zip(positions, replacements):
                        alternatives = [x for x in range(3) if x != column[position]]
                        changed[position] = alternatives[replacement]
                    outcomes.append(changed)
        all_outcomes.extend(outcomes)
    return np.unique(encode(np.asarray(all_outcomes, dtype=np.int8)))


def probability_covered(probabilities: np.ndarray, ids: np.ndarray) -> float:
    # Decode base-3 ids to 14 signs; no enumeration of all 3^14 outcomes.
    digits = np.empty((len(ids), 14), dtype=np.int8)
    rest = ids.astype(np.int64).copy()
    for position in range(13, -1, -1):
        digits[:, position] = rest % 3
        rest //= 3
    mass = np.ones(len(ids), dtype=float)
    for i in range(14):
        mass *= probabilities[i, digits[:, i]]
    return float(mass.sum())


def conditional_binary_coverage(columns: np.ndarray, binary_mass: np.ndarray) -> dict[str, float]:
    patterns = np.asarray(list(product((0, 1), repeat=9)), dtype=np.int8)
    distance = (patterns[:, None, :] != columns[None, :, :]).sum(axis=2).min(axis=1)
    return {
        "conditional_exact14_uniform": float((distance == 0).mean()),
        "conditional_13plus_uniform": float((distance <= 1).mean()),
        "conditional_11plus_uniform": float((distance <= 3).mean()),
        "conditional_p14_model": float(binary_mass[distance == 0].sum()),
        "conditional_p13plus_model": float(binary_mass[distance <= 1].sum()),
        "conditional_p11plus_model": float(binary_mass[distance <= 3].sum()),
    }


def make_reduced_system(p: np.ndarray, n_columns: int = 9):
    """Pick 5 most certain singles, then greedily cover P(13+) with 9 rows."""
    order = np.argsort(p, axis=1)[:, ::-1]
    top_probability = p.max(axis=1)
    singles = np.argsort(top_probability)[-5:]
    doubles = np.array([i for i in range(14) if i not in set(singles)], dtype=int)
    fixed = order[singles, 0]
    double_signs = order[doubles, :2]
    binary = np.asarray(list(product((0, 1), repeat=9)), dtype=np.int8)
    candidates = np.zeros((len(binary), 14), dtype=np.int8)
    candidates[:, singles] = fixed
    candidates[:, doubles] = double_signs[np.arange(9)[None, :], binary]

    # Conditional binary probability of every pattern, given that all five
    # singles are right and each actual sign falls within its corresponding
    # double. The design goal is to cover 1-error Hamming balls (13+ hits).
    binary_mass = np.ones(len(binary), dtype=float)
    for double_idx, match_idx in enumerate(doubles):
        selected_mass = p[match_idx, double_signs[double_idx]]
        conditional = selected_mass / selected_mass.sum()
        binary_mass *= conditional[binary[:, double_idx]]
    distances = (binary[:, None, :] != binary[None, :, :]).sum(axis=2)
    covered = np.zeros(len(binary), dtype=bool)
    selected = []
    for _ in range(n_columns):
        gains = np.array([
            binary_mass[(distances[:, idx] <= 1) & ~covered].sum()
            for idx in range(len(binary))
        ])
        if selected:
            gains[selected] = -1.0
        choice = int(gains.argmax())
        selected.append(choice)
        covered |= distances[:, choice] <= 1
    selected_columns = candidates[selected]
    binary_columns = binary[selected]
    return selected_columns, singles, doubles, binary_columns, conditional_binary_coverage(binary_columns, binary_mass)


def top_probability_columns(p: np.ndarray, count: int = 9) -> np.ndarray:
    order = np.argsort(p, axis=1)[:, ::-1]
    logp = np.log(np.clip(p, 1e-15, 1.0))

    def score(state):
        return float(sum(logp[i, order[i, rank]] for i, rank in enumerate(state)))

    initial = (0,) * 14
    heap = [(-score(initial), initial)]
    seen = {initial}
    columns = []
    while heap and len(columns) < count:
        _, state = heapq.heappop(heap)
        columns.append([order[i, rank] for i, rank in enumerate(state)])
        for i, rank in enumerate(state):
            if rank >= 2:
                continue
            next_state = state[:i] + (rank + 1,) + state[i + 1:]
            if next_state not in seen:
                seen.add(next_state)
                heapq.heappush(heap, (-score(next_state), next_state))
    return np.asarray(columns, dtype=np.int8)


def score_portfolio(columns: np.ndarray, p: np.ndarray, actual: np.ndarray, prize_row) -> dict:
    hits = (columns == actual[None, :]).sum(axis=1)
    payout = sum(
        int((hits == n).sum()) * float(prize_row[f"prize{n}_eur"])
        for n in range(10, 15)
    )
    return {
        "columns": len(columns), "max_hits": int(hits.max()),
        "hit_13plus": int((hits >= 13).any()),
        "winning_columns_10_14": int((hits >= 10).sum()),
        "p_14": probability_covered(p, neighborhood(columns, 0)),
        "p_13plus": probability_covered(p, neighborhood(columns, 1)),
        "p_11plus": probability_covered(p, neighborhood(columns, 3)),
        "prize_eur": float(payout), "cost_eur": len(columns) * PRICE,
        "net_eur": float(payout - len(columns) * PRICE),
    }


def main() -> None:
    predictions = pd.read_csv(PRED)
    prizes = pd.read_csv(PRIZES, sep=";")
    prizes["card_id"] = prizes.season.astype(str) + "-J" + prizes.round_id.astype(str)
    prize_lookup = prizes.set_index("card_id")
    rows = []
    for card_id, frame in predictions.groupby("card_id", sort=True):
        frame = frame.sort_values("match_number")
        p = frame[["p_1", "p_X", "p_2"]].to_numpy(float)
        actual = frame.official_sign.map({"1": 0, "X": 1, "2": 2}).to_numpy(int)
        reduced, singles, doubles, code, conditional = make_reduced_system(p)
        top9 = top_probability_columns(p, 9)
        prize_row = prize_lookup.loc[card_id]
        reduced_score = score_portfolio(reduced, p, actual, prize_row)
        top9_score = score_portfolio(top9, p, actual, prize_row)
        p_given_fixed = p.copy()
        fixed_signs = np.argmax(p, axis=1)
        for match_idx in singles:
            p_given_fixed[match_idx] = 0.0
            p_given_fixed[match_idx, fixed_signs[match_idx]] = 1.0
        fixed_condition_score = score_portfolio(reduced, p_given_fixed, actual, prize_row)
        probability_all_doubles_contain_actual = float(np.prod(p[doubles].max(axis=1) +
                                                               np.partition(p[doubles], -2, axis=1)[:, -2]))
        rows.append({
            "card_id": card_id, "season": frame.season_card.iloc[0],
            "round_id": int(frame.round_number.iloc[0]),
            "delayed_fixture_card": bool(frame.postponed_or_rescheduled.any()),
            "single_match_numbers": ",".join(str(i + 1) for i in sorted(singles)),
            "double_match_numbers": ",".join(str(i + 1) for i in sorted(doubles)),
            **conditional,
            **{f"reduced_{k}": v for k, v in reduced_score.items()},
            "reduced_p14_given_five_fixed": fixed_condition_score["p_14"],
            "reduced_p13plus_given_five_fixed": fixed_condition_score["p_13plus"],
            "reduced_p11plus_given_five_fixed": fixed_condition_score["p_11plus"],
            "p_all_doubles_contain_actual_given_fixed": probability_all_doubles_contain_actual,
            **{f"top9_{k}": v for k, v in top9_score.items()},
            "binary_codewords": ";".join("".join(map(str, row.tolist())) for row in code),
        })
    result = pd.DataFrame(rows)
    result.to_csv(OUT, index=False)
    summary = result.groupby("delayed_fixture_card", as_index=False).agg(
        cards=("card_id", "nunique"),
        reduced_mean_max_hits=("reduced_max_hits", "mean"),
        top9_mean_max_hits=("top9_max_hits", "mean"),
        reduced_13plus_cards=("reduced_hit_13plus", "sum"),
        top9_13plus_cards=("top9_hit_13plus", "sum"),
        reduced_mean_p13=("reduced_p_13plus", "mean"),
        top9_mean_p13=("top9_p_13plus", "mean"),
        reduced_total_prize_eur=("reduced_prize_eur", "sum"),
        top9_total_prize_eur=("top9_prize_eur", "sum"),
        reduced_total_net_eur=("reduced_net_eur", "sum"),
        top9_total_net_eur=("top9_net_eur", "sum"),
        mean_conditional_14=("conditional_exact14_uniform", "mean"),
        mean_conditional_13plus=("conditional_13plus_uniform", "mean"),
        mean_conditional_11plus=("conditional_11plus_uniform", "mean"),
        mean_conditional_p14_model=("conditional_p14_model", "mean"),
        mean_conditional_p13plus_model=("conditional_p13plus_model", "mean"),
        mean_conditional_p11plus_model=("conditional_p11plus_model", "mean"),
        mean_p14_given_five_fixed=("reduced_p14_given_five_fixed", "mean"),
        mean_p13plus_given_five_fixed=("reduced_p13plus_given_five_fixed", "mean"),
        mean_p11plus_given_five_fixed=("reduced_p11plus_given_five_fixed", "mean"),
        mean_p_all_doubles_contain_actual=("p_all_doubles_contain_actual_given_fixed", "mean"),
    )
    summary.to_csv(SUMMARY, index=False)
    whole = result
    no_delayed = result[~result.delayed_fixture_card]
    lines = [
        "# Prueba del sistema de 5 fijos + 9 dobles en 9 columnas", "",
        "## Qué sistema encontramos", "",
        "La descripción coincide con un sistema reducido tipo rueda/código de cobertura. SELAE publica reducidas oficiales distintas: por ejemplo, 4 triples en 9 apuestas garantiza al menos 13 cuando los cuatro resultados caen dentro del pronóstico, con 11,11% de opciones de 14. Eso no es lo mismo que cinco fijos + nueve dobles. En fuentes de sistemas comerciales sí aparecen 9 dobles reducidos a 62 apuestas al 13, y sistemas más baratos al 11; por tanto, los porcentajes recordados de 5/20/80% no se deben atribuir automáticamente a una tabla oficial de nueve apuestas. Una referencia matemática describe justamente los diseños como cobertura de bolas en distancia de Hamming.", "",
        "## Implementación probada", "",
        "En cada tarjeta, el modelo elige como cinco fijos los partidos con mayor probabilidad para su signo modal. Los nueve restantes se juegan a sus dos signos más probables. Hay 512 patrones posibles dentro de esos dobles. Se escogen nueve columnas con una búsqueda voraz de cobertura: maximiza la masa de probabilidad de patrones binarios a distancia de Hamming 0 o 1, que equivale a cubrir 14 o 13 aciertos bajo la condición de que los cinco fijos sean correctos y que ningún partido salga en el tercer signo excluido. La puntuación usa las probabilidades condicionales del modelo en cada doble. Después el backtest calcula por separado las probabilidades incondicionales, permitiendo fallos en fijos y signos excluidos. No se usa el resultado de la jornada para construir la tabla.", "",
        "La referencia es nueve columnas de mayor probabilidad conjunta, con el mismo coste de 6,75 € por tarjeta. Se liquida contra el signo archivado de la Quiniela y premios 10–14; no se incluye Pleno al 15. Los resultados de fútbol aplazados usan el signo oficial archivado para el premio. Para la precisión deportiva, se informan también tarjetas sin aplazados.", "",
        "## Resultado histórico", "",
        "| Muestra | Tarjetas | Máx. aciertos medio sistema | Máx. aciertos medio top-9 | Tarjetas 13+ sistema | Tarjetas 13+ top-9 | P(13+) media sistema | P(13+) media top-9 | Premios sistema | Premios top-9 | Neto sistema | Neto top-9 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, frame in (("Todas", whole), ("Sin tarjetas con aplazados", no_delayed)):
        lines.append(
            f"| {label} | {len(frame)} | {frame.reduced_max_hits.mean():.2f} | {frame.top9_max_hits.mean():.2f} | "
            f"{int(frame.reduced_hit_13plus.sum())} | {int(frame.top9_hit_13plus.sum())} | "
            f"{frame.reduced_p_13plus.mean():.2%} | {frame.top9_p_13plus.mean():.2%} | "
            f"{frame.reduced_prize_eur.sum():.2f} € | {frame.top9_prize_eur.sum():.2f} € | "
            f"{frame.reduced_net_eur.sum():.2f} € | {frame.top9_net_eur.sum():.2f} € |"
        )
    no_exception = whole[whole.card_id.ne("2024-2025-J7")]
    lines += [
        "", "## Sensibilidad a una sola jornada", "",
        f"El balance positivo del sistema reducido está concentrado en una única tarjeta: 2024/25 J7, donde obtuvo 14 aciertos y cobró {float(whole.loc[whole.card_id.eq('2024-2025-J7'), 'reduced_prize_eur'].iloc[0]):.2f} €. Al excluir solo esa jornada, el neto acumulado del sistema pasa a {no_exception.reduced_net_eur.sum():.2f} € en {len(no_exception)} tarjetas; el top-9 pasa a {no_exception.top9_net_eur.sum():.2f} €. Sin ese premio, ninguna estrategia logró 13+ en estas tarjetas. Por tanto, el ROI positivo de la reducida es un único resultado excepcional y no evidencia de ventaja repetible.", "",
    ]
    conditional = whole[["conditional_exact14_uniform", "conditional_13plus_uniform", "conditional_11plus_uniform",
                          "conditional_p14_model", "conditional_p13plus_model", "conditional_p11plus_model"]].mean()
    given_fixed = whole[["reduced_p14_given_five_fixed", "reduced_p13plus_given_five_fixed",
                         "reduced_p11plus_given_five_fixed", "p_all_doubles_contain_actual_given_fixed"]].mean()
    lines += [
        "", "## La tabla y sus garantías condicionales", "",
        f"Si suponemos que los cinco fijos salen bien, pero dejamos que los otros nueve partidos puedan terminar en cualquiera de los tres signos, el modelo estima {given_fixed.reduced_p14_given_five_fixed:.2%} para 14 exactos, {given_fixed.reduced_p13plus_given_five_fixed:.2%} para 13 o más y {given_fixed.reduced_p11plus_given_five_fixed:.2%} para 11 o más. Incluso con esos cinco fijos correctos, la probabilidad media de que los nueve resultados queden dentro de los dobles elegidos es solo {given_fixed.p_all_doubles_contain_actual_given_fixed:.1%}. Si además condicionamos a que todos estén dentro de los dobles y suponemos equiprobables los 512 patrones, las coberturas combinatorias son {conditional.conditional_exact14_uniform:.1%}, {conditional.conditional_13plus_uniform:.1%} y {conditional.conditional_11plus_uniform:.1%}. Ponderadas por el propio modelo dentro de esos dobles suben a {conditional.conditional_p14_model:.1%}, {conditional.conditional_p13plus_model:.1%} y {conditional.conditional_p11plus_model:.1%}. La gran diferencia entre ambas cifras muestra por qué hay que expresar con mucho cuidado las garantías condicionales.", "",
        "El diseño no crea probabilidades: concentra nueve columnas en patrones cercanos. El método voraz no demuestra encontrar la tabla óptima global; es una heurística reproducible. La muestra sigue siendo de 62 tarjetas y los premios son del archivo de terceros. Se necesita backtest prospectivo congelado antes de considerar cualquier uso con dinero.", "",
        f"Detalle reproducible: `{OUT.relative_to(ROOT)}`; resumen por presencia de aplazados: `{SUMMARY.relative_to(ROOT)}`.",
    ]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(summary.to_string(index=False))
    print("ALL cards:")
    print(f" reduced hits mean {whole.reduced_max_hits.mean():.3f}; top9 {whole.top9_max_hits.mean():.3f}")
    print(f" reduced 13+ {whole.reduced_hit_13plus.sum()}; top9 {whole.top9_hit_13plus.sum()}")
    print(f" reduced prize/net {whole.reduced_prize_eur.sum():.2f}/{whole.reduced_net_eur.sum():.2f}; top9 {whole.top9_prize_eur.sum():.2f}/{whole.top9_net_eur.sum():.2f}")
    print(REPORT)


if __name__ == "__main__":
    import sys
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    main()
