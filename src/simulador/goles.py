"""Poisson con corrección Dixon-Coles: de p(1X2) a un par de tasas (lambda local, visitante) y muestreo de marcadores.

La convención de la corrección y el truncamiento (0-10 goles) son los de
src/laliga/evaluar_poisson_walk_forward.py (poisson_grid), vectorizados.
"""
from __future__ import annotations

import numpy as np
from scipy.special import gammaln

MAXG = 10
K = np.arange(MAXG + 1)
TRIL = np.tril_indices(MAXG + 1, -1)   # local > visitante (filas = goles local)
TRIU = np.triu_indices(MAXG + 1, 1)


def rejillas(lh, la, rho: float) -> np.ndarray:
    """(N, 11, 11): P(goles local = i, goles visitante = j), normalizada."""
    lh = np.maximum(np.atleast_1d(np.asarray(lh, float)), 1e-8)
    la = np.maximum(np.atleast_1d(np.asarray(la, float)), 1e-8)
    ph = np.exp(-lh[:, None] + K[None] * np.log(lh)[:, None] - gammaln(K + 1)[None])
    pa = np.exp(-la[:, None] + K[None] * np.log(la)[:, None] - gammaln(K + 1)[None])
    g = ph[:, :, None] * pa[:, None, :]
    if rho:
        g[:, 0, 0] *= 1 - lh * la * rho
        g[:, 0, 1] *= 1 + lh * rho
        g[:, 1, 0] *= 1 + la * rho
        g[:, 1, 1] *= 1 - rho
    return g / g.sum(axis=(1, 2), keepdims=True)


def p1x2(g: np.ndarray) -> np.ndarray:
    p1 = g[:, TRIL[0], TRIL[1]].sum(1)
    px = g[:, K, K].sum(1)
    p2 = g[:, TRIU[0], TRIU[1]].sum(1)
    return np.stack([p1, px, p2], 1)


def calibrar_lambdas(p: np.ndarray, rho: float, iteraciones: int = 80, tol: float = 1e-10):
    """Newton amortiguado en log-lambda para que p1x2(rejillas(lh, la, rho)) = p. Devuelve (lh, la, error_max)."""
    p = np.asarray(p, float)
    p = p / p.sum(1, keepdims=True)
    n = len(p)
    if n == 0:
        return np.zeros(0), np.zeros(0), 0.0
    u = np.tile(np.log([1.4, 1.1]), (n, 1))
    u[:, 0] += 0.6 * (p[:, 0] - p[:, 2])
    u[:, 1] -= 0.6 * (p[:, 0] - p[:, 2])

    def res(u):
        q = p1x2(rejillas(np.exp(u[:, 0]), np.exp(u[:, 1]), rho))
        return np.stack([q[:, 0] - p[:, 0], q[:, 2] - p[:, 2]], 1)

    for _ in range(iteraciones):
        r = res(u)
        if np.abs(r).max() < tol:
            break
        e = 1e-6
        J = np.zeros((n, 2, 2))
        for j in range(2):
            d = u.copy()
            d[:, j] += e
            J[:, :, j] = (res(d) - r) / e
        det = J[:, 0, 0] * J[:, 1, 1] - J[:, 0, 1] * J[:, 1, 0]
        det = np.where(np.abs(det) < 1e-14, 1e-14, det)
        du = np.stack([(J[:, 1, 1] * r[:, 0] - J[:, 0, 1] * r[:, 1]) / det,
                       (-J[:, 1, 0] * r[:, 0] + J[:, 0, 0] * r[:, 1]) / det], 1)
        du = np.clip(du, -0.5, 0.5)
        u = np.clip(u - du, np.log(0.05), np.log(6.0))
    err = float(np.abs(res(u)).max()) if n else 0.0
    return np.exp(u[:, 0]), np.exp(u[:, 1]), err


def cdf_planas(g: np.ndarray) -> np.ndarray:
    c = np.cumsum(g.reshape(len(g), (MAXG + 1) ** 2), axis=1)
    c[:, -1] = 1.0
    return c


def muestrear(cdf: np.ndarray, n_sims: int, rng: np.random.Generator):
    """Marcadores (n_sims, N) de goles local y visitante a partir de las cdf planas (N, 121)."""
    n = len(cdf)
    gh = np.empty((n_sims, n), np.int16)
    ga = np.empty((n_sims, n), np.int16)
    u = rng.random((n_sims, n))
    for j in range(n):
        idx = np.minimum(np.searchsorted(cdf[j], u[:, j], side="right"), cdf.shape[1] - 1)
        gh[:, j] = idx // (MAXG + 1)
        ga[:, j] = idx % (MAXG + 1)
    return gh, ga
