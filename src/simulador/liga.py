"""Núcleo del simulador: una liga (equipos, partidos jugados y pendientes con su p) y su simulación Monte Carlo."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import desempates as dsp
from . import goles
from .config import N_EQUIPOS, ZONAS, RHO_JSON


def rho_division(division: str) -> float:
    return float(json.loads(RHO_JSON.read_text(encoding="utf-8"))["rho"][division])


@dataclass
class Liga:
    division: str
    equipos: list
    jug: pd.DataFrame            # local_id, visitante_id, gl, gv (jugados)
    pend: pd.DataFrame           # local_id, visitante_id, p1, pX, p2, fuente (+ jornada, fecha opcionales)
    rho: float
    pares_p: pd.DataFrame | None = None   # SP2: p(1X2) de v2 de todos los pares ordenados (local_id, visitante_id, p1, pX, p2)
    idx: dict = field(init=False)
    H: np.ndarray = field(init=False)
    A: np.ndarray = field(init=False)
    mid: np.ndarray = field(init=False)
    cdf_pend: np.ndarray = field(init=False)
    lam_pend: np.ndarray = field(init=False)
    error_lambda: float = field(init=False)

    def __post_init__(self):
        self.n = len(self.equipos)
        self.idx = {e: i for i, e in enumerate(self.equipos)}
        self.jug = self.jug.reset_index(drop=True)
        self.pend = self.pend.reset_index(drop=True)
        if self.pend.empty:
            self.pend = pd.DataFrame({c: pd.Series(dtype=object) for c in ("local_id", "visitante_id", "p1", "pX", "p2", "fuente", "jornada", "fecha")})
        hj = self.jug.local_id.map(self.idx).to_numpy(int)
        aj = self.jug.visitante_id.map(self.idx).to_numpy(int)
        hp = self.pend.local_id.map(self.idx).to_numpy(int)
        ap = self.pend.visitante_id.map(self.idx).to_numpy(int)
        self.Hj, self.Aj, self.Hp, self.Ap = hj, aj, hp, ap
        self.H = np.concatenate([hj, hp])
        self.A = np.concatenate([aj, ap])
        self.mid = dsp.matriz_partidos(self.n, self.H, self.A)
        lh, la, err = goles.calibrar_lambdas(self.pend[["p1", "pX", "p2"]].to_numpy(float), self.rho)
        self.lam_pend = np.stack([lh, la], 1)
        self.error_lambda = err
        self.cdf_pend = goles.cdf_planas(goles.rejillas(lh, la, self.rho))
        self.cdf_pares = None
        if self.pares_p is not None and len(self.pares_p):
            pp = self.pares_p
            lh2, la2, err2 = goles.calibrar_lambdas(pp[["p1", "pX", "p2"]].to_numpy(float), self.rho)
            c = goles.cdf_planas(goles.rejillas(lh2, la2, self.rho))
            self.cdf_pares = np.zeros((self.n, self.n, c.shape[1]))
            self.lam_pares = np.zeros((self.n, self.n, 2))
            ih = pp.local_id.map(self.idx).to_numpy(int)
            ia = pp.visitante_id.map(self.idx).to_numpy(int)
            self.cdf_pares[ih, ia] = c
            self.lam_pares[ih, ia] = np.stack([lh2, la2], 1)
            self.error_lambda = max(self.error_lambda, err2)

    # ---- clasificación actual
    def tabla_actual(self, rng=None):
        rng = rng or np.random.default_rng(0)
        pts, gf, gc = dsp.tabla_de_partidos(self.n, self.Hj, self.Aj, self.jug.gl.to_numpy(int), self.jug.gv.to_numpy(int))
        GH = self.jug.gl.to_numpy(int)
        GA = self.jug.gv.to_numpy(int)
        mid = dsp.matriz_partidos(self.n, self.Hj, self.Aj)
        orden, azar = dsp.ordenar_una(pts, gf, gc, GH, GA, mid, rng, exigir_ida_vuelta=True)
        pj = np.bincount(self.Hj, minlength=self.n) + np.bincount(self.Aj, minlength=self.n)
        return {"orden": orden, "pts": pts, "gf": gf, "gc": gc, "pj": pj, "azar": azar}

    # ---- simulación
    def simular(self, n_sims: int, seed: int, recursivo: bool = False) -> "Resultado":
        rng = np.random.default_rng(seed)
        n, M = self.n, len(self.pend)
        if M:
            ghp, gap = goles.muestrear(self.cdf_pend, n_sims, rng)
        else:
            ghp = gap = np.zeros((n_sims, 0), np.int16)
        gj = self.jug.gl.to_numpy(np.int16)
        aj = self.jug.gv.to_numpy(np.int16)
        GH = np.concatenate([np.broadcast_to(gj, (n_sims, len(gj))), ghp], 1)
        GA = np.concatenate([np.broadcast_to(aj, (n_sims, len(aj))), gap], 1)
        Oh = np.zeros((len(self.H), n), np.float32)
        Oa = np.zeros((len(self.H), n), np.float32)
        Oh[np.arange(len(self.H)), self.H] = 1
        Oa[np.arange(len(self.H)), self.A] = 1
        ph = (3 * (GH > GA) + (GH == GA)).astype(np.float32)
        pa = (3 * (GA > GH) + (GH == GA)).astype(np.float32)
        pts = np.rint(ph @ Oh + pa @ Oa).astype(np.int32)
        gf = np.rint(GH.astype(np.float32) @ Oh + GA.astype(np.float32) @ Oa).astype(np.int32)
        gc = np.rint(GA.astype(np.float32) @ Oh + GH.astype(np.float32) @ Oa).astype(np.int32)
        orden = np.argsort(-pts, axis=1, kind="stable")
        sp = np.take_along_axis(pts, orden, 1)
        hay_empate = (sp[:, 1:] == sp[:, :-1]).any(1)
        azar_total = 0
        for s in np.where(hay_empate)[0]:
            o, z = dsp.ordenar_una(pts[s], gf[s], gc[s], GH[s], GA[s], self.mid, rng, recursivo)
            orden[s] = o
            azar_total += z
        pos = np.empty_like(orden)
        np.put_along_axis(pos, orden, np.arange(n)[None, :].repeat(n_sims, 0), 1)   # pos[s, equipo] = puesto - 1
        res = Resultado(self, n_sims, seed, orden, pos, pts, ghp, gap, azar_total, int(hay_empate.sum()))
        if self.division == "SP2" and self.cdf_pares is not None:
            res.playoff = self._playoff(orden, rng)
        return res

    # ---- playoff de ascenso de Segunda (reglamento: docs/simulador/validacion_simulador.md, apartado del playoff)
    def _jugar(self, loc: np.ndarray, vis: np.ndarray, rng):
        c = self.cdf_pares[loc, vis]
        u = rng.random(len(loc))
        idx = np.minimum((c <= u[:, None]).sum(1), c.shape[1] - 1)
        return idx // (goles.MAXG + 1), idx % (goles.MAXG + 1)

    def _eliminatoria(self, mejor: np.ndarray, peor: np.ndarray, rng) -> np.ndarray:
        """Ida en casa del peor clasificado, vuelta en casa del mejor; goles fuera sin valor doble; empate -> prórroga
        de 30' (se simula con las tasas del partido de vuelta / 3); si persiste, pasa el mejor clasificado. Sin penaltis."""
        g1l, g1v = self._jugar(peor, mejor, rng)
        g2l, g2v = self._jugar(mejor, peor, rng)
        tm, tp = g1v + g2l, g1l + g2v
        emp = tm == tp
        lm = self.lam_pares[mejor, peor, 0] / 3
        lp = self.lam_pares[mejor, peor, 1] / 3
        tm = tm + np.where(emp, rng.poisson(lm), 0)
        tp = tp + np.where(emp, rng.poisson(lp), 0)
        return np.where(tm >= tp, mejor, peor)

    def _playoff(self, orden: np.ndarray, rng) -> np.ndarray:
        """Devuelve (n_sims, n) bool: el equipo asciende por el playoff."""
        t3, t4, t5, t6 = orden[:, 2], orden[:, 3], orden[:, 4], orden[:, 5]
        g1 = self._eliminatoria(t3, t6, rng)
        g2 = self._eliminatoria(t4, t5, rng)
        pos_de = np.empty((len(orden), self.n), int)
        np.put_along_axis(pos_de, orden, np.arange(self.n)[None, :].repeat(len(orden), 0), 1)
        p1 = pos_de[np.arange(len(orden)), g1]
        p2 = pos_de[np.arange(len(orden)), g2]
        mejor = np.where(p1 < p2, g1, g2)
        peor = np.where(p1 < p2, g2, g1)
        campeon = self._eliminatoria(mejor, peor, rng)
        out = np.zeros((len(orden), self.n), bool)
        out[np.arange(len(orden)), campeon] = True
        return out


@dataclass
class Resultado:
    liga: Liga
    n_sims: int
    semilla: int
    orden: np.ndarray
    pos: np.ndarray
    pts: np.ndarray
    ghp: np.ndarray
    gap: np.ndarray
    empates_azar: int
    sims_con_empate: int
    playoff: np.ndarray | None = None

    def posiciones(self) -> np.ndarray:
        """(n_equipos, n_puestos): fracción de simulaciones con cada puesto final."""
        n = self.liga.n
        M = np.zeros((n, n))
        for e in range(n):
            M[e] = np.bincount(self.pos[:, e], minlength=n) / self.n_sims
        return M

    def prob_zona(self, desde: int, hasta: int) -> np.ndarray:
        return ((self.pos >= desde - 1) & (self.pos <= hasta - 1)).mean(0)

    def puntos_esperados(self) -> np.ndarray:
        return self.pts.mean(0)

    def p_ascenso_playoff(self) -> np.ndarray | None:
        return None if self.playoff is None else self.playoff.mean(0)

    def partidos_clave(self, top: int = 25, min_n: int = 300) -> pd.DataFrame:
        """Para cada partido pendiente, la combinación (equipo, zona) cuya probabilidad más cambia según el resultado
        del partido (máx. - mín. de P(zona | 1), P(zona | X), P(zona | 2), en puntos porcentuales)."""
        L = self.liga
        M = len(L.pend)
        if not M:
            return pd.DataFrame()
        signo = np.where(self.ghp > self.gap, 0, np.where(self.ghp == self.gap, 1, 2))
        O = [(signo == k).astype(np.float32) for k in range(3)]
        cuenta = np.stack([o.sum(0) for o in O], 1)                 # (M, 3)
        mejor = np.full(M, -1.0)
        info = [None] * M
        for zid, etq, d, h, _ in ZONAS[L.division]:
            I = ((self.pos >= d - 1) & (self.pos <= h - 1)).astype(np.float32)   # (sims, n)
            Pk = np.stack([(o.T @ I) / np.maximum(o.sum(0), 1)[:, None] for o in O], 0)   # (3, M, n)
            valido = (cuenta >= min_n).all(1)
            swing = Pk.max(0) - Pk.min(0)                            # (M, n)
            swing[~valido] = -1
            e = swing.argmax(1)
            sw = swing[np.arange(M), e]
            for j in np.where(sw > mejor)[0]:
                mejor[j] = sw[j]
                info[j] = (L.equipos[e[j]], etq, Pk[0, j, e[j]], Pk[1, j, e[j]], Pk[2, j, e[j]])
        filas = []
        for j in range(M):
            if info[j] is None:
                continue
            r = L.pend.iloc[j]
            filas.append({"jornada": r.get("jornada"), "fecha": r.get("fecha"), "local": r.local_id, "visitante": r.visitante_id,
                          "equipo_afectado": info[j][0], "zona": info[j][1], "P_si_gana_local": info[j][2],
                          "P_si_empate": info[j][3], "P_si_gana_visitante": info[j][4], "oscilacion_pp": 100 * mejor[j]})
        return pd.DataFrame(filas).sort_values("oscilacion_pp", ascending=False).head(top).reset_index(drop=True)


def validar_division(division: str, n_equipos: int) -> None:
    if n_equipos != N_EQUIPOS[division]:
        raise ValueError(f"{division}: se esperaban {N_EQUIPOS[division]} equipos y hay {n_equipos}.")
