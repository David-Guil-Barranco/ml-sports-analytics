"""Modelo de partido (protocolo, sección 5): p(1X2) a partir de la diferencia de Elo y goles Poisson con Dixon-Coles.

p(1X2): regresión logística multinomial con d = (Elo local - Elo visitante) / 400 y la X como referencia:
    log p1/pX = a1 + b1 d,   log p2/pX = a2 + b2 d.
Se calibra solo con partidos de Champions de temporadas ANTERIORES a la que se predice (los de campo neutral no entran en el ajuste).
En campo neutral (la final) se promedia p(d) con la p(-d) intercambiando 1 y 2: sin ventaja de local.
Goles: se reutilizan las funciones de src/simulador/goles.py (Poisson con corrección Dixon-Coles, rho congelado del proyecto)
para encontrar las tasas (lambda local, lambda visitante) que reproducen exactamente esa p(1X2).
"""
from __future__ import annotations

import json

import numpy as np
from scipy.optimize import minimize

from . import config as C

RIDGE = 1e-3
PRIOR = np.array([0.2, 0.9, -0.25, -0.9])   # a1, b1, a2, b2: valor de partida/respaldo si hay muy pocos partidos


def _probs(theta: np.ndarray, d: np.ndarray) -> np.ndarray:
    z1 = theta[0] + theta[1] * d
    z2 = theta[2] + theta[3] * d
    m = np.maximum(np.maximum(z1, z2), 0.0)
    e1, e2, e0 = np.exp(z1 - m), np.exp(z2 - m), np.exp(-m)
    s = e1 + e0 + e2
    return np.stack([e1 / s, e0 / s, e2 / s], axis=1)


def ajustar(d: np.ndarray, resultado: np.ndarray) -> np.ndarray:
    """theta = (a1, b1, a2, b2). `resultado`: 0 = gana local, 1 = empate, 2 = gana visitante. Con < 60 partidos se devuelve el valor de respaldo."""
    d = np.asarray(d, float)
    y = np.asarray(resultado, int)
    if len(d) < 60:
        return PRIOR.copy()

    def nll(t):
        p = _probs(t, d)
        return -np.log(np.maximum(p[np.arange(len(y)), y], 1e-12)).sum() / len(y) + RIDGE * (t[1] ** 2 + t[3] ** 2)

    r = minimize(nll, PRIOR, method="BFGS")
    return r.x


def predecir(theta: np.ndarray, d: np.ndarray, neutral: np.ndarray | bool = False) -> np.ndarray:
    d = np.asarray(d, float)
    p = _probs(theta, d)
    neutral = np.broadcast_to(np.asarray(neutral, bool), d.shape)
    if neutral.any():
        q = _probs(theta, -d)[:, ::-1]
        p = np.where(neutral[:, None], 0.5 * (p + q), p)
    return p


def rho_dc() -> float:
    return float(json.loads(C.RHO_JSON.read_text(encoding="utf-8"))["rho"][C.RHO_DIVISION])


def tasas(p: np.ndarray, rho: float | None = None):
    """(lambda local, lambda visitante, error máx.) del Poisson-DC que reproduce p(1X2) (simulador.goles.calibrar_lambdas)."""
    C.preparar_rutas()
    from simulador import goles
    return goles.calibrar_lambdas(np.asarray(p, float), rho_dc() if rho is None else rho)
