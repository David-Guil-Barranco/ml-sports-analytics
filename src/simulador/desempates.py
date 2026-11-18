"""Clasificación con los desempates de LaLiga (Primera y Segunda).

Empate a puntos: 1) mini-liga entre los empatados (puntos y, luego, diferencia de goles en esos partidos),
2) diferencia de goles general, 3) goles a favor generales. Lo que siga empatado se rompe al azar y se cuenta.
`recursivo=False` (por defecto, el literal del protocolo): los criterios se aplican una sola vez a todo el grupo
(equivale a ordenar por la clave (pts_mini, dg_mini, dg_general, gf_general)). `recursivo=True`: si la mini-liga
separa solo a una parte del grupo, la regla vuelve a empezar entre los que siguen empatados.
"""
from __future__ import annotations

import numpy as np


def _clave_mini(T, gh, ga, mid):
    g = len(T)
    Ta = np.asarray(T)
    ia, ib = np.where(~np.eye(g, dtype=bool))
    k = mid[Ta[ia], Ta[ib]]
    ok = k >= 0
    ia, ib, k = ia[ok], ib[ok], k[ok]
    h, a = gh[k].astype(int), ga[k].astype(int)
    pa = 3 * (h > a) + (h == a)
    pb = 3 * (a > h) + (h == a)
    mp = np.bincount(ia, pa, g) + np.bincount(ib, pb, g)
    mdg = np.bincount(ia, h - a, g) + np.bincount(ib, a - h, g)
    return mp.astype(int), mdg.astype(int)


def ordenar_grupo(T, gh, ga, mid, dg, gf, rng, recursivo=False):
    """Ordena el grupo T (equipos con los mismos puntos), de mejor a peor.

    gh, ga: goles de local y visitante de TODOS los partidos de la temporada para esta simulación.
    Devuelve (lista ordenada, n_empates_residuales_al_azar).
    """
    T = list(T)
    if len(T) == 1:
        return T, 0
    mp, mdg = _clave_mini(T, gh, ga, mid)
    claves = [(int(mp[i]), int(mdg[i])) for i in range(len(T))]
    orden = sorted(range(len(T)), key=lambda i: claves[i], reverse=True)
    out, azar = [], 0
    i = 0
    while i < len(orden):
        j = i
        while j + 1 < len(orden) and claves[orden[j + 1]] == claves[orden[i]]:
            j += 1
        sub = [T[o] for o in orden[i:j + 1]]
        if len(sub) == 1:
            out += sub
        elif recursivo and len(sub) < len(T):
            r, z = ordenar_grupo(sub, gh, ga, mid, dg, gf, rng, True)
            out += r
            azar += z
        else:
            ks = {t: (int(dg[t]), int(gf[t])) for t in sub}
            for key in sorted(set(ks.values()), reverse=True):
                emp = [t for t in sub if ks[t] == key]
                if len(emp) > 1:
                    azar += 1
                    emp = [emp[x] for x in rng.permutation(len(emp))]
                out += emp
        i = j + 1
    return out, azar


def _mini_liga_completa(T, mid) -> bool:
    """True si todos los pares del grupo han jugado ida y vuelta (condición de LaLiga para usar la mini-liga)."""
    return all(mid[a, b] >= 0 for a in T for b in T if a != b)


def ordenar_una(pts, gf, gc, gh, ga, mid, rng, recursivo=False, exigir_ida_vuelta=False):
    """Clasificación completa de una simulación: lista de equipos de 1.º a último y nº de empates al azar.

    `exigir_ida_vuelta=True` (clasificación a mitad de temporada): si en un grupo empatado falta algún partido
    entre sus miembros, no se usa la mini-liga y se pasa a la diferencia de goles general."""
    n = len(pts)
    dg = np.asarray(gf) - np.asarray(gc)
    base = sorted(range(n), key=lambda t: -int(pts[t]))
    out, azar, i = [], 0, 0
    while i < n:
        j = i
        while j + 1 < n and pts[base[j + 1]] == pts[base[i]]:
            j += 1
        grupo = base[i:j + 1]
        m = mid
        if exigir_ida_vuelta and len(grupo) > 1 and not _mini_liga_completa(grupo, mid):
            m = -np.ones_like(mid)
        r, z = ordenar_grupo(grupo, gh, ga, m, dg, gf, rng, recursivo)
        out += r
        azar += z
        i = j + 1
    return out, azar


def tabla_de_partidos(n, H, A, GH, GA):
    """Puntos, goles a favor y en contra por equipo para un conjunto de partidos (H, A índices; GH, GA goles)."""
    H, A, GH, GA = map(np.asarray, (H, A, GH, GA))
    ph = 3 * (GH > GA) + (GH == GA)
    pa = 3 * (GA > GH) + (GH == GA)
    pts = np.bincount(H, ph, n) + np.bincount(A, pa, n)
    gf = np.bincount(H, GH, n) + np.bincount(A, GA, n)
    gc = np.bincount(H, GA, n) + np.bincount(A, GH, n)
    return pts.astype(int), gf.astype(int), gc.astype(int)


def matriz_partidos(n, H, A):
    """mid[i, j] = índice del partido con i de local y j de visitante (-1 si no existe)."""
    mid = -np.ones((n, n), int)
    for k, (h, a) in enumerate(zip(H, A)):
        mid[h, a] = k
    return mid
