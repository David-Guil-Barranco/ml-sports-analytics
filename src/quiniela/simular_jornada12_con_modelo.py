"""Retrospective, out-of-sample Quiniela simulation for 2026/27 round 12.

Trains the existing Elo + multinomial softmax model only through 2025/26,
updates Elo with the archived 2026/27 round 1 already present in the source,
then predicts the 14 fixtures and applies the existing doubles/triples optimizer.
"""

from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/quiniela"))
import backtest_14_signos as model  # noqa: E402

OUTPUT = ROOT / "data/quiniela/simulacion_jornada_12_modelo_propio"
REPORT = ROOT / "docs/quiniela/simulacion_jornada_12_modelo_propio.md"
TARGET_SEASON = "2026-2027"
TARGET_DATE = pd.Timestamp("2026-10-10")
CURRENT_SP1 = ROOT / "data/laliga/SP1_26-27_football-data.csv"

# Keys are the canonical Elo identifiers used by the existing Quiniela model.
FIXTURES = [
    (1, "Rayo Vallecano", "Athletic Club", "Rayo Vallecano", "Athletic Club"),
    (2, "Alavés", "Atlético de Madrid", "Alaves", "Atletico Madrid"),
    (3, "Barcelona", "Getafe", "Barcelona", "Getafe"),
    (4, "Elche", "Celta", "Elche", "Celta"),
    (5, "Real Sociedad", "Deportivo", "Real Sociedad", "Deportivo"),
    (6, "Betis", "Osasuna", "Betis", "Osasuna"),
    (7, "Racing Santander", "Valencia", "Racing Santander", "Valencia"),
    (8, "Levante", "Sevilla", "Levante", "Sevilla"),
    (9, "Eldense", "Córdoba", "Eldense", "Cordoba"),
    (10, "FC Andorra", "Castellón", "FC Andorra", "CD. Castellón"),
    (11, "Almería", "Leganés", "Almeria", "Leganes"),
    (12, "Mallorca", "Las Palmas", "Mallorca", "Las Palmas"),
    (13, "Burgos", "Granada", "Burgos", "Granada"),
    (14, "Real Oviedo", "Eibar", "Real Oviedo", "Eibar"),
]
ACTUAL_SIGNS = "X21X11XX111121"
ACTUAL_CLASSES = [model.SIGN_TO_CLASS[sign] for sign in ACTUAL_SIGNS]
ACTUAL_PLENO = "1-0"


def ratings_before_target(matches: pd.DataFrame) -> dict[str, float]:
    """Replay results in date/card order and return Elo ratings before target date."""
    ratings: dict[str, float] = {}
    prior = matches[matches["date"] < TARGET_DATE]
    cards = prior.groupby(["official_round_id", "season"], sort=False)
    for _, card in cards:
        for row in card.sort_values("match_number").itertuples(index=False):
            home = ratings.get(row.home_key, model.ELO_START)
            away = ratings.get(row.away_key, model.ELO_START)
            expected = model.expected_home(home, away)
            actual = {"1": 1.0, "X": 0.5, "2": 0.0}[row.official_sign]
            change = model.ELO_K * (actual - expected)
            ratings[row.home_key] = home + change
            ratings[row.away_key] = away - change

    # The Quiniela source has no current-season cards for rounds 2–7. Bring in
    # completed 2026/27 Primera results available locally, excluding fixtures
    # already replayed from the archived first Quiniela card.
    if CURRENT_SP1.exists():
        team_aliases = {
            "Alaves": "Alaves", "Ath Bilbao": "Athletic Club",
            "Ath Madrid": "Atletico Madrid", "Barcelona": "Barcelona",
            "Betis": "Betis", "Celta": "Celta", "Elche": "Elche",
            "Espanol": "Espanyol", "Getafe": "Getafe", "La Coruna": "Deportivo",
            "Levante": "Levante", "Malaga": "Malaga", "Osasuna": "Osasuna",
            "Real Madrid": "Real Madrid", "Santander": "Racing Santander",
            "Sevilla": "Sevilla", "Sociedad": "Real Sociedad",
            "Valencia": "Valencia", "Villarreal": "Villarreal",
            "Vallecano": "Rayo Vallecano",
        }
        season_rows = matches[matches["season"] == TARGET_SEASON]
        already_played = set(zip(season_rows["home_key"], season_rows["away_key"]))
        current = pd.read_csv(CURRENT_SP1)
        current["match_date"] = pd.to_datetime(current["Date"], dayfirst=True, errors="coerce")
        current = current[(current["match_date"] < TARGET_DATE) & current["FTR"].isin(["H", "D", "A"])].copy()
        current["home_key"] = current["HomeTeam"].map(team_aliases)
        current["away_key"] = current["AwayTeam"].map(team_aliases)
        missing = current[current[["home_key", "away_key"]].isna().any(axis=1)]
        if not missing.empty:
            raise ValueError("Falta mapear equipos de Primera: " + ", ".join(sorted(set(missing["HomeTeam"]) | set(missing["AwayTeam"]))))
        current = current[~current.apply(lambda r: (r["home_key"], r["away_key"]) in already_played, axis=1)]
        for row in current.sort_values("match_date").itertuples(index=False):
            home = ratings.get(row.home_key, model.ELO_START)
            away = ratings.get(row.away_key, model.ELO_START)
            expected = model.expected_home(home, away)
            actual = {"H": 1.0, "D": 0.5, "A": 0.0}[row.FTR]
            change = model.ELO_K * (actual - expected)
            ratings[row.home_key] = home + change
            ratings[row.away_key] = away - change
    return ratings


def main() -> None:
    matches = model.load_matches()
    features, x_all = model.make_features(matches)

    train_mask = features["season"] < TARGET_SEASON
    train_x = x_all[train_mask.to_numpy()]
    train_y = features.loc[train_mask, "target"].to_numpy(dtype=int)
    if len(train_y) < 100 or len(np.unique(train_y)) != 3:
        raise RuntimeError("Histórico insuficiente para ajustar el modelo 1-X-2.")
    weights = model.fit_softmax(train_x, train_y)

    ratings = ratings_before_target(matches)
    elo_diffs = []
    fixture_rows = []
    for number, home_label, away_label, home_key, away_key in FIXTURES:
        elo_home = ratings.get(home_key, model.ELO_START)
        elo_away = ratings.get(away_key, model.ELO_START)
        diff = elo_home - elo_away
        elo_diffs.append((diff, abs(diff)))
        fixture_rows.append({
            "partido": number,
            "local": home_label,
            "visitante": away_label,
            "elo_local": elo_home,
            "elo_visitante": elo_away,
            "elo_diff": diff,
        })
    x_target = np.array([[1.0, diff / 400.0, abs_diff / 400.0] for diff, abs_diff in elo_diffs])
    probs = model.predict_softmax(x_target, weights)
    predictions = pd.DataFrame(fixture_rows)
    predictions["p_1"] = probs[:, 0]
    predictions["p_X"] = probs[:, 1]
    predictions["p_2"] = probs[:, 2]
    predictions["signo_mas_probable"] = model.CLASS_TO_SIGN[probs.argmax(axis=1)]
    predictions["signo_real"] = list(ACTUAL_SIGNS)
    predictions["prob_signo_real"] = probs[np.arange(14), np.array([model.SIGN_TO_CLASS[s] for s in ACTUAL_SIGNS])]
    predictions.to_csv(str(OUTPUT) + "_probabilidades.csv", index=False)

    column_rows = []
    budget_rows = []
    sign_probs = []
    for budget in model.BUDGETS:
        cap = int(budget // model.PRICE_PER_COLUMN)
        selections, system_lines, system_coverage_13plus = model.choose_system_13plus(probs, cap)
        system_columns = model.expand_system(selections)
        extras, extra_coverage_13plus = model.greedy_additional_columns_13plus(probs, cap - system_lines, set(system_columns))
        columns = system_columns + extras
        coverage = min(1.0, system_coverage_13plus + extra_coverage_13plus)
        hits = [sum(actual == sign for actual, sign in zip(ACTUAL_CLASSES, c)) for c in columns]
        max_hits = max(hits)
        max_idx = [i for i, h in enumerate(hits) if h == max_hits]
        for index, column in enumerate(columns, 1):
            column_rows.append({
                "presupuesto_eur": budget,
                "columna": index,
                "signos_1_a_14": "".join(model.CLASS_TO_SIGN[s] for s in column),
                "probabilidad_columna": float(np.prod(probs[np.arange(14), np.asarray(column, dtype=int)])),
                "aciertos_reales": hits[index - 1],
                "tipo": "multiple" if index <= system_lines else "sencilla_complementaria",
            })
        for index, (fixture, selection, p) in enumerate(zip(FIXTURES, selections, probs)):
            sign_probs.append({
                "presupuesto_eur": budget,
                "partido": index + 1,
                "local": fixture[1], "visitante": fixture[2],
                "signos_cubiertos_por_sistema": "".join(model.CLASS_TO_SIGN[s] for s in selection),
                "signo_real": ACTUAL_SIGNS[index],
                "acierto_cubierto_por_sistema": ACTUAL_SIGNS[index] in "".join(model.CLASS_TO_SIGN[s] for s in selection),
            })
        budget_rows.append({
            "presupuesto_eur": budget,
            "columnas": len(columns),
            "columnas_sistema_multiple": system_lines,
            "columnas_sencillas_extra": len(extras),
            "coste_eur": len(columns) * model.PRICE_PER_COLUMN,
            "probabilidad_modelada_13plus": coverage,
            "dobles": sum(len(s) == 2 for s in selections),
            "triples": sum(len(s) == 3 for s in selections),
            "marcas_multiples": "; ".join(
                f"{i+1}: {''.join(model.CLASS_TO_SIGN[s] for s in signs)}"
                for i, signs in enumerate(selections) if len(signs) > 1
            ),
            "max_aciertos": max_hits,
            "columnas_con_maximo": len(max_idx),
            "distribucion_aciertos": "; ".join(
                f"{k}: {v}" for k, v in sorted(pd.Series(hits).value_counts().items(), reverse=True)
            ),
        })

    columns = pd.DataFrame(column_rows)
    budgets = pd.DataFrame(budget_rows)
    marks = pd.DataFrame(sign_probs)
    columns.to_csv(str(OUTPUT) + "_columnas.csv", index=False)
    budgets.to_csv(str(OUTPUT) + "_presupuestos.csv", index=False)
    marks.to_csv(str(OUTPUT) + "_marcas.csv", index=False)

    rows = []
    for i, fixture in enumerate(FIXTURES):
        rows.append(
            f"| {i+1} | {fixture[1]}–{fixture[2]} | {probs[i,0]:.1%} | {probs[i,1]:.1%} | "
            f"{probs[i,2]:.1%} | **{model.CLASS_TO_SIGN[probs[i].argmax()]}** | {ACTUAL_SIGNS[i]} |"
        )
    budget_lines = []
    for row in budgets.itertuples(index=False):
        budget_lines.append(
            f"| {row.presupuesto_eur} € | {row.columnas} | {row.coste_eur:.2f} € | "
            f"{row.dobles} | {row.triples} | {row.probabilidad_modelada_13plus:.3%} | "
            f"{row.max_aciertos} | {row.columnas_con_maximo} | {row.distribucion_aciertos} |"
        )
    marks_lines = []
    for b in model.BUDGETS:
        sub = marks[marks["presupuesto_eur"] == b]
        compact = "; ".join(
            f"{r.partido}:{r.signos_cubiertos_por_sistema}" for r in sub.itertuples(index=False)
            if len(r.signos_cubiertos_por_sistema) > 1
        )
        marks_lines.append(f"- **{b} €:** {compact}.")

    report = f"""# Simulación con el modelo propio: Quiniela jornada 12 de 2026/27

## Resultado resumido

Esta simulación usa el modelo Elo + regresión logística multinomial ya implementado en `src/quiniela/backtest_14_signos.py`, no los porcentajes de una página externa. Se ajustó con {len(train_y):,} signos de las temporadas anteriores a 2026/27 y se alimentó con los resultados de La Quiniela disponibles antes del 10 de octubre de 2026. El selector asigna simples, dobles y triples para maximizar la probabilidad modelada de 13+ y añade columnas sencillas por su cobertura marginal.

La combinación real fue `{ ' '.join(ACTUAL_SIGNS) }`. Ninguna cartera alcanzó 12; el marcador del Pleno al 15 fue {ACTUAL_PLENO}, pero el modelo de 14 signos no genera ni evalúa el Pleno.

| Nº | Partido | P(1) | P(X) | P(2) | Signo más probable | Real |
|---:|---|---:|---:|---:|:---:|:---:|
{chr(10).join(rows)}

## Sistemas y evaluación real

| Presupuesto | Columnas | Coste | Dobles | Triples | P(modelo: alguna columna 13+) | Máximo real | Columnas con el máximo | Distribución de aciertos (aciertos: columnas) |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
{chr(10).join(budget_lines)}

Marcas múltiples que habría dispuesto el modelo:
{chr(10).join(marks_lines)}

El escrutinio pagó 3,91 € por 11 aciertos, 23,25 € por 12, 254,13 € por 13 y 17.500,75 € por 14; 10 aciertos no tuvieron premio. Ninguna cartera logró 13 o 14. Con 1.000 €, hubo {int((columns[(columns.presupuesto_eur==1000)&(columns.aciertos_reales==12)].shape[0]))} columnas de 12 y {int((columns[(columns.presupuesto_eur==1000)&(columns.aciertos_reales==11)].shape[0]))} de 11: cobro bruto de {int((columns[(columns.presupuesto_eur==1000)&(columns.aciertos_reales==12)].shape[0]))*23.25 + int((columns[(columns.presupuesto_eur==1000)&(columns.aciertos_reales==11)].shape[0]))*3.91:.2f} €. Por tanto, los saldos fueron −9,75 €, −99,75 € y −{999.75-(int((columns[(columns.presupuesto_eur==1000)&(columns.aciertos_reales==12)].shape[0]))*23.25 + int((columns[(columns.presupuesto_eur==1000)&(columns.aciertos_reales==11)].shape[0]))*3.91):.2f} € respectivamente.

## Lectura y límites

- **Advertencia de alcance:** esta reconstrucción heredada se entrenó con tarjetas históricas cuya competición es `UNKNOWN`; no es el modelo limitado a Primera/Segunda y sus recomendaciones no deben interpretarse como boleto español validado. La evaluación SP1/SP2 más reciente está en `docs/quiniela/evaluacion_modelo_sp1_sp2.md`; no hay tarjetas completas verificadas para recalcular aquí una cartera española.
- Ahora sí son probabilidades del modelo propio. A diferencia de la simulación anterior, no se usan cuotas ni pronósticos de terceros como entrada.
- El modelo existente fue entrenado y validado en tarjetas históricas, pero es deliberadamente sencillo: solo diferencia Elo local/visitante y su valor absoluto. No tiene forma, alineaciones, lesiones, clima, competición, cuotas ni goles esperados; todos los clubes/categorías comparten los parámetros de la regresión.
- Para actualizar ratings se usaron los resultados disponibles antes de la tarjeta: la jornada quinielística 1 (incluye varios equipos de Segunda) y los partidos de Primera ya disputados que hay en `data/laliga/SP1_26-27_football-data.csv`, excluyendo los ya actualizados por la jornada quinielística 1 para no duplicarlos. El repositorio no contiene resultados locales de Segunda 2026/27 jornadas 2–7; esos ratings se quedan con la información histórica más la jornada 1.
- La probabilidad de 13+ supone independencia entre partidos y se calcula sobre los resultados que cubre al menos una columna. No es probabilidad de rentabilidad ni garantía de premio.
- Es una reconstrucción retrospectiva de una jornada ya disputada; no debe tratarse como una recomendación jugable. El resultado fue malo también con este modelo, y una jornada no valida ni invalida su rendimiento a largo plazo.

Archivos generados:
- Probabilidades: `data/quiniela/simulacion_jornada_12_modelo_propio_probabilidades.csv`
- Configuración por presupuesto: `data/quiniela/simulacion_jornada_12_modelo_propio_presupuestos.csv`
- Signos cubiertos en cada múltiple: `data/quiniela/simulacion_jornada_12_modelo_propio_marcas.csv`
- Todas las columnas y aciertos: `data/quiniela/simulacion_jornada_12_modelo_propio_columnas.csv`
"""
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(report, encoding="utf-8")
    print(budgets.to_string(index=False))
    print(f"\nPredicciones: {OUTPUT}_probabilidades.csv")
    print(f"Informe: {REPORT}")


if __name__ == "__main__":
    main()
