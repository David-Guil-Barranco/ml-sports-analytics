"""Card-time backtest of model portfolios against archived Quiniela payouts.

Uses only SP1/SP2 match history available before each official card's
Friday-week cutoff. The official card signs (including any official draws for
postponed fixtures) are used to settle historical columns and prizes.
"""
from __future__ import annotations

from itertools import product
from pathlib import Path
import sys
import unicodedata

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA_Q = ROOT / "data/quiniela"
DATA_L = ROOT / "data/laliga"
PRIZES = DATA_Q / "premios_apuestaquiniela_2024_2026.csv"
OFFICIAL = DATA_Q / "historical_quiniela_sp1_sp2_enriched.csv"
OUT_MATCH = DATA_Q / "predicciones_tarjetas_oficiales_walk_forward.csv"
OUT_CARD = DATA_Q / "backtest_premios_modelo_por_tarjeta.csv"
OUT_SUMMARY = DATA_Q / "backtest_premios_modelo_resumen.csv"
REPORT = ROOT / "docs/quiniela/backtest_premios_modelo_2024_2026.md"
PRICE = 0.75
BUDGETS = (10, 100, 1000)
SIGNS = ("1", "X", "2")
SIGN_CLASS = {"1": 0, "X": 1, "2": 2}
BASE_FEATURES = [
    "elo_signed", "elo_abs", "goal_edge", "form_edge", "home_attack",
    "away_attack", "home_defence", "away_defence", "experience",
]
CARD_ALIASES = {
    "celta": "celta vigo",
    "betis": "real betis",
    "valladolid": "real valladolid",
    "huesca": "sd huesca",
    "real sociedad": "real sociedad",
    "racing ferrol": "ferrol",
    "cd castellon": "castellon",
    "deportivo": "deportivo la coruna",
    "racing santander": "santander",
    "sporting": "sporting gijon",
    "fc andorra": "andorra",
}

sys.path.insert(0, str(ROOT / "src/laliga"))
sys.path.insert(0, str(ROOT / "src/quiniela"))
import evaluar_historico_sp1_sp2 as base  # noqa: E402
import cartera as quiniela  # noqa: E402


def card_team_key(value: object) -> str:
    normalized = base.common.team_key(value)
    return CARD_ALIASES.get(normalized, normalized)


def feature_matrix(frame: pd.DataFrame, elo_only: bool = False) -> np.ndarray:
    divisions = ("SP1", "SP2")
    division_columns = np.column_stack(
        [(frame.division == division).to_numpy(float) for division in divisions]
    )
    columns = ["elo_signed", "elo_abs"] if elo_only else BASE_FEATURES
    return np.column_stack([np.ones(len(frame)), frame[columns].to_numpy(float), division_columns])


def load_official_cards(matches: pd.DataFrame, week_matches: pd.DataFrame) -> pd.DataFrame:
    prizes = pd.read_csv(PRIZES, sep=";")
    official = pd.read_csv(OFFICIAL, low_memory=False)
    official = official[
        official.season.isin(prizes.season.unique())
        & official.match_number.between(1, 14)
    ].copy()
    official["season_code"] = official.season.map({"2024-2025": "24-25", "2025-2026": "25-26"})
    official["round_number"] = pd.to_numeric(official.round_number, errors="raise").astype(int)
    official["match_number"] = pd.to_numeric(official.match_number, errors="raise").astype(int)
    official["home_join"] = official.home_team_canonical.map(card_team_key)
    official["away_join"] = official.away_team_canonical.map(card_team_key)
    official = official.merge(
        prizes, left_on=["season", "round_number"], right_on=["season", "round_id"],
        how="inner", validate="many_to_one",
    )
    match_index = matches.copy()
    match_index["home_join"] = match_index.home_name_key.map(card_team_key)
    match_index["away_join"] = match_index.away_name_key.map(card_team_key)
    match_cols = [
        "season", "division", "home_join", "away_join", "HomeTeam", "AwayTeam",
        "home_key", "away_key", "home_name_key", "away_name_key", "target",
        "home_goals", "away_goals", "kickoff",
    ]
    match_index = match_index[match_cols]
    official = official.merge(
        match_index,
        left_on=["season_code", "home_join", "away_join"],
        right_on=["season", "home_join", "away_join"],
        how="left", suffixes=("_card", "_fixture"), validate="one_to_one",
    )
    if official["kickoff_fixture"].isna().any():
        missing = official[official.kickoff_fixture.isna()][
            ["season_card", "round_number", "match_number", "home_team_canonical", "away_team_canonical"]
        ]
        raise ValueError(f"No se pudieron enlazar {len(missing)} fixtures:\n{missing.to_string(index=False)}")

    official["card_id"] = official.season_card.astype(str) + "-J" + official.round_number.astype(str)
    schedule = week_matches[
        ["season", "division", "home_key", "away_key", "kickoff"]
    ].rename(columns={"kickoff": "fixture_week"})
    official = official.merge(
        schedule, left_on=["season_code", "division", "home_key", "away_key"],
        right_on=["season", "division", "home_key", "away_key"],
        how="left", suffixes=("", "_week"), validate="many_to_one",
    )
    if official.fixture_week.isna().any():
        raise ValueError("Faltan semanas de corte para algunos partidos enlazados.")

    # The modal Friday-week is the card cutoff. Outlier fixture weeks are
    # postponed matches; their queries are moved back to this cutoff below.
    cutoffs = official.groupby("card_id").fixture_week.agg(lambda s: s.mode().iloc[0])
    official["card_week"] = official.card_id.map(cutoffs)
    official["postponed_or_rescheduled"] = official["fixture_week"].ne(official.card_week)
    if official.groupby("card_id").size().ne(14).any():
        raise ValueError("Hay tarjetas con un número distinto de 14 partidos.")
    return official


def make_card_queries(
    cards: pd.DataFrame, week_matches: pd.DataFrame, features: pd.DataFrame
) -> pd.DataFrame:
    # The weekly feature pass predicts every game on a Friday before updating
    # any result from that same Friday, so ordinary card fixtures already have
    # a valid card-time snapshot. Only postponed games need a second query at
    # the original card cutoff (their later played-match snapshot would leak).
    keys = ["season", "division", "home_key", "away_key"]
    regular = cards[~cards.postponed_or_rescheduled].copy()
    regular = regular.merge(
        features, left_on=["season_code", "division", "home_key", "away_key"],
        right_on=keys, how="left", suffixes=("", "_feature"), validate="many_to_one",
    )
    regular = regular[regular.kickoff.eq(regular.card_week)]
    outputs = [regular]

    postponed = cards[cards.postponed_or_rescheduled]
    if not postponed.empty:
        query_rows = []
        for row in postponed.itertuples(index=False):
            query_rows.append({
                "season": row.season_code, "division": row.division,
                "kickoff": row.card_week, "HomeTeam": row.HomeTeam,
                "AwayTeam": row.AwayTeam, "home_key": row.home_key,
                "away_key": row.away_key, "home_name_key": row.home_name_key,
                "away_name_key": row.away_name_key, "target": 0,
                "home_goals": 0.0, "away_goals": 0.0,
                "home_xg": np.nan, "away_xg": np.nan,
            })
        query_frame = pd.DataFrame(query_rows).drop_duplicates(keys + ["kickoff"])
        special = []
        for cutoff, cutoff_queries in query_frame.groupby("kickoff", sort=True):
            history = week_matches[week_matches.kickoff.lt(cutoff)]
            combined = pd.concat([history, cutoff_queries], ignore_index=True, sort=False)
            built = base.common.build_features(combined)
            built = built[built.kickoff.eq(cutoff)].merge(
                cutoff_queries[keys], on=keys, how="inner", validate="one_to_one"
            )
            special.append(built)
        special = pd.concat(special, ignore_index=True)
        postponed = postponed.merge(
            special, left_on=["season_code", "division", "home_key", "away_key"],
            right_on=keys, how="left", suffixes=("", "_feature"), validate="many_to_one",
        )
        outputs.append(postponed)
    return pd.concat(outputs, ignore_index=True, sort=False)


def build_probability_snapshots(
    features: pd.DataFrame, snapshots: pd.DataFrame
) -> pd.DataFrame:
    season_index = {season: i for i, season in enumerate(base.SEASONS)}
    features = features.copy()
    snapshots = snapshots.copy()
    features["season_index"] = features.season.map(season_index).astype(int)
    snapshots["season_index"] = snapshots.season.map(season_index).astype(int)
    snapshots[["p_1", "p_X", "p_2", "p_1_elo", "p_X_elo", "p_2_elo"]] = np.nan

    for season in sorted(snapshots.season.unique()):
        idx = season_index[season]
        train = features.season_index.lt(idx).to_numpy()
        if train.sum() < 300:
            raise ValueError(f"Datos previos insuficientes para {season}.")
        train_frame = features.loc[train]
        train_y = train_frame.target.to_numpy(int)
        full_fit = base.common.fit_softmax(feature_matrix(train_frame), train_y)
        elo_fit = base.common.fit_softmax(feature_matrix(train_frame, elo_only=True), train_y)
        mask = snapshots.season.eq(season)
        test_frame = snapshots.loc[mask]
        full_p = base.common.predict(feature_matrix(test_frame), full_fit)
        elo_p = base.common.predict(feature_matrix(test_frame, elo_only=True), elo_fit)
        snapshots.loc[mask, ["p_1", "p_X", "p_2"]] = full_p
        snapshots.loc[mask, ["p_1_elo", "p_X_elo", "p_2_elo"]] = elo_p
        print(f"{season}: probabilidades de corte para {int(mask.sum())} partidos de tarjeta")
    return snapshots


def settle_portfolio(
    probs: np.ndarray, actual: np.ndarray, card: pd.Series, budget: int,
    strategy: str,
) -> dict:
    max_columns = int(budget // PRICE)
    if strategy == "Máxima probabilidad conjunta":
        columns = quiniela.best_additional_columns(probs, max_columns, set())
    elif strategy == "Sistema optimizado para 13+":
        marks, _, _ = quiniela.choose_system_13plus(probs, max_columns)
        columns = quiniela.expand_system(marks)
        extras = quiniela.best_additional_columns(probs, max_columns - len(columns), set(columns))
        columns.extend(extras)
    else:
        raise ValueError(strategy)

    matrix = np.asarray(columns, dtype=np.int8)
    hits = (matrix == actual[None, :]).sum(axis=1)
    payout = sum(
        int((hits == n).sum()) * float(card[f"prize{n}_eur"])
        for n in range(10, 15)
    )
    cost = len(columns) * PRICE
    return {
        "budget_eur": budget,
        "strategy": strategy,
        "columns": len(columns),
        "cost_eur": cost,
        "actual_max_hits": int(hits.max()),
        "actual_13plus": int((hits >= 13).any()),
        "winning_columns_10_14": int((hits >= 10).sum()),
        "predicted_probability_13plus": quiniela.probability_13plus(probs, columns),
        "prize_eur": payout,
        "net_eur": payout - cost,
        "roi": (payout - cost) / cost if cost else np.nan,
    }


def main() -> None:
    matches = base.load_spain()
    week_matches = base.common.add_week_card_dates(matches)
    features = base.common.build_features(week_matches)
    cards = load_official_cards(matches, week_matches)
    snapshots = make_card_queries(cards, week_matches, features)
    probabilities = build_probability_snapshots(features, snapshots)

    keys = ["season", "division", "home_key", "away_key"]
    cards = cards.merge(
        probabilities[keys + ["p_1", "p_X", "p_2", "p_1_elo", "p_X_elo", "p_2_elo"]],
        left_on=["season_code", "division", "home_key", "away_key"],
        right_on=keys, how="left", suffixes=("", "_forecast"), validate="many_to_one",
    )
    if cards.p_1.isna().any():
        raise ValueError("Hay probabilidades ausentes en la tarjeta.")

    cards["model_sign"] = np.array(SIGNS)[cards[["p_1", "p_X", "p_2"]].to_numpy().argmax(axis=1)]
    cards["model_sign_elo"] = np.array(SIGNS)[cards[["p_1_elo", "p_X_elo", "p_2_elo"]].to_numpy().argmax(axis=1)]
    cards["target_sign"] = cards.target.map({0: "1", 1: "X", 2: "2"})
    cards["official_sign"] = cards.official_sign.astype(str).str.strip()
    cards["official_differs_from_played_fixture"] = cards.target_sign.ne(cards.official_sign)
    cards["model_hit_official"] = cards.model_sign.eq(cards.official_sign)
    cards["model_hit_football"] = cards.model_sign.eq(cards.target_sign)

    match_cols = [
        "season_card", "round_number", "card_id", "match_number", "card_week",
        "division", "home_team_canonical", "away_team_canonical", "home_goals_fixture",
        "away_goals_fixture", "official_sign", "target_sign", "model_sign", "model_sign_elo",
        "p_1", "p_X", "p_2", "p_1_elo", "p_X_elo", "p_2_elo",
        "postponed_or_rescheduled", "official_differs_from_played_fixture",
    ]
    match_export = cards[match_cols].rename(columns={"home_goals_fixture": "played_home_goals", "away_goals_fixture": "played_away_goals"})
    OUT_MATCH.parent.mkdir(parents=True, exist_ok=True)
    match_export.to_csv(OUT_MATCH, index=False, encoding="utf-8")

    result_rows = []
    for card_id, card in cards.groupby("card_id", sort=True):
        card = card.sort_values("match_number").reset_index(drop=True)
        actual_official = card.official_sign.map(SIGN_CLASS).to_numpy(int)
        actual_football = card.target_sign.map(SIGN_CLASS).to_numpy(int)
        for model, pcols, actual in (
            ("Elo + forma/goles", ["p_1", "p_X", "p_2"], actual_official),
            ("Elo", ["p_1_elo", "p_X_elo", "p_2_elo"], actual_official),
        ):
            probs = card[pcols].to_numpy(float)
            for budget in BUDGETS:
                for strategy in ("Máxima probabilidad conjunta", "Sistema optimizado para 13+"):
                    settled = settle_portfolio(probs, actual, card.iloc[0], budget, strategy)
                    result_rows.append({
                        "card_id": card_id,
                        "season": card.season_card.iloc[0],
                        "round_id": int(card.round_number.iloc[0]),
                        "cutoff_week": pd.Timestamp(card.card_week.iloc[0]).date().isoformat(),
                        "model": model,
                        "postponed_or_draw_substitutions": int(card.official_differs_from_played_fixture.sum()),
                        **settled,
                    })
            # Keep unoptimized football-result accuracy separate from the
            # official draw signs used to settle prizes.
            if model == "Elo + forma/goles":
                result_rows.append({
                    "card_id": card_id, "season": card.season_card.iloc[0],
                    "round_id": int(card.round_number.iloc[0]),
                    "cutoff_week": pd.Timestamp(card.card_week.iloc[0]).date().isoformat(),
                    "model": model, "postponed_or_draw_substitutions": int(card.official_differs_from_played_fixture.sum()),
                    "budget_eur": 0, "strategy": "Una selección modal (precisión deportiva)",
                    "columns": 1, "cost_eur": np.nan,
                    "actual_max_hits": int((card.model_sign.eq(card.target_sign)).sum()),
                    "actual_13plus": int((card.model_sign.eq(card.target_sign)).sum() >= 13),
                    "winning_columns_10_14": np.nan, "predicted_probability_13plus": np.nan,
                    "prize_eur": np.nan, "net_eur": np.nan, "roi": np.nan,
                })

    results = pd.DataFrame(result_rows)
    results.to_csv(OUT_CARD, index=False, encoding="utf-8")
    financial = results[results.budget_eur.gt(0)].copy()
    summary = financial.groupby(["model", "strategy", "budget_eur"], as_index=False).agg(
        cards=("card_id", "nunique"),
        mean_actual_max_hits=("actual_max_hits", "mean"),
        cards_13plus=("actual_13plus", "sum"),
        rate_13plus=("actual_13plus", "mean"),
        mean_estimated_p13=("predicted_probability_13plus", "mean"),
        total_columns=("columns", "sum"),
        total_cost_eur=("cost_eur", "sum"),
        total_prize_eur=("prize_eur", "sum"),
        total_net_eur=("net_eur", "sum"),
        profitable_cards=("net_eur", lambda values: int((values > 0).sum())),
        mean_postponed_substitutions=("postponed_or_draw_substitutions", "mean"),
    )
    summary["roi"] = summary.total_net_eur / summary.total_cost_eur
    summary.to_csv(OUT_SUMMARY, index=False, encoding="utf-8")

    modal = results[results.strategy.eq("Una selección modal (precisión deportiva)")]
    official_accuracy = cards.model_hit_official.mean()
    played_accuracy = cards.model_hit_football.mean()
    lines = [
        "# Backtest de carteras en tarjetas oficiales con premios (2024–2026)", "",
        f"Se reconstruyeron {cards.card_id.nunique()} tarjetas completas (14 partidos) de 2024/25 y 2025/26. Para cada tarjeta, las probabilidades se congelan al inicio de la semana futbolística (viernes 00:00): el modelo Elo+forma/goles se reentrena solo con temporadas anteriores y las variables de estado se actualizan solo con partidos de semanas previas. Por tanto, ningún resultado de esa misma tarjeta entra en las predicciones.", "",
        f"El cruce enlazó las {len(cards)} posiciones con Primera o Segunda españolas. En {int(cards.official_differs_from_played_fixture.sum())} posiciones, el signo oficial archivado difiere del resultado del partido jugado; se conservan para liquidar los premios tal como se publicaron, pero se excluyen al medir precisión futbolística. La tasa deportiva de la selección modal fue {played_accuracy:.2%}; si se puntúa contra el signo oficial de tarjeta, fue {official_accuracy:.2%}. Los signos sustituidos pueden proceder de partidos aplazados y no son resultados de fútbol predecibles.", "",
        "Se comparan dos formas de construir columnas con dos variantes probabilísticas: (1) las N columnas sencillas de mayor probabilidad conjunta y (2) un sistema compacto asignado para maximizar P(13+) bajo independencia entre partidos, completado con columnas de mayor probabilidad conjunta hasta el presupuesto. Esto no optimiza el valor monetario ni el bote parimutuel. Cada columna cuesta 0,75 €; se deja sin modelar el Pleno al 15, así que el resultado financiero solo suma premios de 10–14 aciertos.", "",
        "## Resultado histórico por estrategia y presupuesto", "",
        "| Modelo | Estrategia | Presupuesto | Tarjetas | Máx. aciertos medio | Tarjetas con 13+ | P(13+) media estimada | Coste | Premios 10–14 | Neto | ROI |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary.itertuples(index=False):
        lines.append(
            f"| {row.model} | {row.strategy} | {row.budget_eur:.0f} € | {row.cards} | "
            f"{row.mean_actual_max_hits:.2f} | {int(row.cards_13plus)}/{row.cards} ({row.rate_13plus:.1%}) | "
            f"{row.mean_estimated_p13:.2%} | {row.total_cost_eur:.2f} € | {row.total_prize_eur:.2f} € | "
            f"{row.total_net_eur:.2f} € | {row.roi:.1%} |"
        )
    lines += [
        "", "## Límites antes de interpretar la rentabilidad", "",
        "Solo hay 62 tarjetas válidas, repartidas entre dos temporadas, y los premios proceden de un archivo de terceros con validación aritmética básica. La cifra observada de retorno es muy ruidosa y no prueba que una estrategia tenga ventaja futura. Además, los premios 10–14 dependen de recaudación, bote y reparto entre acertantes; no se puede extrapolar un ROI histórico a temporadas futuras con esta muestra. Las seis discrepancias entre el archivo de tarjeta y el resultado real se reflejan en el payout porque los boletos se liquidan con el signo oficial; no aportan evidencia de capacidad predictiva.", "",
        "El P(13+) calculado suma probabilidades independientes por partido y sirve como estimación del modelo, no como frecuencia observada garantizada. Los modelos y las reglas de selección deben quedar congelados antes de una evaluación prospectiva 2026/27. No se incluyen gastos adicionales de Elige8 ni premios del Pleno al 15.", "",
        f"Detalle por tarjeta y presupuesto: `{OUT_CARD.relative_to(ROOT)}`. Predicciones partido a partido con fecha de corte: `{OUT_MATCH.relative_to(ROOT)}`. Resumen reproducible: `{OUT_SUMMARY.relative_to(ROOT)}`.",
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Tarjetas: {cards.card_id.nunique()} | posiciones: {len(cards)} | fechas de corte: {cards.card_week.nunique()}")
    print(f"Signos oficiales distintos del resultado jugado: {int(cards.official_differs_from_played_fixture.sum())}")
    print(f"Acierto modal al resultado de fútbol: {played_accuracy:.2%}; al signo oficial: {official_accuracy:.2%}")
    print(summary.to_string(index=False))
    print(f"Informe: {REPORT}")


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    main()
