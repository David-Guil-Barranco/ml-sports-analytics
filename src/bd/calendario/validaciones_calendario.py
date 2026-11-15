"""Validaciones del calendario (consultas sobre la BD; las usan los tests y el informe)."""
from __future__ import annotations

import sqlite3

import pandas as pd

TEMPORADA = "2026-27"
# división -> (equipos, jornadas, partidos por jornada)
FORMATO = {"SP1": (20, 38, 10), "SP2": (22, 42, 11)}


def _df(con: sqlite3.Connection, sql: str, params: tuple = ()) -> pd.DataFrame:
    return pd.read_sql_query(sql, con, params=params)


def resumen(con: sqlite3.Connection, temporada: str = TEMPORADA) -> pd.DataFrame:
    """Por división: partidos, equipos, jornadas, rango de fechas, estados y esperado."""
    d = _df(con, """SELECT competicion_id AS division, COUNT(*) AS partidos, COUNT(DISTINCT jornada) AS jornadas,
                           MIN(fecha) AS desde, MAX(fecha) AS hasta,
                           SUM(estado='jugado') AS jugados, SUM(estado='programado') AS programados,
                           SUM(estado='aplazado') AS aplazados, SUM(estado='otro') AS otros,
                           SUM(hora_utc IS NOT NULL) AS con_hora, MIN(fuente) AS fuente
                    FROM calendario WHERE temporada = ? GROUP BY 1 ORDER BY 1""", (temporada,))
    eq = _df(con, """SELECT competicion_id AS division, COUNT(DISTINCT e) AS equipos FROM
                     (SELECT competicion_id, local_id AS e FROM calendario WHERE temporada = ?
                      UNION SELECT competicion_id, visitante_id FROM calendario WHERE temporada = ?) GROUP BY 1""",
             (temporada, temporada))
    d = d.merge(eq, on="division")
    d["esperado"] = d.equipos * (d.equipos - 1)
    return d[["division", "equipos", "partidos", "esperado", "jornadas", "desde", "hasta", "jugados",
              "programados", "aplazados", "otros", "con_hora", "fuente"]]


def pares_faltantes(con: sqlite3.Connection, division: str, temporada: str = TEMPORADA) -> list[tuple[str, str]]:
    """Pares (local, visitante) que deberían existir y no están. Los duplicados los impide el UNIQUE del esquema."""
    eq = [r[0] for r in con.execute(
        """SELECT local_id FROM calendario WHERE competicion_id=? AND temporada=?
           UNION SELECT visitante_id FROM calendario WHERE competicion_id=? AND temporada=?""",
        (division, temporada, division, temporada))]
    hay = set(con.execute("SELECT local_id, visitante_id FROM calendario WHERE competicion_id=? AND temporada=?",
                          (division, temporada)))
    return sorted((a, b) for a in eq for b in eq if a != b and (a, b) not in hay)


def por_equipo(con: sqlite3.Connection, division: str, temporada: str = TEMPORADA) -> pd.DataFrame:
    return _df(con, """SELECT equipo, SUM(local) AS en_casa, SUM(1 - local) AS fuera, COUNT(*) AS partidos FROM
                       (SELECT local_id AS equipo, 1 AS local FROM calendario WHERE competicion_id=? AND temporada=?
                        UNION ALL SELECT visitante_id, 0 FROM calendario WHERE competicion_id=? AND temporada=?)
                       GROUP BY 1 ORDER BY 1""", (division, temporada, division, temporada))


def jornadas_incompletas(con: sqlite3.Connection, division: str, temporada: str = TEMPORADA) -> pd.DataFrame:
    """Jornadas en las que algún equipo no juega exactamente una vez, o con nº de partidos distinto del esperado."""
    n_equipos, n_jor, por_jor = FORMATO[division]
    d = _df(con, """SELECT jornada, COUNT(*) AS partidos FROM calendario WHERE competicion_id=? AND temporada=?
                    GROUP BY 1""", (division, temporada))
    malas = d[d.partidos != por_jor].copy()
    rep = _df(con, """SELECT jornada, equipo, COUNT(*) AS veces FROM
                      (SELECT jornada, local_id AS equipo FROM calendario WHERE competicion_id=? AND temporada=?
                       UNION ALL SELECT jornada, visitante_id FROM calendario WHERE competicion_id=? AND temporada=?)
                      GROUP BY 1, 2 HAVING COUNT(*) <> 1""", (division, temporada, division, temporada))
    faltan = sorted(set(range(1, n_jor + 1)) - set(d.jornada))
    extra = pd.DataFrame({"jornada": faltan, "partidos": 0})
    malas = pd.concat([malas, extra, rep[["jornada"]].drop_duplicates().assign(partidos=-1)]).drop_duplicates("jornada")
    return malas.sort_values("jornada").reset_index(drop=True)


def contraste_con_partidos(con: sqlite3.Connection, temporada: str = TEMPORADA) -> pd.DataFrame:
    """Por división: partidos jugados en `partidos` y cómo cuadran con el calendario."""
    return _df(con, """
        SELECT p.competicion_id AS division,
               COUNT(*) AS jugados_en_partidos,
               SUM(c.id IS NOT NULL) AS encontrados_en_calendario,
               SUM(c.id IS NULL) AS sin_calendario,
               SUM(c.id IS NOT NULL AND c.fecha = p.fecha) AS misma_fecha,
               SUM(c.id IS NOT NULL AND c.fecha <> p.fecha) AS fecha_distinta,
               SUM(c.resultado_fuente IS NOT NULL) AS con_marcador_en_fuente,
               SUM(c.resultado_fuente IS NOT NULL AND c.resultado_fuente = p.goles_local || '-' || p.goles_visitante) AS marcador_coincide,
               SUM(c.resultado_fuente IS NOT NULL AND c.resultado_fuente <> p.goles_local || '-' || p.goles_visitante) AS marcador_distinto,
               SUM(c.id IS NOT NULL AND c.estado <> 'jugado') AS calendario_no_jugado
        FROM partidos p LEFT JOIN calendario c ON c.competicion_id = p.competicion_id AND c.temporada = p.temporada
             AND c.local_id = p.local_id AND c.visitante_id = p.visitante_id
        WHERE p.temporada = ? GROUP BY 1 ORDER BY 1""", (temporada,))


def detalle_discrepancias(con: sqlite3.Connection, temporada: str = TEMPORADA) -> pd.DataFrame:
    """Partidos jugados cuya fecha, marcador o estado difiere o que no están en el calendario."""
    return _df(con, """
        SELECT p.competicion_id AS division, c.jornada, p.local_id AS local, p.visitante_id AS visitante,
               p.fecha AS fecha_partidos, c.fecha AS fecha_calendario,
               p.goles_local || '-' || p.goles_visitante AS marcador_partidos, c.resultado_fuente AS marcador_calendario,
               c.estado AS estado_calendario
        FROM partidos p LEFT JOIN calendario c ON c.competicion_id = p.competicion_id AND c.temporada = p.temporada
             AND c.local_id = p.local_id AND c.visitante_id = p.visitante_id
        WHERE p.temporada = ? AND (c.id IS NULL OR c.fecha <> p.fecha OR c.estado <> 'jugado'
              OR (c.resultado_fuente IS NOT NULL AND c.resultado_fuente <> p.goles_local || '-' || p.goles_visitante))
        ORDER BY 1, c.jornada, p.fecha""", (temporada,))


def jugados_sin_resultado(con: sqlite3.Connection, temporada: str = TEMPORADA) -> pd.DataFrame:
    """Calendario marcado 'jugado' por la fuente que aún no está en `partidos` (retraso de Football-Data)."""
    return _df(con, """SELECT c.competicion_id AS division, c.jornada, c.fecha, c.local_id AS local, c.visitante_id AS visitante,
                              c.resultado_fuente FROM partidos_pendientes pp JOIN calendario c ON c.id = pp.id
                       WHERE pp.temporada = ? AND c.estado = 'jugado' ORDER BY 1, c.fecha""", (temporada,))


def aplazados(con: sqlite3.Connection, temporada: str = TEMPORADA) -> pd.DataFrame:
    """Partidos fuera de su jornada natural: marcados aplazados o con fecha posterior al inicio de la jornada siguiente."""
    return _df(con, """
        SELECT c.competicion_id AS division, c.jornada, c.fecha, c.local_id AS local, c.visitante_id AS visitante, c.estado,
               (SELECT MIN(d.fecha) FROM calendario d WHERE d.competicion_id = c.competicion_id
                  AND d.temporada = c.temporada AND d.jornada = c.jornada + 1) AS inicio_jornada_siguiente
        FROM calendario c WHERE c.temporada = ? AND (c.estado = 'aplazado' OR c.fecha >
              (SELECT MIN(d.fecha) FROM calendario d WHERE d.competicion_id = c.competicion_id
                 AND d.temporada = c.temporada AND d.jornada = c.jornada + 1))
        ORDER BY 1, 2, 3""", (temporada,))


def pendientes_por_division(con: sqlite3.Connection) -> pd.DataFrame:
    return _df(con, """SELECT competicion_id AS division, COUNT(*) AS pendientes, MIN(jornada) AS primera_jornada,
                              MIN(fecha) AS desde, MAX(fecha) AS hasta
                       FROM partidos_pendientes GROUP BY 1 ORDER BY 1""")


def problemas(con: sqlite3.Connection, temporada: str = TEMPORADA) -> list[str]:
    """Lista de incumplimientos de las reglas duras (vacía = todo correcto)."""
    out = []
    r = resumen(con, temporada).set_index("division")
    for div, (n_eq, n_jor, por_jor) in FORMATO.items():
        if div not in r.index:
            out.append(f"{div}: sin calendario")
            continue
        f = r.loc[div]
        if f.equipos != n_eq or f.partidos != n_eq * (n_eq - 1) or f.jornadas != n_jor:
            out.append(f"{div}: {f.equipos} equipos, {f.partidos} partidos, {f.jornadas} jornadas (esperado {n_eq}, {n_eq*(n_eq-1)}, {n_jor})")
        if (m := pares_faltantes(con, div, temporada)):
            out.append(f"{div}: {len(m)} pares local-visitante faltan")
        pe = por_equipo(con, div, temporada)
        if ((pe.partidos != 2 * (n_eq - 1)) | (pe.en_casa != n_eq - 1)).any():
            out.append(f"{div}: algún equipo no tiene {2*(n_eq-1)} partidos con {n_eq-1} en casa")
        if len(jornadas_incompletas(con, div, temporada)):
            out.append(f"{div}: jornadas incompletas")
    return out
