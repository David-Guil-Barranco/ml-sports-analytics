"""Excel del simulador de la Champions 2026/27 (openpyxl, sin macros), con el mismo diseño que el de las ligas.

Hojas: Resumen (barras de datos), Fase de liga (posición media y distribución), Calendario pendiente (p 1X2 y goles esperados),
Españoles, Cuadro (reglas y rutas del cuadro) y Ayuda (supuestos, avisos, incertidumbre de clubes sin liga, validación y atribución a Wikipedia).
Solo presentación: las probabilidades vienen de la simulación. Si el archivo está abierto en Excel, se guarda con sufijo de fecha y hora.
"""
from __future__ import annotations

import datetime as dt
import os
from pathlib import Path

import numpy as np
from openpyxl import Workbook
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
from openpyxl.styles import Alignment
from openpyxl.utils import get_column_letter as L

from simulador.excel import BANDA, OSCURO, PCT_MAPA, PCT_OCULTA, _cabecera, _celda, _f, _titulo

from . import calculadora as CAL
from . import config as C
from . import datos as D
from . import salida as S

ATRIB = "Calendario, resultados y lista de equipos: Wikipedia, «2026–27 UEFA Champions League league phase» (https://en.wikipedia.org/wiki/2026%E2%80%9327_UEFA_Champions_League_league_phase), licencia CC BY-SA 4.0."


def _barras(ws, rango, color="5B9BD5"):
    ws.conditional_formatting.add(rango, DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color=color, showValue=True))


def _tabla_equipos(ws, eq, fila0, columnas, titulos, anchos):
    _cabecera(ws, fila0, titulos, anchos)
    for i, e in enumerate(eq):
        r = fila0 + 1 + i
        fill = BANDA if i % 2 else None
        for j, (clave, fmt) in enumerate(columnas, 1):
            v = e[clave]
            _celda(ws, r, j, v, fmt, fill=fill, h="left" if j <= 2 else "center",
                   bold=(clave == "equipo"), color="C00000" if (clave == "equipo" and e["sin_liga"]) else None)


def _resumen(wb, doc):
    ws = wb.create_sheet("Probabilidades")
    _titulo(ws, "Champions League 2026/27 - probabilidades de cada equipo en cada ronda",
            f"{doc['n_simulaciones']:,} simulaciones; {doc['fase_liga']['partidos_jugados']} partidos jugados y {doc['fase_liga']['partidos_pendientes']} pendientes de la fase de liga. "
            "En rojo: clubes sin liga en Football-Data (mayor incertidumbre del Elo).".replace(",", "."))
    ws["A3"] = "Estado de la validación: " + doc["validacion"]["texto"]
    ws["A3"].font = _f(italic=True, color="C00000" if doc["validacion"]["estado"] != "validado" else "595959")
    cols = [("equipo", None), ("pais", None), ("puesto_actual", "0"), ("puntos_actuales", "0"), ("puesto_medio", "0.0"), ("p_top8", PCT_OCULTA),
            ("p_playoff", PCT_OCULTA), ("p_eliminado_liga", PCT_OCULTA), ("p_octavos", PCT_OCULTA), ("p_cuartos", PCT_OCULTA),
            ("p_semifinales", PCT_OCULTA), ("p_final", PCT_OCULTA), ("p_campeon", PCT_OCULTA), ("elo", "0")]
    tit = ["Equipo", "País", "Puesto actual", "Puntos", "Puesto medio final", "Top 8 (octavos directos)", "Play-off", "Eliminado en la fase de liga", "Octavos",
           "Cuartos", "Semifinales", "Final", "Campeón", "Elo"]
    anchos = [26, 8, 9, 8, 10, 12, 10, 13, 10, 10, 11, 10, 10, 8]
    eq = doc["equipos"]
    _tabla_equipos(ws, eq, 5, cols, tit, anchos)
    ws.row_dimensions[5].height = 48
    n = len(eq)
    for col in range(6, 14):
        _barras(ws, f"{L(col)}6:{L(col)}{5 + n}", "63BE7B" if col in (6, 9, 13) else "5B9BD5")
    ws.freeze_panes = "C6"
    ws.cell(7 + n, 1, "Octavos incluye a los 8 primeros y a los 8 supervivientes del play-off. Las columnas son probabilidades de alcanzar o jugar esa fase.").font = _f(italic=True, color="595959")
    return ws


def _calendario(wb, doc, prod, res):
    ws = wb.create_sheet("Calendario pendiente")
    _titulo(ws, "Partidos pendientes de la fase de liga", "p = probabilidad del modelo (Elo europeo + calibración); goles esperados con Poisson/Dixon-Coles.")
    t = prod["torneo"]
    wd = prod["wiki_df"]
    pen = wd[~wd.jugado].reset_index(drop=True)
    _cabecera(ws, 4, ["Jornada", "Fecha", "Hora (según Wikipedia)", "Local", "Visitante", "p local", "p empate", "p visitante", "Goles esp. local", "Goles esp. visitante"],
              [9, 12, 10, 26, 26, 9, 9, 10, 11, 12])
    idx = {c: i for i, c in enumerate(t.clubes)}
    for i, r in enumerate(pen.itertuples()):
        h, a = idx[r.local], idx[r.visitante]
        p = t.p_pend[i]
        fill = BANDA if i % 2 else None
        vals = [int(r.jornada), r.fecha.date(), r.hora, D.nombre_club(r.local), D.nombre_club(r.visitante), p[0], p[1], p[2], t.lam_h[h, a], t.lam_a[h, a]]
        fm = ["0", "dd/mm/yyyy", None, None, None, "0%", "0%", "0%", "0.00", "0.00"]
        for j, (v, f) in enumerate(zip(vals, fm), 1):
            _celda(ws, 5 + i, j, v, f, fill=fill, h="left" if j in (4, 5) else "center")
    if len(pen):
        ws.conditional_formatting.add(f"F5:H{4 + len(pen)}", ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF", end_type="num", end_value=0.8, end_color="63BE7B"))
    ws.freeze_panes = "A5"
    ws.auto_filter.ref = f"A4:J{4 + max(len(pen), 1)}"


def _espanoles(wb, doc):
    ws = wb.create_sheet("Españoles")
    esp = [e for e in doc["equipos"] if e["espanol"]]
    _titulo(ws, "Clubes españoles en la Champions 2026/27", "Mismas probabilidades que el Resumen, solo los clubes de España.")
    cols = [("equipo", None), ("puesto_actual", "0"), ("puntos_actuales", "0"), ("puesto_medio", "0.0"), ("p_top8", PCT_OCULTA), ("p_playoff", PCT_OCULTA),
            ("p_eliminado_liga", PCT_OCULTA), ("p_octavos", PCT_OCULTA), ("p_cuartos", PCT_OCULTA), ("p_semifinales", PCT_OCULTA), ("p_final", PCT_OCULTA),
            ("p_campeon", PCT_OCULTA), ("elo", "0")]
    tit = ["Equipo", "Puesto actual", "Puntos", "Puesto medio final", "Top 8", "Play-off", "Eliminado en la fase de liga", "Octavos", "Cuartos", "Semifinales", "Final", "Campeón", "Elo"]
    _cabecera(ws, 4, tit, [26, 9, 8, 10, 9, 9, 13, 9, 9, 11, 9, 9, 8])
    for i, e in enumerate(esp):
        for j, (k, f) in enumerate(cols, 1):
            _celda(ws, 5 + i, j, e[k], f, h="left" if j == 1 else "center", bold=(j == 1))
    if esp:
        for col in range(5, 13):
            _barras(ws, f"{L(col)}5:{L(col)}{4 + len(esp)}", "63BE7B")
        r = 7 + len(esp)
        _celda(ws, r, 1, "Al menos un español campeón", bold=True, borde=False)
        _celda(ws, r, 5, min(1.0, sum(e["p_campeon"] for e in esp)), "0.0%", borde=False)
        _celda(ws, r + 1, 1, "Nº esperado de españoles en octavos", bold=True, borde=False)
        _celda(ws, r + 1, 5, sum(e["p_octavos"] for e in esp), "0.00", borde=False)
        _celda(ws, r + 2, 1, "Nº esperado de españoles en el top 8", bold=True, borde=False)
        _celda(ws, r + 2, 5, sum(e["p_top8"] for e in esp), "0.00", borde=False)


CUADRO = [
    ("Fase de liga", "36 equipos, 8 jornadas, 8 rivales por equipo (4 en casa, 4 fuera). Clasificación única."),
    ("Puestos 1-8", "Pasan directamente a octavos."),
    ("Puestos 9-24", "Play-off a doble partido. Cabezas de serie (9-16) contra los puestos 17-24: 9/10 con 23/24, 11/12 con 21/22, 13/14 con 19/20, 15/16 con 17/18 (sorteo dentro de cada grupo)."),
    ("Puestos 25-36", "Eliminados."),
    ("Octavos", "Puestos 1-2 contra los ganadores del grupo 15-18, 3-4 contra 13/14-19/20, 5-6 contra 11/12-21/22 y 7-8 contra 9/10-23/24 (reconstrucción empírica con 2024/25 y 2025/26, certeza media; ver docs/champions/cuadro_champions.md). Los cabezas de serie juegan la vuelta en casa."),
    ("Cuartos", "Bloque A = puestos {1,2} contra {7,8}; bloque B = {3,4} contra {5,6}. El emparejamiento dentro del bloque se sortea en la simulación."),
    ("Semifinales", "Un ganador del bloque A contra uno del bloque B."),
    ("Final", "Partido único en campo neutral."),
    ("Prórroga y penaltis", "Prórroga con las tasas de la vuelta divididas entre 3; penaltis 52/48 para el equipo de mayor Elo. Sin regla del gol de visitante."),
    ("No modelado", "Restricciones de los sorteos (mismo país, protección de asociación) y el orden real de los partidos."),
]


def _cuadro(wb, doc):
    ws = wb.create_sheet("Cuadro")
    _titulo(ws, "Cuadro de la Champions 2026/27", "Reglas usadas en la simulación. El cuadro de eliminatorias está reconstruido de forma empírica, no leído del reglamento.")
    _cabecera(ws, 4, ["Fase", "Regla usada"], [22, 130])
    for i, (a, b) in enumerate(CUADRO):
        _celda(ws, 5 + i, 1, a, bold=True, fill=BANDA if i % 2 else None, wrap=True)
        _celda(ws, 5 + i, 2, b, fill=BANDA if i % 2 else None, wrap=True)
        ws.row_dimensions[5 + i].height = 32 if len(b) > 120 else 18
    r = 7 + len(CUADRO)
    _celda(ws, r, 1, "Empates sin resolver", bold=True, borde=False)
    em = doc["empates_residuales"]
    ws.cell(r, 2, f"En {em['simulaciones_con_empate_sin_resolver']} de {doc['n_simulaciones']} simulaciones queda algún empate que los cinco criterios no resuelven "
                  f"({em['entre_8_y_9']} entre el 8.º y el 9.º, {em['entre_24_y_25']} entre el 24.º y el 25.º); se resuelve al azar y se cuenta.").font = _f(italic=True)


def _ayuda(wb, doc):
    ws = wb.create_sheet("Ayuda")
    _titulo(ws, "Ayuda y supuestos", f"Generado el {doc['generado'][:16].replace('T', ' ')}; semilla {doc['semilla']}; huella de las entradas {doc['huella_entradas']}.")
    ws.column_dimensions["A"].width = 150
    r = 4

    def bloque(titulo, lineas):
        nonlocal r
        c = ws.cell(r, 1, titulo)
        c.font = _f(bold=True, size=12, color=OSCURO)
        r += 1
        for t in lineas:
            x = ws.cell(r, 1, t)
            x.font = _f()
            x.alignment = Alignment(wrap_text=True, vertical="top")
            ws.row_dimensions[r].height = 15 * (1 + len(t) // 150)
            r += 1
        r += 1

    bloque("Qué es", ["Simulación Monte Carlo de la Champions League 2026/27: se juegan los partidos pendientes de la fase de liga y todas las eliminatorias, "
                      f"{doc['n_simulaciones']:,} veces, y se cuenta cuántas veces cada equipo llega a cada ronda.".replace(",", "."),
                      "Probabilidades, no pronósticos: un 20 % ocurre una de cada cinco veces."])
    bloque("Avisos", doc["avisos"])
    bloque("Supuestos", doc["supuestos"])
    bloque("Clubes sin liga y sus probabilidades",
           ["Los clubes marcados en rojo (" + ", ".join(e["equipo"] for e in doc["equipos"] if e["sin_liga"]) + ") no tienen liga nacional en Football-Data. "
            "Su Elo parte de un nivel 'sin liga' (60 puntos por debajo de la media de las ligas) y solo se corrige con sus partidos europeos, así que su valor es más incierto; "
            "interpreta sus probabilidades con más cautela."])
    bloque("Validación", [doc["validacion"]["texto"],
                          "Con solo dos temporadas del formato nuevo (72 equipos-temporada) la validación tiene muy poca potencia estadística. Informe completo: docs/champions/validacion_champions.md."])
    bloque("Fuentes y licencia", [ATRIB, "Ligas nacionales: Football-Data.co.uk. Resultados europeos y ligas españolas: base de datos local del proyecto (footballcsv/openfootball, CC0)."])
    ws.sheet_view.showGridLines = False


def construir(prod: dict, res: dict, doc: dict, ruta: Path = C.EXCEL_SALIDA, fotos: dict | None = None, pp: dict | None = None) -> Path:
    """fotos: {jornada: doc} guardadas por champions/jornadas.py. pp: instantaneas.por_puntos (si falta, se calcula con menos simulaciones)."""
    from . import excel_jornadas as XJ
    from . import instantaneas as INS
    from . import jornadas as J
    fotos = J.cargar() if fotos is None else fotos
    wb = Workbook()
    wb.remove(wb.active)
    ahora = dt.datetime.now()
    hoy = J.foto(prod, res, None, prod["meta"]["ultimo_resultado"] or str(ahora.date()), doc["n_simulaciones"], doc["semilla"],
                 max((f["fecha_corte"] for f in fotos.values()), default=None))
    vistas = XJ.hacer_vistas(fotos, hoy, ahora.date())
    ult_dj, rango, filas_dj = XJ.datos_jornadas(wb, vistas)
    ult_dc = XJ.datos_clasif(wb, vistas, prod["wiki_df"], filas_dj)
    ult_dv, ancho = XJ.datos_viene(wb, prod)
    XJ.resumen(wb, vistas, rango, ult_dj, ult_dc, ult_dv, ancho, [a for a in doc["avisos"] if "Incertidumbre" not in a],
               prod["meta"]["ultimo_resultado"], "Estado de la validación: " + doc["validacion"]["texto"])
    _resumen(wb, doc)
    XJ.fase_liga(wb, vistas, rango, ult_dj)
    XJ.cambios_hoja(wb, vistas)
    XJ.puntos_necesarios(wb, prod, pp or INS.por_puntos(prod["torneo"], lotes=4))
    XJ.equipo_hoja(wb, vistas, prod, doc, ult_dj, ult_dv)
    XJ.rendimiento(wb, vistas, prod)
    _calendario(wb, doc, prod, res)
    _espanoles(wb, doc)
    _cuadro(wb, doc)
    CAL.hoja(wb, prod)
    _ayuda(wb, doc)
    datos_h = ["Datos_jornadas", "Datos_listas", "Datos_clasif", "Datos_viene", "Datos_cambios", "Datos_puntos", "Datos_equipo"]
    orden = ["Resumen", "Cambios", "Fase de liga", "Puntos necesarios", "Equipo", "Rendimiento", "Probabilidades", "Calendario pendiente", "Españoles",
             "Cuadro", CAL.HOJA, "Ayuda"] + datos_h
    wb._sheets = [wb[n] for n in orden]
    for n in datos_h:
        wb[n].sheet_properties.tabColor = "A6A6A6"
    wb["Resumen"].sheet_properties.tabColor = OSCURO
    wb["Cambios"].sheet_properties.tabColor = OSCURO
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = ws.title.startswith("Datos")
    wb.active = 0
    wb.calculation.fullCalcOnLoad = True
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp.xlsx")
    wb.save(tmp)
    try:
        os.replace(tmp, ruta)
        return ruta
    except PermissionError:
        alt = ruta.with_name(f"{ruta.stem}_{dt.datetime.now():%Y%m%d_%H%M%S}{ruta.suffix}")
        os.replace(tmp, alt)
        return alt
