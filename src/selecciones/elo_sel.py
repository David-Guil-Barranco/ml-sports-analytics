"""Elo de selecciones masculinas (protocolo: docs/protocolo_elo_selecciones.md).

Solo resultados. `construir` recorre el histórico en orden cronológico y devuelve, para cada partido, la
diferencia de rating ANTERIOR al partido (sin fuga temporal). `ajustar_ordinal` convierte esa diferencia en
p(1,X,2) con un logit ordenado simétrico: P(1)=σ(z-c), P(2)=σ(-z-c), P(X)=resto, z = beta*(dr+h·local)/400.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "data/externos/selecciones/results.csv"

FINALES_CONTINENTALES = ("UEFA Euro", "Copa América", "African Cup of Nations", "AFC Asian Cup", "Gold Cup",
                         "CONCACAF Championship", "Confederations Cup", "Oceania Nations Cup")


def k_base(torneo: str) -> float:
    """K de partida según el tipo de torneo (escala del Elo de selecciones de uso común)."""
    t = str(torneo)
    if "qualification" in t.lower():
        return 40.0
    if t == "FIFA World Cup":
        return 60.0
    if t in FINALES_CONTINENTALES:
        return 50.0
    if "Nations League" in t:
        return 40.0
    if t == "Friendly":
        return 20.0
    return 30.0


def cargar(ruta: Path = CSV) -> pd.DataFrame:
    d = pd.read_csv(ruta, parse_dates=["date"])
    d = d.dropna(subset=["home_score", "away_score"]).sort_values("date", kind="stable").reset_index(drop=True)
    d["neutral"] = d["neutral"].astype(str).str.upper().eq("TRUE")
    d["y"] = np.where(d.home_score > d.away_score, 0, np.where(d.home_score == d.away_score, 1, 2))
    d["anio"] = d.date.dt.year
    return d


@dataclass(frozen=True)
class ParamsElo:
    escala_k: float = 1.0       # multiplica el K de cada torneo
    ventaja_local: float = 100.0
    regresion: float = 0.0      # fracción hacia 1500 cada 1 de enero
    margen: bool = True         # factor por diferencia de goles
    k_plano: float | None = None  # si se da, K único para todos los torneos (referencia «Elo sin ajustes»)


def construir(d: pd.DataFrame, p: ParamsElo) -> tuple[np.ndarray, dict[str, float]]:
    """dr_efectivo previo a cada partido (rating local - visitante + ventaja si no es neutral) y ratings finales."""
    r: dict[str, float] = {}
    out = np.empty(len(d))
    anio_ant = None
    loc, vis, neu = d.home_team.to_numpy(), d.away_team.to_numpy(), d.neutral.to_numpy()
    gl, gv, tor, anios = d.home_score.to_numpy(int), d.away_score.to_numpy(int), d.tournament.to_numpy(), d.anio.to_numpy()
    for i in range(len(d)):
        if p.regresion and anios[i] != anio_ant and anio_ant is not None:
            for k in r:
                r[k] += p.regresion * (1500.0 - r[k])
        anio_ant = anios[i]
        a, b = r.get(loc[i], 1500.0), r.get(vis[i], 1500.0)
        dr = a - b + (0.0 if neu[i] else p.ventaja_local)
        out[i] = dr
        esperado = 1.0 / (1.0 + 10.0 ** (-dr / 400.0))
        w = 1.0 if gl[i] > gv[i] else (0.5 if gl[i] == gv[i] else 0.0)
        k = p.k_plano if p.k_plano is not None else p.escala_k * k_base(tor[i])
        if p.margen:
            dif = abs(gl[i] - gv[i])
            k *= 1.0 if dif <= 1 else (1.5 if dif == 2 else (11.0 + dif) / 8.0)
        cambio = k * (w - esperado)
        r[loc[i]], r[vis[i]] = a + cambio, b - cambio
    return out, r


def probs_ordinal(dr: np.ndarray, beta: float, c: float) -> np.ndarray:
    z = beta * np.asarray(dr) / 400.0
    p1, p2 = expit(z - c), expit(-z - c)
    p = np.column_stack([p1, 1.0 - p1 - p2, p2])
    return np.clip(p, 1e-9, 1.0)


def log_loss(P: np.ndarray, y: np.ndarray) -> float:
    return float(-np.log(P[np.arange(len(y)), y]).mean())


def ajustar_ordinal(dr: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """(beta, c) por máxima verosimilitud."""
    def f(t):
        return log_loss(probs_ordinal(dr, t[0], abs(t[1]) + 1e-6), y)
    s = minimize(f, x0=[1.0, 0.5], method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-8})
    return float(s.x[0]), float(abs(s.x[1]) + 1e-6)
