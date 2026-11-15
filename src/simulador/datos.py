"""Lectura de la BD local (solo lectura): resultados jugados, pendientes y equipos."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from .config import RUTA_BD


def conectar(ruta: Path | str = RUTA_BD) -> sqlite3.Connection:
    ruta = Path(ruta)
    if not ruta.exists():
        raise FileNotFoundError(f"No existe la base de datos {ruta}. Créala con: python src/bd/cargar.py "
                                "y después python src/bd/champions/cargar_champions.py y python src/bd/calendario/cargar_calendario.py")
    con = sqlite3.connect(f"file:{ruta.as_posix()}?mode=ro", uri=True)
    try:
        con.execute("SELECT 1 FROM partidos LIMIT 1")
        con.execute("SELECT 1 FROM partidos_pendientes LIMIT 1")
    except sqlite3.Error as e:
        raise RuntimeError(f"La BD {ruta} no tiene las tablas esperadas (partidos / partidos_pendientes): {e}") from e
    return con


def jugados(con, division: str, temporada_bd: str, hasta_fecha: str | None = None) -> pd.DataFrame:
    q = ("SELECT fecha, hora, local_id, visitante_id, goles_local AS gl, goles_visitante AS gv, jornada_aprox "
         "FROM partidos WHERE competicion_id=? AND temporada=?")
    par: list = [division, temporada_bd]
    if hasta_fecha:
        q += " AND fecha<=?"; par.append(hasta_fecha)
    return pd.read_sql_query(q + " ORDER BY fecha, hora, local_id", con, params=par)


def pendientes(con, division: str, temporada_bd: str) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT jornada, fecha, hora_utc, local_id, visitante_id, estado, fuente FROM partidos_pendientes "
        "WHERE competicion_id=? AND temporada=? ORDER BY jornada, fecha, local_id", con, params=[division, temporada_bd])


def calendario_total(con, division: str, temporada_bd: str) -> pd.DataFrame:
    return pd.read_sql_query("SELECT jornada, fecha, local_id, visitante_id FROM calendario WHERE competicion_id=? AND temporada=?",
                             con, params=[division, temporada_bd])


def equipos_de(jug: pd.DataFrame, pend: pd.DataFrame) -> list[str]:
    s = set(jug.local_id) | set(jug.visitante_id) | set(pend.local_id) | set(pend.visitante_id)
    return sorted(s)
