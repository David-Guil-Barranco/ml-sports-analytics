"""Cálculos de proyección para el Excel: rango de puntos, cortes, trayectoria futura y puntos según las cuotas y las ocasiones.

Solo presentación: sale de las simulaciones ya hechas (liga.py) y del CSV de Football-Data de la temporada; no cambia ninguna probabilidad.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .config import ROOT, TEMPORADA

CUANTILES = (5, 25, 75, 95)      # 90 % central = 5-95; 50 % central = 25-75
MAX_PJ = 42                      # partidos de la división más larga (Segunda)


def cuantiles(pts: np.ndarray) -> np.ndarray:
    """(4, n_equipos): percentiles 5, 25, 75 y 95 de los puntos finales, en puntos enteros que ocurren en las simulaciones."""
    return np.percentile(pts, CUANTILES, axis=0, method="nearest").astype(int)


def cortes(pts: np.ndarray, puestos: list[int]) -> dict:
    """puesto -> (media, percentil 5, percentil 95) de los puntos del último que entra en ese puesto."""
    orden = -np.sort(-pts, axis=1)
    out = {}
    for p in puestos:
        v = orden[:, p - 1]
        a, b = np.percentile(v, (5, 95), method="nearest")
        out[p] = (float(v.mean()), int(a), int(b))
    return out


def trayectoria(liga, res) -> dict:
    """equipo -> lista por partidos jugados 0..N de (real | None, media, p5, p25, p75, p95). Hasta hoy, todo vale el dato real."""
    from .extras import _jugados
    jug = _jugados(liga).copy()
    jug["_f"] = pd.to_datetime(jug.fecha, errors="coerce")
    jug = jug.sort_values("_f", kind="stable")
    pend = liga.pend
    # los aplazados cuentan el día que se juegan; sin fecha, al final por jornada
    fecha = pd.to_datetime(pend["fecha"], errors="coerce").fillna(pd.Timestamp.max) if len(pend) else pd.Series(dtype="datetime64[ns]")
    jornada = pd.to_numeric(pend["jornada"], errors="coerce").fillna(99) if len(pend) else pd.Series(dtype=float)
    orden = np.lexsort((jornada.to_numpy(), fecha.to_numpy())) if len(pend) else np.array([], int)
    out = {}
    for e, clave in enumerate(liga.equipos):
        filas, tot = [(0, 0, 0, 0, 0, 0)], 0
        for r in jug[(jug.local_id == clave) | (jug.visitante_id == clave)].itertuples():
            d = (r.gl - r.gv) * (1 if r.local_id == clave else -1)
            tot += 3 if d > 0 else int(d == 0)
            filas.append((tot,) * 6)
        acum = np.full(res.n_sims, tot)
        for m in orden:
            if e not in (liga.Hp[m], liga.Ap[m]):
                continue
            d = (res.ghp[:, m].astype(int) - res.gap[:, m]) * (1 if liga.Hp[m] == e else -1)
            acum = acum + np.where(d > 0, 3, (d == 0).astype(int))
            filas.append((None, float(acum.mean()), *(int(x) for x in np.percentile(acum, CUANTILES, method="nearest"))))
        out[clave] = filas
    return out


# ------------------------------------------------------------------ cuotas y ocasiones de los partidos ya jugados
def _signo_poisson(a: float, b: float, maxg: int = 12) -> tuple[float, float, float]:
    """P(1), P(X), P(2) con goles independientes de Poisson de medias a y b."""
    k = np.arange(maxg + 1)
    fac = np.array([math.factorial(i) for i in k], float)
    m = np.outer(np.exp(-a) * a ** k / fac, np.exp(-b) * b ** k / fac)
    m /= m.sum()
    return float(np.tril(m, -1).sum()), float(np.trace(m)), float(np.triu(m, 1).sum())


def leer_partidos(cod: str, ruta=None) -> pd.DataFrame:
    """Una fila por partido con q1,qX,q2 (cuota media de cierre sin margen) y o1,oX,o2 (las que pedían los goles esperados)."""
    cols = ["local_id", "visitante_id", "q1", "qX", "q2", "o1", "oX", "o2"]
    ruta = ruta or ROOT / f"data/laliga/{cod}_{TEMPORADA}_football-data.csv"
    if not ruta.exists():
        return pd.DataFrame(columns=cols)
    x = pd.read_csv(ruta, encoding="utf-8-sig")
    x = x[x.FTR.notna()].reset_index(drop=True)
    out = pd.DataFrame({"local_id": x.HomeTeam, "visitante_id": x.AwayTeam})
    cuota = pd.DataFrame({k: x.get(f"AvgC{k}", pd.Series(np.nan, x.index)).fillna(x.get(f"Avg{k}", pd.Series(np.nan, x.index))) for k in "HDA"})
    q = 1 / cuota.to_numpy(float)
    out[["q1", "qX", "q2"]] = q / q.sum(1, keepdims=True)
    if {"HxG", "AxG"} <= set(x.columns):
        out[["o1", "oX", "o2"]] = [_signo_poisson(a, b) if pd.notna(a) and pd.notna(b) else (np.nan,) * 3 for a, b in zip(x.HxG, x.AxG)]
    else:
        out[["o1", "oX", "o2"]] = np.nan
    return out[cols]


def distribucion(probs) -> np.ndarray:
    """Distribución exacta de los puntos de una serie de partidos independientes: probs = [(ganar, empatar, perder), ...]."""
    d = np.array([1.0])
    for g, e, p in probs:
        d = np.convolve(d, [p, e, 0.0, g])
    return d


def segun_cuotas_y_ocasiones(liga, partidos: pd.DataFrame) -> dict:
    """equipo -> dict(cuotas, ocasiones, p_mas, p_menos). None si falta el dato de algún partido jugado.

    p_mas: probabilidad, según las cuotas, de sumar los puntos reales o más; p_menos: esos o menos."""
    from .extras import _jugados
    x = _jugados(liga)[["local_id", "visitante_id", "gl", "gv"]].merge(partidos, on=["local_id", "visitante_id"], how="left")
    out = {}
    for clave in liga.equipos:
        y = x[(x.local_id == clave) | (x.visitante_id == clave)]
        casa = (y.local_id == clave).to_numpy()
        d = (y.gl - y.gv).to_numpy(int) * np.where(casa, 1, -1)
        real = int(3 * (d > 0).sum() + (d == 0).sum())
        r = dict(cuotas=None, ocasiones=None, p_mas=None, p_menos=None)
        for pre, campo in (("q", "cuotas"), ("o", "ocasiones")):
            g = np.where(casa, y[pre + "1"], y[pre + "2"]).astype(float)
            e = y[pre + "X"].to_numpy(float)
            if not len(y) or np.isnan(g).any() or np.isnan(e).any():
                continue
            r[campo] = float((3 * g + e).sum())
            if pre == "q":
                dist = distribucion(zip(g, e, 1 - g - e))
                r["p_mas"], r["p_menos"] = float(dist[real:].sum()), float(dist[:real + 1].sum())
        out[clave] = r
    return out


def lectura(p_mas: float, p_menos: float) -> str:
    """Cómo de raro es lo conseguido, según las cuotas."""
    for p, bien in ((p_mas, True), (p_menos, False)):
        if p <= 0.05:
            return "Excepcional, para bien" if bien else "Excepcional, para mal"
        if p <= 0.20:
            return "Mejor de lo normal" if bien else "Peor de lo normal"
    return "Dentro de lo normal"


# ------------------------------------------------------------------ notas de 0 a 100
FACETAS = {"Goles": lambda g, x, t, p, c, a: g, "Ocasiones": lambda g, x, t, p, c, a: x, "Tiros": lambda g, x, t, p, c, a: t,
           "Tiros a puerta": lambda g, x, t, p, c, a: p, "Calidad de cada tiro": lambda g, x, t, p, c, a: x / t.where(t > 0),
           "Acierto ante la portería": lambda g, x, t, p, c, a: g - x, "Córners": lambda g, x, t, p, c, a: c, "Pocas tarjetas": lambda g, x, t, p, c, a: -a}


def notas(cod: str, ruta=None) -> pd.DataFrame:
    """Una fila por equipo y partido: equipo, partidos atrás (1 = el último), la nota de cada faceta y la de su rival.

    La nota es el percentil (0-100, los empates a la mitad) de ese partido entre todos los de la división esta temporada."""
    cols = ["equipo", "atras"] + [f"e{i}" for i in range(len(FACETAS))] + [f"r{i}" for i in range(len(FACETAS))]
    ruta = ruta or ROOT / f"data/laliga/{cod}_{TEMPORADA}_football-data.csv"
    if not ruta.exists():
        return pd.DataFrame(columns=cols)
    x = pd.read_csv(ruta, encoding="utf-8-sig")
    x = x[x.FTR.notna()].reset_index(drop=True)
    if not {"HxG", "HS", "HST", "HC", "HY", "HR"} <= set(x.columns):
        return pd.DataFrame(columns=cols)
    fecha = pd.to_datetime(x.Date, dayfirst=True)
    lados = []
    for eq, g, p in (("HomeTeam", "FTHG", "H"), ("AwayTeam", "FTAG", "A")):
        args = [x[g].astype(float), x[p + "xG"], x[p + "S"].astype(float), x[p + "ST"].astype(float), x[p + "C"].astype(float), x[p + "Y"] + 2.0 * x[p + "R"]]
        lados.append(pd.DataFrame({"equipo": x[eq], "fecha": fecha, "partido": x.index, **{f"e{i}": f(*args) for i, f in enumerate(FACETAS.values())}}))
    t = pd.concat(lados, ignore_index=True)
    e = [f"e{i}" for i in range(len(FACETAS))]
    t[e] = ((t[e].rank() - 1) / (t[e].notna().sum() - 1).clip(lower=1) * 100).round(1)
    n = len(x)          # el rival de la fila i está en la otra mitad
    otro = t[e].iloc[np.r_[n:2 * n, 0:n]].reset_index(drop=True)
    t[[c.replace("e", "r") for c in e]] = otro.to_numpy()
    t = t.sort_values("fecha", ascending=False, kind="stable")
    t["atras"] = t.groupby("equipo").cumcount() + 1
    return t[cols].astype(object).where(t[cols].notna(), None)
