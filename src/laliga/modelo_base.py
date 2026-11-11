"""Núcleo compartido del predictor 1-X-2 de Primera y Segunda.

Contiene la normalización de nombres de equipo, el estado Elo + forma/goles/xG
calculado antes de cada partido (sin fuga temporal: los partidos simultáneos se
predicen antes de actualizar ningún estado), la regresión softmax y la
asignación de partidos a semanas de Quiniela (viernes 00:00).

Todos los scripts deben importar de aquí; no dupliquéis constantes Elo.
"""
from __future__ import annotations

import re
import unicodedata

import numpy as np
import pandas as pd

CLASS = {"H": 0, "D": 1, "A": 2}
SIGNS = np.array(["1", "X", "2"])
START_RATING = 1500.0
ELO_K = 20.0
ELO_HOME_ADVANTAGE = 55.0
ELO_HALF_LIFE_DAYS = 365.0
GOAL_PRIOR = 1.35
FORM_HALF_LIFE_DAYS = 35.0

# Normalización conservadora: no elimina sufijos B, U21, femenino o reservas.
ALIASES = {
    "man utd": "manchester united", "man united": "manchester united",
    "man city": "manchester city", "ath madrid": "atletico madrid",
    "ath bilbao": "athletic bilbao", "athletic club": "athletic bilbao",
    "la coruna": "deportivo la coruna",
    "racing santander": "racing santander", "racing de santander": "racing santander",
    "real oviedo": "real oviedo", "r oviedo": "real oviedo", "oviedo": "real oviedo",
    "alaves": "alaves", "espanyol": "espanyol", "espanol": "espanyol",
    "vallecano": "rayo vallecano",
}


def team_key(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    return ALIASES.get(text, text)


def build_features(matches: pd.DataFrame) -> pd.DataFrame:
    """Feature snapshots before kickoff, with calendar-time decay and no same-time leakage."""
    matches = matches.copy()
    for col in ("home_xg", "away_xg"):
        if col not in matches:
            matches[col] = np.nan
        matches[col] = pd.to_numeric(matches[col], errors="coerce")
    teams: dict[str, dict[str, float]] = {}
    output = []

    def state(team: str, now: pd.Timestamp) -> dict[str, float]:
        s = teams.get(team)
        if s is None:
            return {"elo": START_RATING, "for": GOAL_PRIOR, "against": GOAL_PRIOR,
                    "points": 1.0, "n": 0.0, "last": now,
                    "xg_for": GOAL_PRIOR, "xg_against": GOAL_PRIOR, "xg_n": 0.0}
        days = max(0.0, (now - s["last"]).total_seconds() / 86400)
        decay = 0.5 ** (days / FORM_HALF_LIFE_DAYS)
        elo_decay = 0.5 ** (days / ELO_HALF_LIFE_DAYS)
        prior_n = 5.0
        xg_days = max(0.0, (now - s.get("xg_last", s["last"])).total_seconds() / 86400)
        xg_decay = 0.5 ** (xg_days / FORM_HALF_LIFE_DAYS)
        xg_n = s.get("xg_n", 0.0) * xg_decay
        return {
            "elo": START_RATING + (s["elo"] - START_RATING) * elo_decay,
            "for": (s["for"] * decay + prior_n * GOAL_PRIOR) / (s["n"] * decay + prior_n),
            "against": (s["against"] * decay + prior_n * GOAL_PRIOR) / (s["n"] * decay + prior_n),
            "points": (s["points"] * decay + prior_n) / (s["n"] * decay + prior_n),
            "n": s["n"] * decay,
            "xg_for": (s.get("xg_for", 0.0) * xg_decay + prior_n * GOAL_PRIOR) / (xg_n + prior_n),
            "xg_against": (s.get("xg_against", 0.0) * xg_decay + prior_n * GOAL_PRIOR) / (xg_n + prior_n),
            "xg_n": xg_n,
            "last": now,
        }

    # Predict every fixture at the same timestamp before updating any result at that timestamp.
    for kickoff, simultaneous in matches.groupby("kickoff", sort=True):
        staged = []
        for row in simultaneous.itertuples(index=False):
            hs, aws = state(row.home_key, kickoff), state(row.away_key, kickoff)
            elo_diff = hs["elo"] + ELO_HOME_ADVANTAGE - aws["elo"]
            out = {
                "kickoff": kickoff, "season": row.season, "division": row.division,
                "home_team": row.HomeTeam, "away_team": row.AwayTeam,
                "home_key": row.home_key, "away_key": row.away_key,
                "home_name_key": row.home_name_key, "away_name_key": row.away_name_key,
                "target": row.target, "home_goals": row.home_goals, "away_goals": row.away_goals,
                "elo_signed": elo_diff / 400.0, "elo_abs": abs(elo_diff) / 400.0,
                "goal_edge": ((hs["for"] - aws["for"]) + (aws["against"] - hs["against"])) / 2.0,
                "form_edge": hs["points"] - aws["points"],
                "home_attack": hs["for"] - GOAL_PRIOR,
                "away_attack": aws["for"] - GOAL_PRIOR,
                "home_defence": hs["against"] - GOAL_PRIOR,
                "away_defence": aws["against"] - GOAL_PRIOR,
                "xg_edge": ((hs["xg_for"] - aws["xg_for"]) +
                            (aws["xg_against"] - hs["xg_against"])) / 2.0,
                "home_xg_attack": hs["xg_for"] - GOAL_PRIOR,
                "away_xg_attack": aws["xg_for"] - GOAL_PRIOR,
                "home_xg_defence": hs["xg_against"] - GOAL_PRIOR,
                "away_xg_defence": aws["xg_against"] - GOAL_PRIOR,
                "xg_experience": np.log1p(min(hs["xg_n"], aws["xg_n"])) / 3.0,
                "home_xg_appearances": hs["xg_n"], "away_xg_appearances": aws["xg_n"],
                "experience": np.log1p(min(hs["n"], aws["n"])) / 3.0,
                "home_team_appearances": hs["n"], "away_team_appearances": aws["n"],
            }
            output.append(out)
            staged.append(row)
        for row in staged:
            home, away = row.home_key, row.away_key
            hs = state(home, kickoff)
            aws = state(away, kickoff)
            expected = 1 / (1 + 10 ** (-(hs["elo"] + ELO_HOME_ADVANTAGE - aws["elo"]) / 400.0))
            actual = 1.0 if row.target == 0 else 0.5 if row.target == 1 else 0.0
            change = ELO_K * (actual - expected)
            hp, ap = ((3.0, 0.0) if row.target == 0 else (0.0, 3.0) if row.target == 2 else (1.0, 1.0))
            # Store decayed sufficient statistics at this timestamp; the next state() applies elapsed-time shrinkage.
            for team, gf, ga, pts in ((home, row.home_goals, row.away_goals, hp),
                                      (away, row.away_goals, row.home_goals, ap)):
                old = teams.get(team)
                if old is None:
                    old = {"elo": START_RATING, "for": 0.0, "against": 0.0, "points": 0.0,
                           "n": 0.0, "last": kickoff, "xg_for": 0.0, "xg_against": 0.0,
                           "xg_n": 0.0, "xg_last": kickoff}
                days = max(0.0, (kickoff - old["last"]).total_seconds() / 86400)
                decay = 0.5 ** (days / FORM_HALF_LIFE_DAYS)
                elo_decay = 0.5 ** (days / ELO_HALF_LIFE_DAYS)
                rating = START_RATING + (old["elo"] - START_RATING) * elo_decay
                teams[team] = {
                    "elo": rating + (change if team == home else -change),
                    "for": old["for"] * decay + float(gf),
                    "against": old["against"] * decay + float(ga),
                    "points": old["points"] * decay + pts,
                    "n": old["n"] * decay + 1.0, "last": kickoff,
                    "xg_for": old.get("xg_for", 0.0),
                    "xg_against": old.get("xg_against", 0.0),
                    "xg_n": old.get("xg_n", 0.0),
                    "xg_last": old.get("xg_last", kickoff),
                }
            # xG is updated only after the fixture snapshot, so no same-match
            # xG can leak into its own pre-match features.
            if pd.notna(row.home_xg) and pd.notna(row.away_xg):
                for team, xgf, xga in ((home, row.home_xg, row.away_xg),
                                       (away, row.away_xg, row.home_xg)):
                    old = teams[team]
                    xg_days = max(0.0, (kickoff - old["xg_last"]).total_seconds() / 86400)
                    xg_decay = 0.5 ** (xg_days / FORM_HALF_LIFE_DAYS)
                    teams[team]["xg_for"] = old["xg_for"] * xg_decay + float(xgf)
                    teams[team]["xg_against"] = old["xg_against"] * xg_decay + float(xga)
                    teams[team]["xg_n"] = old["xg_n"] * xg_decay + 1.0
                    teams[team]["xg_last"] = kickoff
    return pd.DataFrame(output)


def fit_softmax(x: np.ndarray, y: np.ndarray, steps: int = 700) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mean = x[:, 1:].mean(axis=0)
    scale = x[:, 1:].std(axis=0)
    scale[scale < 1e-8] = 1.0
    z = np.column_stack([np.ones(len(x)), (x[:, 1:] - mean) / scale])
    weights = np.zeros((3, z.shape[1]))
    onehot = np.eye(3)[y]
    for step in range(steps):
        logits = np.clip(z @ weights.T, -30, 30)
        probs = np.exp(logits - logits.max(axis=1, keepdims=True))
        probs /= probs.sum(axis=1, keepdims=True)
        grad = (probs - onehot).T @ z / len(y)
        grad[:, 1:] += 0.015 * weights[:, 1:]
        weights -= (0.12 / (1 + step / 250)) * grad
    return weights, mean, scale


def predict(x: np.ndarray, fit: tuple[np.ndarray, np.ndarray, np.ndarray]) -> np.ndarray:
    w, mean, scale = fit
    z = np.column_stack([np.ones(len(x)), (x[:, 1:] - mean) / scale])
    logits = np.clip(z @ w.T, -30, 30)
    p = np.exp(logits - logits.max(axis=1, keepdims=True))
    return p / p.sum(axis=1, keepdims=True)


def add_week_card_dates(matches: pd.DataFrame) -> pd.DataFrame:
    """Congela cada partido al viernes 00:00 de su semana de Quiniela.

    `kickoff` pasa a ser el inicio de la semana, de modo que build_features
    predice todos los partidos de la semana antes de actualizar con ellos.
    La hora real se conserva en `actual_kickoff`.
    """
    out = matches.copy()
    out["actual_kickoff"] = pd.to_datetime(out.kickoff)
    match_date = out.actual_kickoff.dt.normalize()
    out["card_week"] = match_date - pd.to_timedelta((match_date.dt.weekday - 4) % 7, unit="D")
    out["kickoff"] = out.card_week
    return out.sort_values(["kickoff", "actual_kickoff", "division", "home_name_key"]).reset_index(drop=True)
