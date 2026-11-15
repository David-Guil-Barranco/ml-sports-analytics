"""Simulación Monte Carlo de la Champions: fase de liga (8 jornadas), play-off, octavos, cuartos, semifinales y final.

Formato (reglamento 2026/27 y protocolo, sección 2):
- Fase de liga: partidos jugados fijos, pendientes simulados. Clasificación: puntos, diferencia de goles, goles a favor, goles a favor
  fuera, victorias, victorias fuera; el resto de criterios (rivales, disciplina, coeficiente) no son simulables: empate residual al azar y se cuenta.
- 1-8 a octavos; 9-24 al play-off; 25-36 eliminados.
- Play-off a doble partido: cabezas 9-16 en cuatro grupos (9/10, 11/12, 13/14, 15/16) contra no cabezas (23/24, 21/22, 19/20, 17/18);
  sorteo al azar dentro de cada grupo; la vuelta en casa del cabeza.
- Octavos (cuadro reconstruido de 2024/25 y 2025/26, ver cuadro.py): los puestos 1-2 se enfrentan a los ganadores del grupo 15-18, 3-4 al
  grupo 13/14-19/20, 5-6 al grupo 11/12-21/22 y 7-8 al grupo 9/10-23/24 (a cada uno de los dos puestos de la pareja le toca uno de los dos
  ganadores al azar). Cuartos: {1,2} contra {7,8} y {3,4} contra {5,6} con emparejamiento al azar dentro de cada bloque. Semifinales: un
  cruce de cada bloque. Esas reglas son lo que coincide en las dos temporadas con el formato; el emparejamiento exacto dentro de cada bloque difiere
  entre temporadas (se modela como sorteo uniforme).
- Eliminatorias a doble partido: ida y vuelta, suma de goles (sin gol de visitante), prórroga con las tasas de la vuelta divididas entre 3,
  penaltis con probabilidad 0,52 para el club de mayor Elo. Final a partido único en campo neutral.
- La p de cada partido es fija durante la simulación (sin actualizar el Elo dentro de ella). En cuartos y semifinales se sortea qué equipo
  juega la vuelta en casa (el cuadro oficial lo fija, pero no se ha reconstruido).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import config as C
from . import modelo_partido as M

C.preparar_rutas()
from simulador import goles as G  # noqa: E402  (reutilización de Poisson/Dixon-Coles del simulador de ligas, sin modificarlo)

NG = (G.MAXG + 1) ** 2


@dataclass
class Torneo:
    clubes: list                    # claves de los 36 equipos (índice = posición en los arrays)
    elo: np.ndarray                 # Elo efectivo (36,)
    theta: np.ndarray               # ajuste de p(1X2)
    jugados: np.ndarray             # (m, 4): local, visitante, gl, gv
    pendientes: np.ndarray          # (k, 2): local, visitante
    rho: float = 0.0
    p_pend: np.ndarray = None       # (k, 3)
    lam_h: np.ndarray = None        # (36, 36) tasas con el equipo i de local y j de visitante
    lam_a: np.ndarray = None
    cdf: np.ndarray = None          # (36*36, 121)
    cdf_neutral: np.ndarray = None
    lam_h_n: np.ndarray = None
    lam_a_n: np.ndarray = None
    pen: np.ndarray = None          # pen[i, j] = P(i gana los penaltis a j)
    error_lambda: float = 0.0
    n: int = 36


def preparar(clubes: list, elo: np.ndarray, theta: np.ndarray, jugados, pendientes, rho: float | None = None) -> Torneo:
    n = len(clubes)
    rho = M.rho_dc() if rho is None else rho
    elo = np.asarray(elo, float)
    ii, jj = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    d = ((elo[ii] - elo[jj]) / 400.0).ravel()
    p = M.predecir(theta, d, False)
    pn = M.predecir(theta, d, True)
    lh, la, e1 = M.tasas(p, rho)
    lhn, lan, e2 = M.tasas(pn, rho)
    cdf = G.cdf_planas(G.rejillas(lh, la, rho))
    cdfn = G.cdf_planas(G.rejillas(lhn, lan, rho))
    t = Torneo(clubes=list(clubes), elo=elo, theta=theta, jugados=np.asarray(jugados, int).reshape(-1, 4),
               pendientes=np.asarray(pendientes, int).reshape(-1, 2), rho=rho, n=n)
    t.lam_h, t.lam_a = lh.reshape(n, n), la.reshape(n, n)
    t.lam_h_n, t.lam_a_n = lhn.reshape(n, n), lan.reshape(n, n)
    t.cdf, t.cdf_neutral = cdf, cdfn
    t.error_lambda = float(max(e1, e2))
    t.pen = np.where(elo[:, None] >= elo[None, :], C.PENALTIS_MEJOR_ELO, 1 - C.PENALTIS_MEJOR_ELO)
    t.p_pend = p.reshape(n, n, 3)[t.pendientes[:, 0], t.pendientes[:, 1]] if len(t.pendientes) else np.zeros((0, 3))
    return t


# ------------------------------------------------------------------ goles
def _marcadores(cdf_filas: np.ndarray, rng) -> tuple[np.ndarray, np.ndarray]:
    u = rng.random(len(cdf_filas))
    k = np.minimum((cdf_filas < u[:, None]).sum(1), NG - 1)
    return (k // (G.MAXG + 1)).astype(np.int16), (k % (G.MAXG + 1)).astype(np.int16)


def partido(t: Torneo, h: np.ndarray, a: np.ndarray, rng, neutral: bool = False):
    """Marcadores de partidos (h de local, a de visitante), un partido por elemento."""
    return _marcadores((t.cdf_neutral if neutral else t.cdf)[h * t.n + a], rng)


def doble_partido(t: Torneo, s1: np.ndarray, s2: np.ndarray, rng) -> np.ndarray:
    """Eliminatoria: la ida se juega en casa de s2 y la vuelta en casa de s1. Devuelve el ganador de cada eliminatoria."""
    g2a, g1a = partido(t, s2, s1, rng)           # ida: local s2
    g1b, g2b = partido(t, s1, s2, rng)           # vuelta: local s1
    d = (g1a.astype(int) + g1b) - (g2a.astype(int) + g2b)
    gana1 = d > 0
    emp = d == 0
    if emp.any():
        idx = np.where(emp)[0]
        a, b = s1[idx], s2[idx]
        e1 = rng.poisson(t.lam_h[a, b] / 3.0)
        e2 = rng.poisson(t.lam_a[a, b] / 3.0)
        pen = rng.random(len(idx)) < t.pen[a, b]
        gana1[idx] = np.where(e1 > e2, True, np.where(e1 < e2, False, pen))
    return np.where(gana1, s1, s2)


def final_neutral(t: Torneo, s1: np.ndarray, s2: np.ndarray, rng) -> np.ndarray:
    g1, g2 = partido(t, s1, s2, rng, neutral=True)
    gana1 = g1 > g2
    emp = g1 == g2
    if emp.any():
        idx = np.where(emp)[0]
        a, b = s1[idx], s2[idx]
        e1 = rng.poisson(t.lam_h_n[a, b] / 3.0)
        e2 = rng.poisson(t.lam_a_n[a, b] / 3.0)
        pen = rng.random(len(idx)) < t.pen[a, b]
        gana1[idx] = np.where(e1 > e2, True, np.where(e1 < e2, False, pen))
    return np.where(gana1, s1, s2)


# ------------------------------------------------------------------ fase de liga
def simular_liga(t: Torneo, n_sims: int, rng):
    """Clasificaciones de n_sims fases de liga. Devuelve dict con orden (n_sims, 36), puntos, y recuento de empates residuales."""
    n = t.n
    k = len(t.pendientes)
    m = len(t.jugados)
    gh = np.empty((n_sims, m + k), np.int16)
    ga = np.empty((n_sims, m + k), np.int16)
    H = np.concatenate([t.jugados[:, 0], t.pendientes[:, 0]]) if m + k else np.zeros(0, int)
    A = np.concatenate([t.jugados[:, 1], t.pendientes[:, 1]]) if m + k else np.zeros(0, int)
    if m:
        gh[:, :m] = t.jugados[:, 2]
        ga[:, :m] = t.jugados[:, 3]
    if k:
        cdf = t.cdf[t.pendientes[:, 0] * n + t.pendientes[:, 1]]
        sh, sa = G.muestrear(cdf, n_sims, rng)
        gh[:, m:], ga[:, m:] = sh, sa
    Hm = np.zeros((m + k, n))
    Am = np.zeros((m + k, n))
    Hm[np.arange(m + k), H] = 1
    Am[np.arange(m + k), A] = 1
    gh_f, ga_f = gh.astype(float), ga.astype(float)
    ph = 3.0 * (gh > ga) + (gh == ga)
    pa = 3.0 * (ga > gh) + (gh == ga)
    pts = ph @ Hm + pa @ Am
    gf = gh_f @ Hm + ga_f @ Am
    gc = ga_f @ Hm + gh_f @ Am
    gfa = ga_f @ Am
    w = (gh > ga).astype(float) @ Hm + (ga > gh).astype(float) @ Am
    wa = (ga > gh).astype(float) @ Am
    dg = gf - gc
    clave = ((((pts.astype(np.int64) * 256 + (dg.astype(np.int64) + 128)) * 256 + gf.astype(np.int64)) * 256
              + gfa.astype(np.int64)) * 64 + w.astype(np.int64)) * 64 + wa.astype(np.int64)
    azar = rng.integers(0, 65536, size=clave.shape)
    orden = np.argsort(-(clave * 65536 + azar), axis=1, kind="stable")
    ordenada = np.take_along_axis(clave, orden, axis=1)
    iguales = ordenada[:, 1:] == ordenada[:, :-1]
    return {"orden": orden, "puntos": pts, "dg": dg, "gf": gf,
            "empates_pares": int(iguales.sum()), "sims_con_empate": int(iguales.any(axis=1).sum()),
            "empates_frontera_8_9": int(iguales[:, 7].sum()), "empates_frontera_24_25": int(iguales[:, 23].sum())}


# ------------------------------------------------------------------ eliminatorias
GRUPOS_PO = [(8, 9, 22, 23), (10, 11, 20, 21), (12, 13, 18, 19), (14, 15, 16, 17)]   # índices de `orden`: cabeza1, cabeza2, no cabeza1, no cabeza2
GRUPO_DE_BANDA = (3, 2, 1, 0)   # puestos 1-2 -> grupo 3 (15-18); 3-4 -> grupo 2; 5-6 -> grupo 1; 7-8 -> grupo 0 (9/10-23/24)


def simular_rondas(t: Torneo, orden: np.ndarray, rng, fijos: dict | None = None) -> dict:
    """Play-off y eliminatorias a partir de la clasificación `orden` (n_sims, 36). `fijos` (opcional) fija rondas ya sorteadas:
    - 'po': {equipo cabeza: equipo no cabeza} (8 cruces del play-off; el resto se simula),
    - 'r16': {puesto 0..7: rival} (octavos ya sorteados; el play-off ya está jugado),
    - 'qf': lista de 4 pares (a, b) de equipos y, opcional, 'sf': lista de 2 pares de índices de cuartos [(0, 2), (1, 3)],
    - 'sf_equipos': lista de 2 pares de equipos (semifinales ya sorteadas),
    - 'final': (a, b).
    Cada equipo se identifica por índice 0..35. Devuelve las probabilidades por equipo (36,) de alcanzar cada ronda."""
    fijos = fijos or {}
    n_sims = orden.shape[0]
    n = t.n
    cnt = {k: np.zeros(n) for k in ("octavos", "playoff", "elim_liga", "elim_playoff", "cuartos", "semis", "final", "campeon")}

    def contar(clave, equipos):
        cnt[clave] += np.bincount(np.asarray(equipos).ravel(), minlength=n)

    def fijo(e):
        return np.full(n_sims, int(e))

    def parejas_aleatorias(a, b):
        coin = rng.random(n_sims) < 0.5          # quién juega la vuelta en casa (el cuadro oficial no está reconstruido)
        return doble_partido(t, np.where(coin, a, b), np.where(coin, b, a), rng)

    contar("octavos", orden[:, :8])
    contar("playoff", orden[:, 8:24])
    contar("elim_liga", orden[:, 24:])
    seeds = [orden[:, s] for s in range(8)]

    if "final" in fijos:
        fin = [fijo(fijos["final"][0]), fijo(fijos["final"][1])]
        for w in fin:
            contar("final", w)
    else:
        if "sf_equipos" in fijos:
            pares_sf = [(fijo(a), fijo(b)) for a, b in fijos["sf_equipos"]]
            for a, b in pares_sf:
                contar("semis", a)
                contar("semis", b)
        else:
            if "qf" in fijos:
                pares_qf = [(fijo(a), fijo(b)) for a, b in fijos["qf"]]
                for a, b in pares_qf:
                    contar("cuartos", a)
                    contar("cuartos", b)
            else:
                if "r16" in fijos:                      # play-off jugado: los rivales de los puestos 1-8 son conocidos
                    rivales = [fijo(fijos["r16"][s]) for s in range(8)]
                    for r in rivales:
                        contar("octavos", r)
                    part = orden[:, 8:24]
                    cnt["elim_playoff"] += np.bincount(part.ravel(), minlength=n)
                    for r in rivales:
                        cnt["elim_playoff"] -= np.bincount(r, minlength=n)
                else:
                    lut = None
                    if "po" in fijos:
                        lut = -np.ones(n, int)
                        for cabeza, rival in fijos["po"].items():
                            lut[cabeza] = rival
                    ganadores = []
                    for c1, c2, u1, u2 in GRUPOS_PO:
                        a, b, u, v = orden[:, c1], orden[:, c2], orden[:, u1], orden[:, u2]
                        if lut is not None:
                            rival_a, rival_b = lut[a], lut[b]
                        else:
                            sw = rng.random(n_sims) < 0.5
                            rival_a, rival_b = np.where(sw, v, u), np.where(sw, u, v)
                        ganadores.append((doble_partido(t, a, rival_a, rng), doble_partido(t, b, rival_b, rng)))
                    cnt["elim_playoff"] += np.bincount(orden[:, 8:24].ravel(), minlength=n)
                    for g0, g1 in ganadores:
                        for w in (g0, g1):
                            cnt["elim_playoff"] -= np.bincount(w, minlength=n)
                            contar("octavos", w)
                    rivales = [None] * 8
                    for banda in range(4):
                        g0, g1 = ganadores[GRUPO_DE_BANDA[banda]]
                        sw = rng.random(n_sims) < 0.5
                        rivales[2 * banda], rivales[2 * banda + 1] = np.where(sw, g1, g0), np.where(sw, g0, g1)
                w16 = [doble_partido(t, seeds[s], rivales[s], rng) for s in range(8)]
                for w in w16:
                    contar("cuartos", w)
                # bloque A = puestos {1,2} x {7,8}, bloque B = {3,4} x {5,6}; emparejamiento al azar dentro de cada bloque
                swA = rng.random(n_sims) < 0.5
                swB = rng.random(n_sims) < 0.5
                pares_qf = [(w16[0], np.where(swA, w16[7], w16[6])), (w16[1], np.where(swA, w16[6], w16[7])),
                            (w16[2], np.where(swB, w16[5], w16[4])), (w16[3], np.where(swB, w16[4], w16[5]))]
            ganaq = [parejas_aleatorias(a, b) for a, b in pares_qf]
            for w in ganaq:
                contar("semis", w)
            if "sf" in fijos:
                pares_sf = [(ganaq[i], ganaq[j]) for i, j in fijos["sf"]]
            else:                                      # cada semifinal enfrenta a un ganador del bloque A con uno del B
                swS = rng.random(n_sims) < 0.5
                pares_sf = [(ganaq[0], np.where(swS, ganaq[3], ganaq[2])), (ganaq[1], np.where(swS, ganaq[2], ganaq[3]))]
        fin = [parejas_aleatorias(a, b) for a, b in pares_sf]
        for w in fin:
            contar("final", w)
    campeon = final_neutral(t, fin[0], fin[1], rng)
    contar("campeon", campeon)
    return cnt


def simular(t: Torneo, n_sims: int, semilla: int, orden_fija: np.ndarray | None = None, fijos: dict | None = None) -> dict:
    """Simulación completa. `orden_fija`: clasificación final conocida (índices de equipo de 1.º a 36.º) para cortes posteriores a la fase de liga."""
    rng = np.random.default_rng(semilla)
    n = t.n
    if orden_fija is None:
        liga = simular_liga(t, n_sims, rng)
        orden = liga["orden"]
    else:
        orden = np.tile(np.asarray(orden_fija, int), (n_sims, 1))
        liga = {"puntos": None, "dg": None, "empates_pares": 0, "sims_con_empate": 0, "empates_frontera_8_9": 0, "empates_frontera_24_25": 0}
    cnt = simular_rondas(t, orden, rng, fijos)
    pos = np.zeros((n, n))
    for p in range(n):
        pos[:, p] = np.bincount(orden[:, p], minlength=n)
    res = {"n_sims": n_sims, "posiciones": pos / n_sims, **{k: v / n_sims for k, v in cnt.items()}}
    if liga.get("puntos") is not None:
        res["puntos_esperados"] = liga["puntos"].mean(0)
        res["dg_esperada"] = liga["dg"].mean(0)
    for k in ("empates_pares", "sims_con_empate", "empates_frontera_8_9", "empates_frontera_24_25"):
        res[k] = liga[k]
    return res
