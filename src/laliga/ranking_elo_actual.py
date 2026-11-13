"""Create a current Primera + Segunda Elo ranking from the project's results.

Ratings reproduce the Elo state used by modelo_base.build_features (mismas constantes):
1500 initial rating, K=20, +55 home advantage in expectation, and a 365-day
half-life toward 1500. Historical Spanish league results seed the state; only
completed 2026/27 matches update it. Odds and non-Spanish competitions are not
used.
"""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
OUT = DATA / "elo_actual_sp1_sp2.csv"
REPORT = ROOT / "docs/laliga/elo_actual_sp1_sp2.md"
SNAPSHOT = pd.Timestamp.today().normalize()

sys.path.insert(0, str(ROOT / "src/laliga"))
import evaluar_historico_sp1_sp2 as source  # noqa: E402

# Constantes únicas del núcleo: no las dupliquéis aquí.
START = source.common.START_RATING
K = source.common.ELO_K
HOME_ADVANTAGE = source.common.ELO_HOME_ADVANTAGE
HALF_LIFE_DAYS = source.common.ELO_HALF_LIFE_DAYS
DISPLAY_NAMES = {
    "alaves": "Alavés", "almeria": "Almería", "athletic bilbao": "Athletic Club",
    "atletico madrid": "Atlético de Madrid", "barcelona": "Barcelona", "betis": "Real Betis",
    "burgos": "Burgos", "cadiz": "Cádiz", "castellon": "Castellón", "ceuta": "Ceuta",
    "celta": "Celta", "celta b": "Celta B", "cordoba": "Córdoba", "deportivo la coruna": "Deportivo",
    "eibar": "Eibar", "eldense": "Eldense", "elche": "Elche", "espanyol": "Espanyol",
    "espanol": "Espanyol", "getafe": "Getafe", "girona": "Girona", "granada": "Granada",
    "la coruna": "Deportivo", "las palmas": "Las Palmas", "leganes": "Leganés",
    "levante": "Levante", "malaga": "Málaga", "mallorca": "Mallorca", "osasuna": "Osasuna",
    "oviedo": "Real Oviedo", "rayo vallecano": "Rayo Vallecano", "real madrid": "Real Madrid",
    "real sociedad": "Real Sociedad", "sabadell": "Sabadell", "santander": "Racing de Santander",
    "sociedad": "Real Sociedad", "sociedad b": "Real Sociedad B", "sp gijon": "Sporting de Gijón",
    "sporting gijon": "Sporting de Gijón", "sevilla": "Sevilla", "tenerife": "Tenerife",
    "valencia": "Valencia", "valladolid": "Valladolid", "vallecano": "Rayo Vallecano",
    "villarreal": "Villarreal", "andorra": "Andorra", "albacete": "Albacete",
}


def load_current(division: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    path = DATA / f"{division}_26-27_actualizado.csv"
    raw = pd.read_csv(path, encoding="latin-1")
    raw = raw.dropna(subset=["Date", "HomeTeam", "AwayTeam"]).copy()
    dates = pd.to_datetime(raw.Date, errors="coerce", dayfirst=True)
    raw["kickoff"] = pd.to_datetime(
        dates.dt.strftime("%Y-%m-%d") + " " + raw.get("Time", pd.Series("12:00", index=raw.index))
        .fillna("12:00").astype(str).str.slice(0, 5), errors="coerce")
    raw = raw.dropna(subset=["kickoff"])
    raw["home_name_key"] = raw.HomeTeam.map(source.common.team_key)
    raw["away_name_key"] = raw.AwayTeam.map(source.common.team_key)
    raw["home_key"] = "spain:" + raw.home_name_key
    raw["away_key"] = "spain:" + raw.away_name_key
    raw["division"] = division
    schedule = pd.concat([
        raw[["division", "HomeTeam", "home_key", "kickoff"]].rename(
            columns={"HomeTeam": "team", "home_key": "team_key"}),
        raw[["division", "AwayTeam", "away_key", "kickoff"]].rename(
            columns={"AwayTeam": "team", "away_key": "team_key"}),
    ], ignore_index=True)
    played = raw.dropna(subset=["FTHG", "FTAG"]).copy()
    played["home_goals"] = pd.to_numeric(played.FTHG, errors="coerce")
    played["away_goals"] = pd.to_numeric(played.FTAG, errors="coerce")
    played = played.dropna(subset=["home_goals", "away_goals"])
    played["season"] = "26-27"
    return played[["kickoff", "season", "division", "home_key", "away_key",
                   "home_name_key", "away_name_key", "home_goals", "away_goals"]], schedule


def main() -> None:
    historical = source.load_spain()
    prior = historical[["kickoff", "season", "division", "home_key", "away_key",
                        "home_name_key", "away_name_key", "home_goals", "away_goals"]].copy()
    current_results, schedules = [], []
    for division in ("SP1", "SP2"):
        played, schedule = load_current(division)
        current_results.append(played)
        schedules.append(schedule)
    current = pd.concat(current_results, ignore_index=True)
    matches = pd.concat([prior, current], ignore_index=True).sort_values(
        ["kickoff", "division", "home_name_key", "away_name_key"], kind="stable")

    ratings: dict[str, float] = {}
    last_played: dict[str, pd.Timestamp] = {}
    games_current: dict[str, int] = {}
    current_cutoff = current.kickoff.max().normalize()
    for kickoff, block in matches.groupby("kickoff", sort=True):
        updates: list[tuple[str, float]] = []
        for row in block.itertuples(index=False):
            home, away = row.home_key, row.away_key
            def rating_at(team: str) -> float:
                if team not in ratings:
                    return START
                days = max(0.0, (kickoff - last_played[team]).total_seconds() / 86400)
                decay = 0.5 ** (days / HALF_LIFE_DAYS)
                return START + (ratings[team] - START) * decay
            home_rating, away_rating = rating_at(home), rating_at(away)
            expected_home = 1.0 / (1.0 + 10.0 ** (-((home_rating + HOME_ADVANTAGE - away_rating) / 400.0)))
            if row.home_goals > row.away_goals:
                actual_home = 1.0
            elif row.home_goals == row.away_goals:
                actual_home = 0.5
            else:
                actual_home = 0.0
            change = K * (actual_home - expected_home)
            updates.extend([(home, home_rating + change), (away, away_rating - change)])
            if row.season == "26-27":
                games_current[home] = games_current.get(home, 0) + 1
                games_current[away] = games_current.get(away, 0) + 1
        # Apply only after every fixture at this kickoff has been forecast/scored.
        for team, rating in updates:
            ratings[team] = rating
            last_played[team] = kickoff

    roster = pd.concat(schedules, ignore_index=True).drop_duplicates("team_key")
    # Use the latest available season schedule label for division and display name.
    result = roster.groupby("team_key", as_index=False, sort=False).agg(
        division=("division", "first"), team=("team", "first"))
    result["team"] = [DISPLAY_NAMES.get(key.removeprefix("spain:"), name)
                      for key, name in zip(result.team_key, result.team)]
    result["elo"] = [
        START + (ratings.get(key, START) - START) *
        0.5 ** (max(0.0, (SNAPSHOT - last_played[key]).total_seconds() / 86400) / HALF_LIFE_DAYS)
        if key in last_played else START
        for key in result.team_key
    ]
    result["partidos_26_27"] = [games_current.get(key, 0) for key in result.team_key]
    result["ultimo_partido"] = [last_played[key].date().isoformat() if key in last_played else ""
                                for key in result.team_key]
    result["dias_desde_ultimo"] = [
        int((SNAPSHOT - last_played[key].normalize()).days) if key in last_played else pd.NA
        for key in result.team_key
    ]
    result["elo"] = result.elo.round(1)
    result = result.sort_values(["elo", "team"], ascending=[False, True]).reset_index(drop=True)
    result.insert(0, "puesto", np.arange(1, len(result) + 1))
    result["puesto_division"] = result.groupby("division").cumcount() + 1
    result["fecha_corte"] = SNAPSHOT.date().isoformat()
    result["team_key"] = result.team_key
    result.to_csv(OUT, index=False, encoding="utf-8-sig")

    lines = ["# Clasificación Elo actual: Primera y Segunda", "",
             f"**Corte:** {SNAPSHOT.date().isoformat()}. Se incluyen {len(result)} equipos que aparecen en el calendario 2026/27 de Primera o Segunda. El último resultado disponible del curso es {current_cutoff.date().isoformat()}; los ratings decaen hacia 1500 durante el tiempo sin partidos.", "",
             f"El cálculo reproduce la configuración del estado Elo usado en el predictor: inicio en {START:.0f}, K={K:g}, ventaja local de {HOME_ADVANTAGE:g} puntos en la expectativa y semivida de {HALF_LIFE_DAYS:g} días. La expectativa de partido se actualiza con victoria/empate/derrota, no con margen de goles. Se procesan todos los resultados históricos españoles disponibles desde 2008/09 y después los partidos finalizados de 2026/27. Los partidos futuros del calendario solo sirven para listar equipos; no alteran sus ratings. No se usan cuotas.", "",
             "Elo no es una probabilidad de ganar ni una clasificación oficial: mide fuerza relativa según resultados pasados. Para convertir la diferencia de Elo en probabilidad de un enfrentamiento hay que añadir localía y calibrar el modelo. Equipos con pocos partidos de esta temporada conservan más incertidumbre; los recién ascendidos heredan sus resultados históricos de Segunda y no empiezan de cero.", "",
             "| Puesto global | Puesto división | Equipo | División | Elo | PJ 26/27 | Último partido | Días desde partido |", "|---:|---:|---|---|---:|---:|---|---:|"]
    for row in result.itertuples(index=False):
        lines.append(f"| {row.puesto} | {row.puesto_division} | {row.team} | {row.division} | {row.elo:.1f} | {row.partidos_26_27} | {row.ultimo_partido or 'Sin partidos'} | {row.dias_desde_ultimo if pd.notna(row.dias_desde_ultimo) else '—'} |")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Snapshot {SNAPSHOT.date()} | último partido actual {current_cutoff.date()} | {len(result)} equipos")
    print(result[["puesto", "team", "division", "elo", "partidos_26_27", "ultimo_partido"]].to_string(index=False))
    print(f"CSV: {OUT}\nInforme: {REPORT}")


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    main()
