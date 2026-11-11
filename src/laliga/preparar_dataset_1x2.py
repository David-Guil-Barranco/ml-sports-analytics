"""Prepara un conjunto histórico unificado para clasificación 1-X-2.

Uso desde la raíz del proyecto:
    python src/laliga/preparar_dataset_1x2.py

Incluye las temporadas locales 2021/22–2025/26 y las jornadas 1–7 de
2026/27, con cuotas Bet365, promedio y cierre cuando estén disponibles.
"""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
OUTPUT = DATA / "dataset_entrenamiento_1x2.csv"
SEASONS = ["21-22", "22-23", "23-24", "24-25", "25-26"]
KEEP = [
    "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "Matchday",
    "B365H", "B365D", "B365A", "AvgH", "AvgD", "AvgA",
    "B365CH", "B365CD", "B365CA",
]


def read_season(path: Path, season: str) -> pd.DataFrame:
    frame = pd.read_csv(path, low_memory=False)
    if "FTR" not in frame.columns and {"FTHG", "FTAG"}.issubset(frame.columns):
        frame["FTR"] = "D"
        frame.loc[frame["FTHG"] > frame["FTAG"], "FTR"] = "H"
        frame.loc[frame["FTHG"] < frame["FTAG"], "FTR"] = "A"
    if "Matchday" not in frame.columns:
        frame = frame.copy()
        frame["Matchday"] = pd.NA
    missing = set(KEEP).difference(frame.columns)
    if missing:
        raise ValueError(f"{path.name}: faltan columnas {sorted(missing)}")
    frame = frame[KEEP].copy()
    dates = frame["Date"].astype(str)
    iso_mask = dates.str.match(r"^\d{4}-\d{2}-\d{2}")
    parsed = pd.Series(pd.NaT, index=frame.index, dtype="datetime64[ns]")
    parsed.loc[iso_mask] = pd.to_datetime(dates.loc[iso_mask], errors="coerce")
    parsed.loc[~iso_mask] = pd.to_datetime(
        dates.loc[~iso_mask], dayfirst=True, errors="coerce"
    )
    frame["Date"] = parsed
    frame["Season"] = season
    frame["OddsSource"] = "Football-Data.co.uk"
    return frame


def main() -> None:
    frames = [
        read_season(DATA / f"SP1_{season}.csv", season)
        for season in SEASONS
    ]
    current = read_season(
        DATA / "SP1_26-27_jornadas_1-7.csv", "26-27 jornadas 1-7"
    )
    frames.append(current)
    dataset = pd.concat(frames, ignore_index=True)

    # Mantener solo partidos con etiqueta 1-X-2 válida y al menos la cuota
    # Bet365 prepartido completa; Avg y cierre quedan como variables auxiliares.
    dataset = dataset[dataset["FTR"].isin(["H", "D", "A"])]
    dataset = dataset.dropna(subset=["B365H", "B365D", "B365A"])
    dataset["Target_1X2"] = dataset["FTR"].map({"H": 1, "D": 0, "A": 2})
    dataset.to_csv(OUTPUT, index=False, date_format="%Y-%m-%d")
    print(f"Dataset 1-X-2 guardado: {OUTPUT}")
    print(f"Partidos: {len(dataset)} | temporadas: {dataset['Season'].nunique()}")
    print("Resultados:")
    print(dataset["FTR"].value_counts().sort_index().to_string())
    print("Cuotas Bet365 completas: sí")


if __name__ == "__main__":
    main()
