"""Valor esperado (EV) de columnas y sistemas de La Quiniela con reparto pari-mutuel.

Modelo (supuestos explícitos; ver docs/quiniela/ev_pari_mutuel.md):
  * p[i, s]: probabilidad del modelo (verdadera) del signo s en el partido i (14 partidos).
  * q[i, s]: porcentaje del público (LAE) normalizado. Se asume que los T boletos del público eligen cada signo de
    forma independiente entre partidos con esas frecuencias. (La realidad tiene correlación entre signos: la
    cantidad de acertantes es más dispersa que Poisson; ver limitaciones.)
  * Para un resultado r, el número de OTROS acertantes de la categoría k es Poisson(lambda_k(r)),
    lambda_k(r) = T * P_publico(exactamente k aciertos | r). Si m columnas propias aciertan k, el premio por columna es
    S_k / (m + X) y E[1/(m+X)] se calcula exacto para lambda pequeño y por desarrollo de Taylor para lambda grande.
  * S_k = SHARE[k] * recaudacion (recaudacion = 0,75 * T). Categoría Especial: (7,5 % * recaudacion + bote) entre
    quienes aciertan 14 y el Pleno al 15 (pleno elegido de forma fija).
  * No se modelan los traspasos entre categorías sin acertantes (ver reglas_premios.py).
La suma se hace sobre los 3^14 = 4.782.969 resultados posibles (numba si está instalado; si no, NumPy en bloques).
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field

import numpy as np
from scipy.stats import poisson

import reglas_premios as rg

N = 14
NR = 3 ** N
POW3 = 3 ** np.arange(N)

try:  # numba es opcional
    from numba import njit, prange

    @njit(parallel=True, cache=False)
    def _kernel(p, q, T, pw, out_p, out_lam):
        for r in prange(NR):
            pr = 1.0
            dist = np.zeros(15)
            dist[0] = 1.0
            for i in range(14):
                d = (r // pw[i]) % 3
                pr *= p[i, d]
                h = q[i, d]
                for j in range(i + 1, 0, -1):
                    dist[j] = dist[j] * (1.0 - h) + dist[j - 1] * h
                dist[0] *= (1.0 - h)
            out_p[r] = pr
            for k in range(10, 15):
                out_lam[k - 10, r] = T * dist[k]
    HAY_NUMBA = True
except Exception:  # noqa: BLE001
    HAY_NUMBA = False


def _kernel_numpy(p, q, T, out_p, out_lam, bloque=400_000):
    for ini in range(0, NR, bloque):
        r = np.arange(ini, min(NR, ini + bloque))
        pr = np.ones(len(r)); dist = np.zeros((len(r), 15)); dist[:, 0] = 1.0
        for i in range(N):
            d = (r // POW3[i]) % 3
            pr *= p[i, d]
            h = q[i, d][:, None]
            nuevo = dist * (1 - h)
            nuevo[:, 1:] += dist[:, :-1] * h
            dist = nuevo
        out_p[r] = pr
        out_lam[:, r] = T * dist[:, 10:15].T


def g1(lam):
    """E[1/(1+X)], X~Poisson(lam) = (1-e^-lam)/lam."""
    lam = np.asarray(lam, float)
    return np.where(lam < 1e-9, 1.0, -np.expm1(-lam) / np.maximum(lam, 1e-12))


def g(m, lam):
    """E[1/(m+X)], X~Poisson(lam), vectorizado."""
    m = np.asarray(m, float); lam = np.asarray(lam, float)
    out = np.empty(lam.shape, float)
    small = lam < 40
    x = np.arange(0, 160)
    idx = np.flatnonzero(small)
    for a in range(0, len(idx), 40_000):
        ii = idx[a:a + 40_000]
        out[ii] = (poisson.pmf(x[None, :], lam[ii, None]) / (m[ii, None] + x[None, :])).sum(1)
    big = ~small
    out[big] = 1 / (m[big] + lam[big]) + lam[big] / (m[big] + lam[big]) ** 3
    return out


def _tabla_vecinos():
    t = {}
    for j in range(1, 5):
        combos = np.array(list(itertools.combinations(range(N), j)), dtype=int).reshape(-1, j)
        alts = np.array(list(itertools.product((1, 2), repeat=j)), dtype=int).reshape(-1, j)
        t[j] = (combos, alts)
    return t


_VEC = _tabla_vecinos()


def indice(col) -> int:
    return int(np.dot(np.asarray(col, int), POW3))


def vecinos(col):
    """Devuelve (indices, aciertos) de todos los resultados a distancia de Hamming <= 4 de la columna."""
    c = np.asarray(col, int)
    base = int(np.dot(c, POW3))
    pd_ = np.stack([(((c + a) % 3) - c) * POW3 for a in (1, 2)], axis=1)  # (14, 2)
    idxs, hits = [np.array([base])], [np.array([14])]
    for j in range(1, 5):
        combos, alts = _VEC[j]
        d = pd_[combos[:, None, :], alts[None, :, :] - 1].sum(-1).ravel()
        idxs.append(base + d)
        hits.append(np.full(len(d), 14 - j))
    return np.concatenate(idxs), np.concatenate(hits)


@dataclass
class ModeloEV:
    p: np.ndarray
    q: np.ndarray
    apuestas: float
    bote: float = 0.0
    pleno_p: np.ndarray | None = None   # (16,) prob. del pleno (local 0,1,2,M x visitante 0,1,2,M)
    pleno_q: np.ndarray | None = None   # (16,) % público del pleno
    lam_escala: np.ndarray | None = None  # (5,) factores kappa de calibración para k=10..14 (None = 1)
    recaudacion: float = field(init=False)
    P: np.ndarray = field(init=False, repr=False)
    lam: np.ndarray = field(init=False, repr=False)
    A: dict = field(init=False, repr=False)
    pleno_idx: int | None = field(init=False, default=None)

    def __post_init__(self):
        self.p = np.asarray(self.p, float); self.q = np.asarray(self.q, float)
        self.q = self.q / self.q.sum(1, keepdims=True)
        self.recaudacion = rg.PRECIO_COLUMNA * self.apuestas
        self.P = np.empty(NR); self.lam = np.empty((5, NR))
        if HAY_NUMBA:
            _kernel(self.p, self.q, float(self.apuestas), POW3, self.P, self.lam)
        else:
            _kernel_numpy(self.p, self.q, float(self.apuestas), self.P, self.lam)
        if self.lam_escala is not None:
            self.lam = self.lam * np.asarray(self.lam_escala, float)[:, None]
        self.lam = self.lam.astype(np.float32)
        self.A = {k: (self.P * rg.SHARE[k] * self.recaudacion * g1(self.lam[k - 10])).astype(np.float32)
                  for k in range(10, 15)}
        self.S_E = rg.PORCENTAJE_ESPECIAL * self.recaudacion + self.bote
        if self.pleno_p is not None and self.pleno_q is not None:
            # pleno fijo: el que maximiza p / sqrt(q) (prefiere resultados poco populares)
            pq = self.pleno_q / self.pleno_q.sum()
            self.pleno_idx = int(np.argmax(self.pleno_p / np.sqrt(np.maximum(pq, 1e-4))))
            self.pP = float(self.pleno_p[self.pleno_idx]); self.qP = float(pq[self.pleno_idx])

    # --- EV aproximado por columna (sin dilución entre columnas propias) ---
    def ev_columna(self, col) -> float:
        idx, h = vecinos(col)
        ev = 0.0
        for k in range(10, 15):
            ev += float(self.A[k][idx[h == k]].sum())
        if self.pleno_idx is not None:
            i = indice(col)
            ev += float(self.P[i] * self.pP * self.S_E * g1(self.lam[4, i] * self.qP))
        return ev

    def ev_columnas(self, cols):
        return np.array([self.ev_columna(c) for c in cols])

    # --- EV exacto de un conjunto de columnas (con dilución entre columnas propias) ---
    def ev_exacto(self, cols) -> float:
        claves = []
        for c in cols:
            idx, h = vecinos(c)
            m = h >= 10
            claves.append(idx[m].astype(np.int64) * 16 + h[m])
        uniq, cnt = np.unique(np.concatenate(claves), return_counts=True)
        r, k = uniq // 16, uniq % 16
        total = 0.0
        for kk in range(10, 15):
            s = k == kk
            if not s.any():
                continue
            rr, m = r[s], cnt[s]
            total += float((self.P[rr] * rg.SHARE[kk] * self.recaudacion * m * g(m, self.lam[kk - 10][rr])).sum())
            if kk == 14 and self.pleno_idx is not None:
                total += float((self.P[rr] * self.pP * self.S_E * m * g(m, self.lam[4][rr] * self.qP)).sum())
        return total


# ------------------------------------------------------------------ optimizadores
def _pool(modelo: ModeloEV, n_pool: int, alphas=(0.0, 0.5, 1.0)):
    import cartera
    cols = {}
    for a in alphas:
        w = modelo.p * np.maximum(modelo.q, 1e-6) ** (-a)
        w = w / w.sum(1, keepdims=True)
        for c in cartera.best_additional_columns(w, n_pool // len(alphas), set()):
            cols[c] = None
    return list(cols)


def columnas_max_ev(modelo: ModeloEV, n: int, n_pool: int = 3000):
    pool = _pool(modelo, max(n_pool, 2 * n))
    ev = modelo.ev_columnas(pool)
    orden = np.argsort(ev)[::-1][:n]
    return [pool[i] for i in orden]


def columnas_max_prob(modelo: ModeloEV, n: int):
    import cartera
    return cartera.best_additional_columns(modelo.p, n, set())


def sistema_max_ev(modelo: ModeloEV, max_col: int, n_pool: int = 3000):
    """Sistema 'columna + dobles' que maximiza el EV (aproximación aditiva) y relleno con las mejores columnas extra.

    Devuelve (marcas por partido, lista de columnas)."""
    mejores = columnas_max_ev(modelo, 1, n_pool)[0]
    marcas = [[s] for s in mejores]
    w = modelo.p * np.maximum(modelo.q, 1e-6) ** (-0.5)
    cache: dict = {}

    def ev_sis(m):
        tot = 0.0
        for c in itertools.product(*m):
            if c not in cache:
                cache[c] = modelo.ev_columna(c)
            tot += cache[c]
        return tot

    while 2 ** sum(len(m) == 2 for m in marcas) * 2 <= max_col:
        mejor, mejor_ev = None, -1.0
        for i in range(N):
            if len(marcas[i]) == 2:
                continue
            alt = [s for s in np.argsort(w[i])[::-1] if s != marcas[i][0]][0]
            cand = [list(m) for m in marcas]; cand[i] = [marcas[i][0], int(alt)]
            ev = ev_sis(cand)
            if ev > mejor_ev:
                mejor, mejor_ev = cand, ev
        if mejor is None:
            break
        marcas = mejor
    columnas = list(itertools.product(*marcas))
    extra = max_col - len(columnas)
    if extra > 0:
        pool = [c for c in columnas_max_ev(modelo, extra + len(columnas), n_pool) if c not in set(columnas)]
        columnas += pool[:extra]
    return marcas, columnas
