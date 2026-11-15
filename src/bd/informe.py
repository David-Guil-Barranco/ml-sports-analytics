"""Genera docs/bd/cobertura_bd.md a partir de la BD (todos los números salen de consultas; nada a mano).

Uso: python src/bd/informe.py   (lo llama también cargar.py)
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validaciones as val  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
RUTA_BD = RAIZ / "data" / "bd" / "futbol.sqlite"
SALIDA = RAIZ / "docs" / "bd" / "cobertura_bd.md"


def md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lineas = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for fila in df.itertuples(index=False):
        lineas.append("| " + " | ".join("" if pd.isna(v) else (f"{v:.0f}" if isinstance(v, float) and v == int(v) else str(v)) for v in fila) + " |")
    return "\n".join(lineas)


def lista(items: list[str], vacio: str) -> str:
    return "\n".join(f"- {i}" for i in items) if items else f"- {vacio}"


def generar(ruta_bd: Path = RUTA_BD, salida: Path = SALIDA) -> Path:
    con = sqlite3.connect(ruta_bd)
    q = lambda s: con.execute(s).fetchone()[0]  # noqa: E731
    t = val.tabla_temporadas(con)
    out = ["# Cobertura de la base de datos local (fase 1)", "",
           "Informe generado por `src/bd/informe.py` (no editar a mano). Base: `data/bd/futbol.sqlite`, "
           "recreable con `python src/bd/cargar.py`.", "",
           "## Resumen", ""]
    res = pd.read_sql_query(
        """SELECT competicion_id AS division, COUNT(*) AS partidos, COUNT(DISTINCT temporada) AS temporadas,
                  MIN(temporada) AS primera, MAX(temporada) AS ultima, MIN(fecha) AS desde, MAX(fecha) AS hasta
           FROM partidos GROUP BY 1""", con)
    out += [md(res), "",
            f"- Equipos con clave interna: {q('SELECT COUNT(*) FROM equipos')}; alias: {q('SELECT COUNT(*) FROM alias_equipo')}.",
            f"- Partidos con alguna cuota: {q('SELECT COUNT(DISTINCT partido_id) FROM cuotas')}; filas de cuotas: {q('SELECT COUNT(*) FROM cuotas')}.",
            f"- Partidos con estadísticas (tiros, córners, faltas, tarjetas o xG): {q('SELECT COUNT(*) FROM estadisticas_partido')}.",
            f"- Fuente única: Football-Data.co.uk. Licencia registrada en cada partido: {q('SELECT licencia FROM partidos LIMIT 1')}",
            "- La jornada (`jornada_aprox`) es aproximada porque Football-Data no da el número de jornada.", "",
            "## Partidos por temporada frente a lo esperado", "",
            "Esperado = equipos x (equipos - 1), con los equipos distintos de la temporada. "
            "La temporada en curso (" + val.TEMPORADA_EN_CURSO + ") está incompleta y no cuenta como discrepancia.", ""]
    tab = t[["competicion", "temporada", "equipos", "partidos", "esperado", "diferencia", "desde", "hasta"]].copy()
    tab.loc[~t.completa, "diferencia"] = float("nan")
    out += [md(tab), "", "### Discrepancias de totales", "",
            lista(val.temporadas_con_discrepancia(con), "ninguna: todas las temporadas completas cuadran con equipos x (equipos - 1)."), ""]

    out += ["## Comprobaciones de integridad", "",
            f"- Duplicados (competición, temporada, fecha, local, visitante): {len(val.duplicados(con))}",
            f"- Resultado (FTR de la fuente) incoherente con los goles: {len(val.resultado_incoherente(con))}",
            f"- Problemas de claves de equipo: {len(val.equipos_sin_clave(con))}",
            f"- Equipos con nº de partidos local/visitante distinto de n-1 en temporadas completas: {len(val.local_visitante_equilibrado(con))}", ""]
    for nombre, items in (("Duplicados", val.duplicados(con)), ("Resultado incoherente", val.resultado_incoherente(con)),
                          ("Claves de equipo", val.equipos_sin_clave(con)), ("Local/visitante", val.local_visitante_equilibrado(con))):
        if items:
            out += [f"### {nombre}", "", lista(items[:50], ""), ""]

    out += ["## Filas de los CSV no cargadas (incidencias de carga)", ""]
    inc = pd.read_sql_query("SELECT archivo, linea, motivo FROM incidencias_carga ORDER BY archivo, linea", con)
    out += [md(inc) if len(inc) else "- Ninguna: todas las filas no vacías de los CSV se cargaron.", ""]

    out += ["## Cruce con el histórico que usa el proyecto (2009/10-2025/26)", "",
            "Se usa `data/laliga/evaluacion_sp1_sp2_walk_forward.csv` (versionado; `matches` = partidos evaluados por el "
            "walk-forward) para los totales por temporada, y `data/laliga/predicciones_sp1_sp2_walk_forward.csv` "
            "(una fila por partido; regenerable, no versionado) para el cruce partido a partido por "
            "(fecha, división, local, visitante). Son los dos archivos que salen del mismo cargador que alimenta a v1/v2. "
            "2008/09 no aparece porque solo se usa como calentamiento del Elo.", ""]
    agg = val.cruce_agregado(con)
    if agg is None:
        out += ["- `evaluacion_sp1_sp2_walk_forward.csv` no existe en este equipo: cruce no realizado.", ""]
    else:
        difs = agg[agg.diferencia != 0]
        out += [f"- Combinaciones división-temporada comparadas: {len(agg)}; con diferencia de nº de partidos: {len(difs)}."]
        out += [md(difs), ""] if len(difs) else [""]
    pp = val.cruce_partido_a_partido(con)
    if pp is None:
        out += ["- `predicciones_sp1_sp2_walk_forward.csv` no existe en este equipo: cruce partido a partido no realizado.", ""]
    else:
        out += [f"- Partidos del proyecto: {pp['proyecto']}; en la BD (mismo rango): {pp['bd']}.",
                f"- Solo en el proyecto: {pp['n_solo_proyecto']}; solo en la BD: {pp['n_solo_bd']}; nombres del proyecto sin clave en la BD: {pp['nombres_sin_clave']}."]
        if pp["n_solo_proyecto"] or pp["n_solo_bd"]:
            out += ["", "Primeros casos solo en el proyecto:", lista([str(x) for x in pp["solo_proyecto"]], "ninguno"),
                    "", "Primeros casos solo en la BD:", lista([str(x) for x in pp["solo_bd"]], "ninguno")]
        out += [""]

    out += ["## Cobertura de cuotas y estadísticas por temporada", ""]
    cob = pd.read_sql_query(
        """SELECT p.temporada, COUNT(*) AS partidos,
                  SUM(EXISTS(SELECT 1 FROM cuotas c WHERE c.partido_id=p.id AND c.tipo='apertura')) AS con_cuota,
                  SUM(EXISTS(SELECT 1 FROM cuotas c WHERE c.partido_id=p.id AND c.tipo='cierre')) AS con_cuota_cierre,
                  SUM(EXISTS(SELECT 1 FROM estadisticas_partido s WHERE s.partido_id=p.id)) AS con_estadisticas
           FROM partidos p GROUP BY p.temporada ORDER BY p.temporada""", con)
    out += [md(cob), "", "## Equipos con más de un nombre en Football-Data", ""]
    multi = pd.read_sql_query(
        """SELECT equipo_id AS equipo, GROUP_CONCAT(alias, ', ') AS nombres FROM alias_equipo
           WHERE fuente='football-data' GROUP BY equipo_id HAVING COUNT(*) > 1""", con)
    out += [md(multi) if len(multi) else "- Ninguno.", ""]
    con.close()
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text("\n".join(out), encoding="utf-8")
    return salida


if __name__ == "__main__":
    print(generar())
