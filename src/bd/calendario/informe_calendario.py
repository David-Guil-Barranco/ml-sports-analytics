"""Genera docs/bd/cobertura_calendario.md (todas las cifras salen de consultas; nada a mano).

Uso: python src/bd/calendario/informe_calendario.py [--bd RUTA]
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import validaciones_calendario as val  # noqa: E402

RAIZ = AQUI.parents[2]
RUTA_BD = RAIZ / "data" / "bd" / "futbol.sqlite"
SALIDA = RAIZ / "docs" / "bd" / "cobertura_calendario.md"


def md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lineas = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for fila in df.itertuples(index=False):
        lineas.append("| " + " | ".join("" if pd.isna(v) else (f"{v:.0f}" if isinstance(v, float) and v == int(v) else str(v)) for v in fila) + " |")
    return "\n".join(lineas)


def tabla_o(df: pd.DataFrame, vacio: str) -> str:
    return md(df) if len(df) else f"- {vacio}"


def generar(ruta_bd: Path = RUTA_BD, salida: Path = SALIDA) -> Path:
    con = sqlite3.connect(ruta_bd)
    q = lambda s: con.execute(s).fetchone()[0]  # noqa: E731
    r = val.resumen(con)
    out = ["# Cobertura del calendario 2026/27 (fase 3)", "",
           "Informe generado por `src/bd/calendario/informe_calendario.py` (no editar a mano). Tabla `calendario` de "
           "`data/bd/futbol.sqlite`, cargada con `python src/bd/calendario/cargar_calendario.py` desde la caché de "
           "`python src/bd/calendario/descargar_calendario.py`.", "",
           "## Fuentes y licencias", ""]
    fu = pd.read_sql_query("""SELECT competicion_id AS division, fuente, licencia, MIN(capturado_utc) AS captura_desde,
                                     MAX(capturado_utc) AS captura_hasta FROM calendario GROUP BY 1, 2, 3 ORDER BY 1""", con)
    out += [md(fu[["division", "fuente", "captura_desde", "captura_hasta"]]), ""]
    for f in fu.itertuples():
        out.append(f"- {f.division}: {f.licencia}")
    urls = pd.read_sql_query("SELECT competicion_id AS division, MIN(url) AS ejemplo_url FROM calendario GROUP BY 1", con)
    out += ["", md(urls), "",
            "- Primera: las horas de openfootball se interpretan como hora de España (Europe/Madrid) y se guardan en UTC; "
            "los partidos sin hora quedan con `hora_utc` vacío.",
            "- Segunda: `hora_utc` es el `strTimestamp` de TheSportsDB y `fecha` su `dateEventLocal` (fecha en España).", "",
            "## Resumen", "", md(r), ""]

    out += ["## Validaciones", ""]
    pr = val.problemas(con)
    out.append("Reglas duras (equipos, partidos = equipos x (equipos - 1), jornadas, cada par local-visitante una vez, "
               "cada equipo con la mitad de sus partidos en casa, cada equipo una vez por jornada):")
    out += [""] + ([f"- INCUMPLE: {p}" for p in pr] if pr else ["- Todas se cumplen."]) + [""]
    for div in val.FORMATO:
        pe = val.por_equipo(con, div)
        out += [f"### {div}: partidos por equipo", "",
                f"- Equipos: {len(pe)}; partidos por equipo (mín-máx): {pe.partidos.min()}-{pe.partidos.max()}; "
                f"en casa (mín-máx): {pe.en_casa.min()}-{pe.en_casa.max()}; fuera (mín-máx): {pe.fuera.min()}-{pe.fuera.max()}.",
                f"- Pares local-visitante que faltan: {len(val.pares_faltantes(con, div))}.",
                f"- Jornadas incompletas: {len(val.jornadas_incompletas(con, div))}.", ""]

    out += ["## Contraste con los partidos jugados (`partidos`, Football-Data)", "",
            md(val.contraste_con_partidos(con)), "",
            "`jugados_en_partidos` = resultados de 2026-27 ya cargados desde Football-Data; `con_marcador_en_fuente` = de ellos, "
            "los que la fuente del calendario también trae con marcador.", "",
            "### Discrepancias (fecha, marcador, estado o ausencia en el calendario)", "",
            tabla_o(val.detalle_discrepancias(con), "ninguna."), "",
            "### Marcados como jugados en la fuente pero sin resultado en `partidos`", "",
            tabla_o(val.jugados_sin_resultado(con), "ninguno."), "",
            "## Partidos aplazados o fuera de su jornada", "",
            "Se listan los marcados como aplazados y los de fecha posterior al inicio de la jornada siguiente.", "",
            tabla_o(val.aplazados(con), "ninguno."), "",
            "## Pendientes para el simulador", "",
            "Vista `partidos_pendientes` (calendario sin resultado en `partidos`); por división: "
            "`SELECT * FROM partidos_pendientes WHERE competicion_id = 'SP1'` "
            "o `cargar_calendario.partidos_pendientes(con, 'SP1')`.", "",
            md(val.pendientes_por_division(con)), "",
            f"- Total en calendario: {q('SELECT COUNT(*) FROM calendario')}; jugados según `partidos`: "
            f"{q('SELECT COUNT(*) FROM calendario c WHERE EXISTS (SELECT 1 FROM partidos p WHERE p.competicion_id=c.competicion_id AND p.temporada=c.temporada AND p.local_id=c.local_id AND p.visitante_id=c.visitante_id)')}.", ""]
    con.close()
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text("\n".join(out), encoding="utf-8")
    return salida


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--bd", type=Path, default=RUTA_BD)
    print(generar(ap.parse_args().bd))
