"""Elo v2 para Primera/Segunda (módulo NUEVO; no modifica modelo_base.py ni el modelo congelado v1).

Mejoras respecto a v1:
  1. Margen de goles en la actualización (multiplicador ln(|dg|+1)+1 si `margen=True`).
  2. Regresión a la media al cambiar de temporada hacia la media de la división (en vez de
     decaimiento continuo hacia 1500 común). Al cambiar de división se conserva una fracción
     `cruce` de la distancia a la media de la división de origen.
  3. Ventaja de local por equipo (residuos contraídos hacia 0), expuesta como variable aparte
     `hfa_edge` para que el modelo aprenda su peso.

Sin fuga temporal: los partidos con el mismo `kickoff` se predicen antes de actualizar ningún estado.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

START = 1500.0
HFA = 55.0
ELO_POR_RESIDUO = 695.0  # ~ 1 / (ln10/400 * 0.25): puntos Elo por unidad de residuo de puntuación esperada


@dataclass(frozen=True)
class ParamsElo:
    k: float = 20.0
    lam: float = 0.35          # fracción de regresión a la media de división entre temporadas
    margen: bool = True
    cruce: float = 0.5         # fracción de la distancia a la media que se conserva al cambiar de división
    ofs_nuevo: float = 60.0    # puntos por debajo de la media para equipos sin historial (tras la 1ª temporada)
    hfa_prior: float = 30.0    # partidos de "prior" para la ventaja de local por equipo
    hfa_escala: float = 1.0


def _season_start_year(season: str) -> int:
    return int(season[:2])


def build_elo_v2(matches: pd.DataFrame, p: ParamsElo = ParamsElo()) -> pd.DataFrame:
    """Devuelve una fila por partido con elo2_signed, elo2_abs y hfa_edge (estado previo al partido)."""
    teams: dict[str, dict] = {}
    cache: dict[tuple[str, str], tuple[float, dict]] = {}  # (temporada, división) -> media división previa
    out = []
    primera = matches.season.map(_season_start_year).min()

    def media_prev(season: str, division: str) -> float:
        key = (season, division)
        if key not in cache:
            y = _season_start_year(season)
            vals = [t["elo"] for t in teams.values()
                    if t["div"] == division and _season_start_year(t["season"]) == y - 1]
            cache[key] = float(np.mean(vals)) if vals else START
        return cache[key]

    def get(team: str, season: str, division: str) -> dict:
        t = teams.get(team)
        y = _season_start_year(season)
        if t is None:
            base = media_prev(season, division)
            nuevo = START if y == primera else base - p.ofs_nuevo
            t = teams[team] = {"elo": nuevo, "season": season, "div": division,
                               "res": 0.0, "nh": 0.0}
            return t
        if t["season"] != season:
            m_dst = media_prev(season, division)
            if t["div"] == division:
                t["elo"] = m_dst + (1 - p.lam) * (t["elo"] - m_dst)
            else:
                m_src = media_prev(season, t["div"])
                t["elo"] = m_dst + p.cruce * (t["elo"] - m_src)
            t["season"], t["div"] = season, division
        return t

    for kick, grp in matches.groupby("kickoff", sort=True):
        staged = []
        for r in grp.itertuples(index=False):
            h = get(r.home_key, r.season, r.division)
            a = get(r.away_key, r.season, r.division)
            hfa_team = p.hfa_escala * ELO_POR_RESIDUO * h["res"] / (h["nh"] + p.hfa_prior)
            diff = h["elo"] + HFA - a["elo"]
            out.append({"kickoff": kick, "division": r.division, "home_key": r.home_key,
                        "away_key": r.away_key, "elo2_signed": diff / 400.0,
                        "elo2_abs": abs(diff) / 400.0, "hfa_edge": hfa_team / 400.0})
            staged.append((r, h, a, diff))
        for r, h, a, diff in staged:
            exp = 1 / (1 + 10 ** (-diff / 400.0))
            act = 1.0 if r.target == 0 else 0.5 if r.target == 1 else 0.0
            mult = (np.log(abs(r.home_goals - r.away_goals) + 1) + 1) if p.margen else 1.0
            ch = p.k * mult * (act - exp)
            h["res"] += act - exp
            h["nh"] += 1.0
            h["elo"] += ch
            a["elo"] -= ch
    return pd.DataFrame(out)
