"""Combina el listado de jornadas con cuotas 1X2 de Football-Data.co.uk.

Uso desde la raíz:
    python src/laliga/integrar_cuotas_1x2.py

Conserva cuotas Bet365, consenso medio y cuotas Bet365 de cierre. El origen
CSV completo se guarda aparte para mantener trazabilidad.
"""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
ROUNDS = ROOT / "data/laliga/SP1_26-27_jornadas_1-7.csv"
SOURCE = ROOT / "data/laliga/SP1_26-27_football-data.csv"

ODDS = [
    "B365H", "B365D", "B365A",
    "AvgH", "AvgD", "AvgA",
    "B365CH", "B365CD", "B365CA",
]
ALIASES = {
    "Racing Santander": "Santander",
    "Deportivo": "La Coruna",
}


def team_key(value: str) -> str:
    value = ALIASES.get(value, value)
    return " ".join(value.casefold().split())


def main() -> None:
    rounds = pd.read_csv(ROUNDS)
    rounds = rounds.drop(columns=[*ODDS, "OddsSource", "OddsSourceUpdated"], errors="ignore")
    source = pd.read_csv(SOURCE)
    required = {"HomeTeam", "AwayTeam", "FTHG", "FTAG", *ODDS}
    missing = required.difference(source.columns)
    if missing:
        raise ValueError(f"Faltan columnas en el CSV fuente: {sorted(missing)}")

    rounds["_home_key"] = rounds["HomeTeam"].map(team_key)
    rounds["_away_key"] = rounds["AwayTeam"].map(team_key)
    source_matches = source[["HomeTeam", "AwayTeam", "FTHG", "FTAG", *ODDS]].copy()
    source_matches["_home_key"] = source_matches["HomeTeam"].map(team_key)
    source_matches["_away_key"] = source_matches["AwayTeam"].map(team_key)
    source_matches = source_matches.rename(columns={
        "FTHG": "FTHG_source", "FTAG": "FTAG_source"
    })

    enriched = rounds.merge(
        source_matches[["_home_key", "_away_key", "FTHG_source", "FTAG_source", *ODDS]],
        on=["_home_key", "_away_key"],
        how="left",
        validate="one_to_one",
        indicator=True,
    )
    unmatched = enriched[enriched["_merge"] != "both"]
    if not unmatched.empty:
        names = unmatched[["HomeTeam", "AwayTeam"]].to_dict("records")
        raise ValueError(f"Partidos sin cuota equivalente: {names}")

    score_mismatch = enriched[
        (enriched["FTHG"] != enriched["FTHG_source"])
        | (enriched["FTAG"] != enriched["FTAG_source"])
    ]
    if not score_mismatch.empty:
        names = score_mismatch[["HomeTeam", "AwayTeam"]].to_dict("records")
        raise ValueError(f"Los marcadores no coinciden con la fuente: {names}")

    if enriched[ODDS].isna().any().any():
        raise ValueError("Hay cuotas 1X2 faltantes en partidos de las jornadas 1-7.")

    enriched["OddsSource"] = "Football-Data.co.uk"
    enriched["OddsSourceUpdated"] = "2026-10-09"
    enriched = enriched.drop(columns=[
        "_home_key", "_away_key", "_merge", "FTHG_source", "FTAG_source"
    ])
    enriched.to_csv(ROUNDS, index=False)
    print(f"Cuotas integradas en {ROUNDS}")
    print(f"Partidos: {len(enriched)} | todos con Bet365, promedio y cierre 1X2")


if __name__ == "__main__":
    main()
