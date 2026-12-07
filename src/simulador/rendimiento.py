"""Puntos reales frente a los que esperaba el modelo v2 antes de cada partido de la temporada en curso.

Para cada bloque de partidos (martes-jueves o viernes-lunes) se predice con v2 usando solo lo jugado antes de ese bloque.
La probabilidad de un partido ya jugado no cambia: se guarda en CACHE y solo se calculan los que faltan.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import probabilidades as pr
from .config import ROOT, TEMPORADA

# en la carpeta que ya escribe GitHub (la tarea diaria la guarda con las simulaciones por jornada)
CACHE = ROOT / "data/simulador/jornadas_2026_27/p_prepartido.csv"
CLAVES = ["division", "local_id", "visitante_id"]


def inicio_bloque(fecha) -> pd.Timestamp:
    """Martes (para martes-jueves) o viernes (para viernes-lunes) en que empieza el bloque de ese día."""
    t = pd.Timestamp(fecha).normalize()
    return t - pd.Timedelta(days={1: 0, 2: 1, 3: 2, 4: 0, 5: 1, 6: 2, 0: 3}[t.weekday()])


def calcular(divs: dict, cache: Path = CACHE, guardar: bool = False) -> pd.DataFrame:
    """divs: {codigo: (liga, resultado)}. Devuelve una fila por partido jugado con division, local_id, visitante_id, gl, gv, p1, pX, p2."""
    partidos, hist = [], None
    for cod, (liga, _) in divs.items():
        jug = liga.jug_info
        if not len(jug):
            continue
        h = pr.historico_modelo(jug, cod, TEMPORADA)
        hist = h if hist is None else pd.concat([hist[~((hist.season == TEMPORADA) & (hist.division == cod))],
                                                 h[(h.season == TEMPORADA) & (h.division == cod)]], ignore_index=True)
        partidos.append(jug[["fecha", "local_id", "visitante_id", "gl", "gv"]].assign(division=cod))
    if not partidos:
        return pd.DataFrame(columns=["division", "local_id", "visitante_id", "gl", "gv", "p1", "pX", "p2"])
    todo = pd.concat(partidos, ignore_index=True)
    todo["bloque"] = todo.fecha.map(inicio_bloque)
    hist = hist.sort_values("kickoff").reset_index(drop=True)
    previas = pd.read_csv(cache) if Path(cache).exists() else pd.DataFrame(columns=CLAVES + ["p1", "pX", "p2"])
    todo = todo.merge(previas, on=CLAVES, how="left")
    for corte, g in todo[todo.p1.isna()].groupby("bloque"):
        p = pr.p_v2(hist, g[CLAVES].reset_index(drop=True), TEMPORADA, corte)
        todo.loc[g.index, ["p1", "pX", "p2"]] = p[["p1", "pX", "p2"]].to_numpy()
    todo[["p1", "pX", "p2"]] = todo[["p1", "pX", "p2"]].astype(float)
    if guardar and len(todo) != len(previas):
        Path(cache).parent.mkdir(parents=True, exist_ok=True)
        todo[CLAVES + ["p1", "pX", "p2"]].round(6).to_csv(cache, index=False, lineterminator=chr(10))
    return todo


def por_equipo(df: pd.DataFrame) -> dict:
    """equipo -> (partidos, puntos reales, puntos esperados)."""
    out: dict = {}
    for r in df.itertuples(index=False):
        for eq, reales, esperados in ((r.local_id, 3 if r.gl > r.gv else int(r.gl == r.gv), 3 * r.p1 + r.pX),
                                      (r.visitante_id, 3 if r.gv > r.gl else int(r.gl == r.gv), 3 * r.p2 + r.pX)):
            n, a, b = out.get(eq, (0, 0, 0.0))
            out[eq] = (n + 1, a + reales, b + float(esperados))
    return out
