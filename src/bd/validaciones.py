"""Validaciones de la BD (las usan tests/test_bd.py y el informe).

Cada función devuelve una lista de discrepancias (vacía = todo bien); nunca lanza por ellas.
La temporada en curso (2026-27) está incompleta: se excluye de las comprobaciones de totales.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
EVAL_CSV = RAIZ / "data" / "laliga" / "evaluacion_sp1_sp2_walk_forward.csv"
PRED_CSV = RAIZ / "data" / "laliga" / "predicciones_sp1_sp2_walk_forward.csv"
TEMPORADA_EN_CURSO = "2026-27"


def tabla_temporadas(con: sqlite3.Connection) -> pd.DataFrame:
    """Una fila por (competición, temporada): equipos, partidos, esperado = equipos*(equipos-1)."""
    df = pd.read_sql_query(
        """SELECT competicion_id AS competicion, temporada, COUNT(*) AS partidos,
                  MIN(fecha) AS desde, MAX(fecha) AS hasta
           FROM partidos GROUP BY 1, 2 ORDER BY 1, 2""", con)
    eq = pd.read_sql_query(
        """SELECT competicion, temporada, COUNT(DISTINCT e) AS equipos FROM (
               SELECT competicion_id AS competicion, temporada, local_id AS e FROM partidos
               UNION ALL SELECT competicion_id, temporada, visitante_id FROM partidos)
           GROUP BY 1, 2""", con)
    df = df.merge(eq, on=["competicion", "temporada"])
    df["esperado"] = df.equipos * (df.equipos - 1)
    df["completa"] = df.temporada != TEMPORADA_EN_CURSO
    df["diferencia"] = df.partidos - df.esperado
    return df


def temporadas_con_discrepancia(con) -> list[str]:
    t = tabla_temporadas(con)
    t = t[t.completa & (t.diferencia != 0)]
    return [f"{r.competicion} {r.temporada}: {r.partidos} partidos, esperado {r.esperado} ({r.equipos} equipos)"
            for r in t.itertuples()]


def duplicados(con) -> list[str]:
    filas = con.execute(
        """SELECT competicion_id, temporada, fecha, local_id, visitante_id, COUNT(*) FROM partidos
           GROUP BY 1,2,3,4,5 HAVING COUNT(*) > 1""").fetchall()
    return [str(f) for f in filas]


def resultado_incoherente(con) -> list[str]:
    filas = con.execute(
        """SELECT id, competicion_id, temporada, fecha, local_id, visitante_id, goles_local, goles_visitante, resultado
           FROM partidos WHERE resultado != CASE WHEN goles_local > goles_visitante THEN '1'
                                                 WHEN goles_local = goles_visitante THEN 'X' ELSE '2' END""").fetchall()
    return [str(f) for f in filas]


def equipos_sin_clave(con) -> list[str]:
    huerfanos = con.execute(
        """SELECT DISTINCT e FROM (SELECT local_id AS e FROM partidos UNION SELECT visitante_id FROM partidos)
           WHERE e NOT IN (SELECT id FROM equipos)""").fetchall()
    sin_alias = con.execute(
        "SELECT id FROM equipos WHERE id NOT IN (SELECT equipo_id FROM alias_equipo WHERE fuente = 'football-data')").fetchall()
    sin_partidos = con.execute(
        """SELECT id FROM equipos WHERE id NOT IN (SELECT local_id FROM partidos)
           AND id NOT IN (SELECT visitante_id FROM partidos)""").fetchall()
    return ([f"partido con equipo no registrado: {h[0]}" for h in huerfanos]
            + [f"equipo sin alias football-data: {h[0]}" for h in sin_alias]
            + [f"equipo sin partidos: {h[0]}" for h in sin_partidos])


def local_visitante_equilibrado(con) -> list[str]:
    """En una temporada completa cada equipo juega (n-1) partidos de local y (n-1) de visitante."""
    out = []
    t = tabla_temporadas(con)
    for r in t[t.completa].itertuples():
        for rol in ("local_id", "visitante_id"):
            filas = con.execute(
                f"SELECT {rol}, COUNT(*) FROM partidos WHERE competicion_id=? AND temporada=? GROUP BY 1 HAVING COUNT(*) != ?",
                (r.competicion, r.temporada, r.equipos - 1)).fetchall()
            out += [f"{r.competicion} {r.temporada} {rol}: {e} con {n} partidos (esperado {r.equipos - 1})" for e, n in filas]
    return out


def cruce_agregado(con) -> pd.DataFrame | None:
    """Partidos por (división, temporada) 2009/10-2025/26: BD frente a evaluacion_sp1_sp2_walk_forward.csv
    (versionado; columna `matches` = partidos evaluados por el walk-forward del proyecto)."""
    if not EVAL_CSV.exists():
        return None
    ev = pd.read_csv(EVAL_CSV, usecols=["season", "division", "matches"])
    ev = ev.groupby(["season", "division"], as_index=False).matches.max()
    ev["temporada"] = ev.season.map(lambda s: f"20{s}")
    bd = tabla_temporadas(con)[["competicion", "temporada", "partidos"]].rename(columns={"competicion": "division"})
    m = ev.merge(bd, on=["division", "temporada"], how="outer")
    m = m[m.temporada.between("2009-10", "2025-26")]
    m = m.rename(columns={"matches": "proyecto", "partidos": "bd"})
    m["diferencia"] = m.bd.fillna(0) - m.proyecto.fillna(0)
    return m[["division", "temporada", "proyecto", "bd", "diferencia"]].sort_values(["division", "temporada"]).reset_index(drop=True)


def cruce_partido_a_partido(con) -> dict | None:
    """Compara el conjunto de partidos (fecha, división, local, visitante) de la BD con el de
    predicciones_sp1_sp2_walk_forward.csv (una fila por partido que usó el modelo, 2009/10-2025/26)."""
    if not PRED_CSV.exists():
        return None
    pr = pd.read_csv(PRED_CSV, usecols=["kickoff", "division", "home_team", "away_team"])
    alias = dict(con.execute("SELECT alias, equipo_id FROM alias_equipo WHERE fuente='football-data'").fetchall())
    pr["fecha"] = pr.kickoff.str.slice(0, 10)
    pr["local"] = pr.home_team.map(alias)
    pr["visitante"] = pr.away_team.map(alias)
    sin_clave = int(pr.local.isna().sum() + pr.visitante.isna().sum())
    a = set(zip(pr.fecha, pr.division, pr.local, pr.visitante))
    bd = pd.read_sql_query(
        """SELECT fecha, competicion_id AS division, local_id AS local, visitante_id AS visitante
           FROM partidos WHERE temporada BETWEEN '2009-10' AND '2025-26'""", con)
    b = set(zip(bd.fecha, bd.division, bd.local, bd.visitante))
    return {"proyecto": len(a), "bd": len(b), "solo_proyecto": sorted(a - b)[:20], "solo_bd": sorted(b - a)[:20],
            "n_solo_proyecto": len(a - b), "n_solo_bd": len(b - a), "nombres_sin_clave": sin_clave}
