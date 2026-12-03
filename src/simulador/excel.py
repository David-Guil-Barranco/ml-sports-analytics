"""Excel del simulador (openpyxl, sin macros): resumen por división, posiciones, partidos clave, calendario, ficha de equipo y ayuda.

Solo presentación: las probabilidades vienen de las simulaciones (liga.py) y no se recalculan aquí. Los nombres de equipo se muestran
con el diccionario `nombres_equipos.json`; las claves internas (y el JSON del dashboard) no cambian.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule, DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

from .config import EXCEL_SALIDA, NOMBRES, RESUMEN_VALIDACION
from .historial import (TOP, TOP_DESTACADOS, UMBRAL_PP, UMBRAL_PUNTOS, ZONAS_EXCEL, cambios, pares_cambios, prob_zona, puesto_medio,
                        vistas)

RUTA_NOMBRES = Path(__file__).with_name("nombres_equipos.json")

# Categorías excluyentes (suman 100 %): (etiqueta, desde, hasta, color)
EXCLUSIVAS = {
    "SP1": [("Título", 1, 1, "1B5E20"), ("Champions (2º-4º)", 2, 4, "43A047"), ("Europa League / Conference (5º-7º)", 5, 7, "AED581"),
            ("Zona media (8º-17º)", 8, 17, "CFD8DC"), ("Descenso (18º-20º)", 18, 20, "C62828")],
    "SP2": [("Ascenso directo (1º-2º)", 1, 2, "1B5E20"), ("Playoff (3º-6º)", 3, 6, "90A4AE"), ("Zona media (7º-18º)", 7, 18, "CFD8DC"),
            ("Descenso (19º-22º)", 19, 22, "C62828")],
}
OSCUROS = ("1B5E20", "43A047", "C62828")
COLOR_TIPO = {"bueno": "63BE7B", "malo": "F8696B", "neutro": "8EA9DB"}
OSCURO = "1F3864"
BANDA = "F5F7FA"
FUENTE = "Calibri"
CAB = PatternFill("solid", fgColor=OSCURO)
FINO = Side(style="thin", color="D0D5DD")
BORDE = Border(left=FINO, right=FINO, top=FINO, bottom=FINO)
PCT1 = "0.0%"
PCT_OCULTA = '[<0.0005]"–";0.0%'
PCT_MAPA = '[<0.005]"";0%'


# ------------------------------------------------------------------ nombres
@lru_cache(maxsize=1)
def _diccionario() -> dict:
    return json.loads(RUTA_NOMBRES.read_text(encoding="utf-8"))["nombres"]


def nombre(clave: str) -> str:
    """Nombre completo para mostrar (clave interna -> nombre). Falla con un mensaje claro si falta."""
    d = _diccionario()
    if clave not in d:
        raise ValueError(f"Falta el nombre para mostrar de «{clave}» en {RUTA_NOMBRES}.")
    return d[clave]


def comprobar_nombres(divs: dict) -> None:
    """Falla antes de escribir nada si algún equipo no tiene nombre para mostrar o si dos equipos acabarían con el mismo nombre."""
    d = _diccionario()
    todos = sorted({e for liga, _ in divs.values() for e in liga.equipos})
    faltan = [e for e in todos if e not in d]
    if faltan:
        raise ValueError("Faltan nombres para mostrar en el Excel. Añade estas claves internas a src/simulador/nombres_equipos.json "
                         f"(clave -> nombre completo con tildes): {', '.join(faltan)}.")
    vistos: dict = {}
    for e in todos:
        if d[e] in vistos:
            raise ValueError(f"Nombre repetido en nombres_equipos.json: «{d[e]}» para {vistos[d[e]]} y {e}.")
        vistos[d[e]] = e


# ------------------------------------------------------------------ utilidades de formato
def _f(**kw) -> Font:
    return Font(name=FUENTE, size=kw.pop("size", 10), **kw)


def _celda(ws, r, c, v=None, fmt=None, bold=False, fill=None, color=None, h=None, size=10, borde=True, wrap=False, italic=False):
    x = ws.cell(r, c, v)
    x.font = _f(bold=bold, color=color, size=size, italic=italic)
    if fmt:
        x.number_format = fmt
    if fill:
        x.fill = PatternFill("solid", fgColor=fill)
    if h or wrap:
        x.alignment = Alignment(horizontal=h, vertical="center", wrap_text=wrap)
    else:
        x.alignment = Alignment(vertical="center")
    if borde:
        x.border = BORDE
    return x


def _cabecera(ws, fila, textos, anchos=None, col0=1, alto=32):
    for j, t in enumerate(textos, col0):
        c = ws.cell(fila, j, t)
        c.fill, c.font, c.border = CAB, _f(bold=True, color="FFFFFF"), BORDE
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    if anchos:
        for j, a in enumerate(anchos, col0):
            ws.column_dimensions[L(j)].width = a
    ws.row_dimensions[fila].height = alto


def _titulo(ws, texto, sub=None):
    ws["A1"] = texto
    ws["A1"].font = _f(bold=True, size=16, color=OSCURO)
    ws.row_dimensions[1].height = 24
    if sub:
        ws["A2"] = sub
        ws["A2"].font = _f(italic=True, color="595959")


def _fecha(x):
    t = pd.to_datetime(x, errors="coerce")
    return None if pd.isna(t) else t.date()


def _sin_solape(ch) -> None:
    """Que el título y la leyenda no se dibujen encima de las barras."""
    ch.title.overlay = False
    ch.legend.overlay = False
    for ax in (ch.x_axis, ch.y_axis):
        if ax.title is not None:
            ax.title.overlay = False


def _fmt_pct_texto(x) -> str:
    return f"{100 * float(x):.0f} %"


def _estado_validacion() -> str:
    if RESUMEN_VALIDACION.exists():
        try:
            r = json.loads(RESUMEN_VALIDACION.read_text(encoding="utf-8"))
            return r.get("texto_estado", "Validación retrospectiva ejecutada: ver docs/simulador/validacion_simulador.md.")
        except ValueError:
            pass
    return "Validación retrospectiva todavía no ejecutada (python -m simulador.validar)."


def _categoria(cod: str, puesto: int):
    for k, (_, a, b, col) in enumerate(EXCLUSIVAS[cod]):
        if a <= puesto <= b:
            return k, col
    return None, None


# ------------------------------------------------------------------ libro
def construir(divs: dict, metas: dict, n_sims: int, semilla: int, ruta: Path = EXCEL_SALIDA, fotos: dict | None = None,
              hoy_docs: dict | None = None) -> Path:
    """divs: {codigo: (liga, resultado)} de hoy. fotos: {(codigo, jornada): doc} guardadas por simulador/jornadas.py.
    hoy_docs: {codigo: doc} de la simulación de hoy (si falta, se construye sin los partidos desde la última jornada)."""
    from .jornadas import foto
    comprobar_nombres(divs)
    fotos = fotos or {}
    wb = Workbook()
    try:
        wb._named_styles["Normal"].font = _f()
    except Exception:  # pragma: no cover - solo estética
        pass
    wb.remove(wb.active)
    ahora = dt.datetime.now()
    vistas_div = {}
    for cod, (liga, res) in divs.items():
        hoy = (hoy_docs or {}).get(cod) or foto(liga, res, cod, None, None, metas.get(cod, {}), n_sims, semilla, None)
        vistas_div[cod] = vistas(cod, {j: d for (c, j), d in fotos.items() if c == cod}, hoy, ahora.date())
    ult_dj, rangos = _datos_jornadas(wb, vistas_div)
    dz = wb.create_sheet("Datos_zonas")
    fila_dz = 1
    for cod, (liga, res) in divs.items():
        _resumen(wb, dz, fila_dz, cod, liga.n, vistas_div[cod], rangos[cod], ult_dj, metas.get(cod, {}), ahora)
        fila_dz += liga.n + 3
    _cambios(wb, vistas_div)
    _posiciones(wb, divs)
    _partidos_clave(wb, divs)
    _calendario(wb, divs)
    filas_pos, filas_cal = _datos_selector(divs)
    _hoja_equipo(wb, filas_pos, filas_cal)
    _hoja_ayuda(wb, divs, metas, n_sims, semilla, ahora)
    dz.cell(1, 12, "Datos auxiliares de las gráficas de las hojas Resumen (no editar).").font = _f(italic=True, color="7F7F7F")
    datos_h = ["Datos_zonas", "Datos_posiciones", "Datos_calendario", "Datos_jornadas", "Datos_cambios", "Datos_listas"]
    orden = ["Resumen " + NOMBRES[c] for c in divs] + ["Cambios", "Posiciones", "Partidos clave", "Calendario", "Equipo", "Ayuda"] + datos_h
    wb._sheets = [wb[n] for n in orden]
    for n in datos_h:
        wb[n].sheet_properties.tabColor = "A6A6A6"
    for n in orden[:len(divs) + 1]:
        wb[n].sheet_properties.tabColor = OSCURO
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = ws.title.startswith("Datos")
    wb.active = 0
    wb.calculation.fullCalcOnLoad = True
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp.xlsx")
    wb.save(tmp)
    os.replace(tmp, ruta)
    return ruta


# ------------------------------------------------------------------ datos por jornada (selector)
FILA_CAB = 7          # cabecera de la tabla de las hojas Resumen
COL_AUX = 26          # columna Z (oculta): fila de la situación elegida en Datos_jornadas
NZ = 5                # columnas de zonas en Datos_jornadas (I:M)
NEXC = 5              # columnas de categorías excluyentes (N:R)


def _datos_jornadas(wb, vistas_div: dict) -> tuple[int, dict]:
    """Hoja Datos_jornadas (una fila por situación, división y orden) y Datos_listas (etiquetas de las listas desplegables).

    Devuelve (última fila de Datos_jornadas, {cod: (rango de etiquetas, rango de descripciones)})."""
    dj = wb.create_sheet("Datos_jornadas")
    cab = ["Clave", "Equipo", "Puesto actual", "Partidos jugados", "Puntos", "Puntos esperados", "Puesto medio", "Franja"] + \
          [f"Zona {k}" for k in range(1, NZ + 1)] + [f"Categoría {k}" for k in range(1, NEXC + 1)]
    _cabecera(dj, 1, cab, None, alto=30)
    dj.column_dimensions["A"].width = 46
    dj.column_dimensions["B"].width = 28
    r = 1
    for cod, lista in vistas_div.items():
        zonas = ZONAS_EXCEL[cod]
        for v in lista:
            eqs = v["doc"]["equipos"]
            for i, eq in enumerate(sorted(eqs, key=lambda e: (puesto_medio(e), e["puesto"])), 1):
                r += 1
                fila = [f"{cod}|{v['etiqueta']}|{i}", nombre(eq["equipo"]), eq["puesto"], eq["pj"], eq["puntos"],
                        round(eq["puntos_esperados"], 1), round(puesto_medio(eq), 1), (_categoria(cod, eq["puesto"])[0] or 0) + 1]
                fila += [prob_zona(eq, z) for z in zonas] + [""] * (NZ - len(zonas))
                fila += [float(sum(eq["posiciones"][a - 1:b])) for _, a, b, _ in EXCLUSIVAS[cod]] + [0.0] * (NEXC - len(EXCLUSIVAS[cod]))
                for c, x in enumerate(fila, 1):
                    dj.cell(r, c, x)
    dl = wb.create_sheet("Datos_listas")
    rangos = {}
    for k, (cod, lista) in enumerate(vistas_div.items()):
        c = 1 + 3 * k
        _cabecera(dl, 1, [f"Situación ({NOMBRES[cod]})", "Descripción"], [40, 100], col0=c, alto=30)
        for i, v in enumerate(lista, 2):
            dl.cell(i, c, v["etiqueta"])
            dl.cell(i, c + 1, v["descripcion"])
        u = len(lista) + 1
        rangos[cod] = (f"Datos_listas!${L(c)}$2:${L(c)}${u}", f"Datos_listas!${L(c + 1)}$2:${L(c + 1)}${u}")
    return max(r, 2), rangos


def _selector(ws, fila, texto, valor, rango_lista, ancho_hasta=8):
    _celda(ws, fila, 2, texto, bold=True, fill="D9E1F2", h="right")
    ws.merge_cells(start_row=fila, start_column=3, end_row=fila, end_column=ancho_hasta)
    sel = _celda(ws, fila, 3, valor, bold=True, fill="FFF2CC", size=12)
    for c in range(4, ancho_hasta + 1):
        ws.cell(fila, c).fill = PatternFill("solid", fgColor="FFF2CC")
        ws.cell(fila, c).border = BORDE
    dv = DataValidation(type="list", formula1="=" + rango_lista, allow_blank=False, showErrorMessage=True,
                        errorTitle="Valor no válido", error="Elige un valor de la lista desplegable.")
    ws.add_data_validation(dv)
    dv.add(f"C{fila}")
    ws.row_dimensions[fila].height = 22
    return sel


# ------------------------------------------------------------------ resumen por división
def _resumen(wb, dz, r0, cod, n, vistas_cod, rango, ult_dj, meta, ahora):
    """Hoja Resumen con lista desplegable: todo sale de Datos_jornadas según la situación elegida en C2."""
    ws = wb.create_sheet("Resumen " + NOMBRES[cod])
    hoja = f"'Resumen {NOMBRES[cod]}'"
    _titulo(ws, f"{NOMBRES[cod]} 2026/27: cómo puede acabar la temporada")
    _selector(ws, 2, "Situación ▸", vistas_cod[0]["etiqueta"], rango[0], 9)
    ws["B3"] = f'=IFERROR(INDEX({rango[1]},MATCH($C$2,{rango[0]},0)),"")'
    ws["B3"].font = _f(italic=True, color="404040")
    avisos = list(meta.get("avisos") or [])
    if avisos:
        ws["B4"] = "AVISO (simulación de hoy): " + " ".join(avisos)
        ws["B4"].font = _f(bold=True, color="7F3F00")
        for c in range(2, 12):
            ws.cell(4, c).fill = PatternFill("solid", fgColor="FFE699")
    elif meta.get("ultimo_resultado"):
        ws["B4"] = f"Datos al día: último resultado en la base de datos el {_fecha(meta.get('ultimo_resultado')):%d/%m/%Y}."
        ws["B4"].font = _f(color="2E7D32")
    zonas = ZONAS_EXCEL[cod]
    _celda(ws, 5, 2, "Color de la franja = zona según la clasificación de ese momento:", borde=False, italic=True, color="595959")
    for k, (etq, a, b, col) in enumerate(EXCLUSIVAS[cod]):
        _celda(ws, 5, 7 + k, etq, fill=col, color="FFFFFF" if col in OSCUROS else "263238", h="center", size=8, wrap=True, bold=True)
    ws.row_dimensions[5].height = 30
    h = FILA_CAB
    cab = ["", "Equipo", "Puesto", "Puntos", "Puntos esperados al final", "Puesto medio esperado"] + [z[1] for z in zonas]
    _cabecera(ws, h, cab, [2.5, 28, 9, 9, 12, 12] + [15] * len(zonas), alto=44)
    rj = f"Datos_jornadas!$A$2:$A${ult_dj}"
    aux = L(COL_AUX)
    for i in range(1, n + 1):
        r = h + i
        ws.cell(r, COL_AUX, f'=IFERROR(MATCH("{cod}|"&$C$2&"|{i}",{rj},0),"")')

        def val(col):
            return f'=IF(ISNUMBER(${aux}{r}),INDEX(Datos_jornadas!${L(col)}$2:${L(col)}${ult_dj},${aux}{r}),"")'
        fondo = BANDA if i % 2 == 0 else None
        _celda(ws, r, 1, val(8), borde=False, h="center")
        _celda(ws, r, 2, val(2), fill=fondo, bold=True)
        _celda(ws, r, 3, val(3), fmt="0", fill=fondo, h="center")
        _celda(ws, r, 4, val(5), fmt="0", fill=fondo, h="center")
        _celda(ws, r, 5, val(6), fmt="0.0", fill=fondo, h="center")
        _celda(ws, r, 6, val(7), fmt="0.0", fill=fondo, h="center")
        for j in range(len(zonas)):
            _celda(ws, r, 7 + j, val(9 + j), fmt=PCT_OCULTA, fill=fondo, h="right")
    ult = h + n
    ws.column_dimensions[aux].hidden = True
    for k, (_, _, _, col) in enumerate(EXCLUSIVAS[cod], 1):
        ws.conditional_formatting.add(f"A{h + 1}:A{ult}", FormulaRule(formula=[f"$A{h + 1}={k}"], fill=PatternFill("solid", bgColor=col),
                                                                     font=Font(color=col)))
    for j, z in enumerate(zonas):
        rng = f"{L(7 + j)}{h + 1}:{L(7 + j)}{ult}"
        ws.conditional_formatting.add(rng, DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1,
                                                       color=COLOR_TIPO[z[4]], showValue=True))
    ws.conditional_formatting.add(f"F{h + 1}:F{ult}", ColorScaleRule(start_type="min", start_color="C6E7CF", mid_type="percentile", mid_value=50,
                                                                    mid_color="FFFFFF", end_type="max", end_color="F4C7C3"))
    ws.freeze_panes = f"C{h + 1}"
    ws.cell(ult + 2, 2, "Cada barra es la probabilidad (0-100 %) de que el equipo acabe en esa zona. «–» = menos de 0,05 %. "
                        "Elige en la celda amarilla de arriba la situación que quieres ver: hoy o tras cualquier jornada ya jugada.").font = _f(italic=True, color="595959")
    if cod == "SP2":
        ws.cell(ult + 3, 2, "El playoff (3º-6º) no cambia la clasificación de liga: «Ascenso vía playoff» es la probabilidad de ascender ganándolo.").font = _f(italic=True, color="595959")
    # --- datos de las gráficas: enlazados a la situación elegida (mismo orden que la tabla)
    exc = EXCLUSIVAS[cod]
    _cabecera(dz, r0, ["Equipo"] + [e[0] for e in exc], None, alto=30)
    _cabecera(dz, r0, ["Equipo", "Puntos", "Puntos esperados al final"], None, col0=8, alto=30)
    for i in range(1, n + 1):
        r, rr = r0 + i, h + i
        ref = f"{hoja}!${aux}${rr}"
        dz.cell(r, 1, f"={hoja}!B{rr}")
        for j in range(len(exc)):
            col = L(14 + j)
            dz.cell(r, 2 + j, f"=IF(ISNUMBER({ref}),INDEX(Datos_jornadas!${col}$2:${col}${ult_dj},{ref}),0)").number_format = PCT1
        dz.cell(r, 8, f"={hoja}!B{rr}")
        dz.cell(r, 9, f"=N({hoja}!D{rr})")
        dz.cell(r, 10, f"=N({hoja}!E{rr})")
    dz.column_dimensions["A"].width = dz.column_dimensions["H"].width = 28
    for c in "BCDEFIJ":
        dz.column_dimensions[c].width = 16
    # --- gráfica 1: barras apiladas por zona
    ch = BarChart()
    ch.type, ch.grouping, ch.overlap, ch.gapWidth = "bar", "percentStacked", 100, 35
    ch.title = f"{NOMBRES[cod]}: probabilidad de cada zona por equipo (situación elegida)"
    ch.add_data(Reference(dz, min_col=2, max_col=1 + len(exc), min_row=r0, max_row=r0 + n), titles_from_data=True)
    ch.set_categories(Reference(dz, min_col=1, min_row=r0 + 1, max_row=r0 + n))
    for s, (_, _, _, col) in zip(ch.series, exc):
        s.graphicalProperties.solidFill = col
        s.graphicalProperties.line.solidFill = "FFFFFF"
    ch.x_axis.title = "Equipo (ordenado por puesto medio esperado)"
    ch.y_axis.title = "Probabilidad (%)"
    ch.x_axis.scaling.orientation = "maxMin"
    ch.y_axis.crosses = "max"
    ch.y_axis.number_format = "0%"
    ch.x_axis.delete = ch.y_axis.delete = False
    ch.legend.position = "b"
    _sin_solape(ch)
    ch.height, ch.width = 0.62 * n + 5, 30
    fila_g1 = ult + 5
    ws.add_chart(ch, f"B{fila_g1}")
    # --- gráfica 2: puntos de ese momento vs esperados
    ch2 = BarChart()
    ch2.type, ch2.grouping, ch2.gapWidth = "bar", "clustered", 50
    ch2.title = f"{NOMBRES[cod]}: puntos y puntos esperados al final (situación elegida)"
    ch2.add_data(Reference(dz, min_col=9, max_col=10, min_row=r0, max_row=r0 + n), titles_from_data=True)
    ch2.set_categories(Reference(dz, min_col=8, min_row=r0 + 1, max_row=r0 + n))
    for s, col in zip(ch2.series, ("8EA9DB", OSCURO)):
        s.graphicalProperties.solidFill = col
        s.dLbls = DataLabelList()
        s.dLbls.showVal = True
        for a in ("showSerName", "showCatName", "showLegendKey", "showPercent"):
            setattr(s.dLbls, a, False)
    ch2.x_axis.title = "Equipo (ordenado por puesto medio esperado)"
    ch2.y_axis.title = "Puntos"
    ch2.x_axis.scaling.orientation = "maxMin"
    ch2.y_axis.crosses = "max"
    ch2.x_axis.delete = ch2.y_axis.delete = False
    ch2.legend.position = "b"
    _sin_solape(ch2)
    ch2.height, ch2.width = 0.85 * n + 5, 30
    ws.add_chart(ch2, f"B{fila_g1 + int(ch.height / 0.5) + 2}")
    ws.sheet_view.zoomScale = 100


# ------------------------------------------------------------------ cambios entre jornadas
NZF = 4               # zonas de la ficha de equipo (hoja Equipo)
NBLOQ = 5             # bloques de zonas + puntos esperados


def _cambios(wb, vistas_div: dict):
    """Hoja «Cambios» (lista desplegable de jornadas) y Datos_cambios (una fila por jornada, bloque y fila)."""
    dc = wb.create_sheet("Datos_cambios")
    _cabecera(dc, 1, ["Clave", "Equipo", "Antes", "Ahora", "Cambio", "Puesto", "Puntos", "Resultados", "Zona"], None, alto=30)
    dc.column_dimensions["A"].width = 50
    lista = []
    r = 1
    for cod, vistas_cod in vistas_div.items():
        for par in pares_cambios(cod, vistas_cod):
            etq = f"{NOMBRES[cod]} · {par['etiqueta_corta']}"
            lista.append((etq, par["descripcion"]))
            c = cambios(par["antes"], par["despues"], cod, nombre)

            def fila(clave, f, zona=""):
                nonlocal r
                r += 1
                vals = [clave, f["equipo"], f["antes"], f["despues"], f["cambio"], f"{f['puesto_antes']}º → {f['puesto_despues']}º",
                        f"{f['puntos_antes']} → {f['puntos_despues']}", f["resultados"], zona]
                for k, x in enumerate(vals, 1):
                    dc.cell(r, k, x)

            for k, f in enumerate(c["destacados"], 1):
                fila(f"{etq}|0|{k}", f, f["zona"])
            for b, bl in enumerate(c["bloques"], 1):
                r += 1
                unidad = "puntos porcentuales" if bl["unidad"] == "pp" else "puntos"
                dc.cell(r, 1, f"{etq}|{b}|0")
                dc.cell(r, 2, f"{bl['titulo']} (cambio en {unidad})")
                umbral = "3 puntos porcentuales" if bl["unidad"] == "pp" else "1 punto"
                for base, filas, verbo in ((0, bl["subidas"], "sube"), (TOP, bl["bajadas"], "baja")):
                    if not filas:
                        r += 1
                        dc.cell(r, 1, f"{etq}|{b}|{base + 1}")
                        dc.cell(r, 2, f"Ningún equipo {verbo} {umbral} o más")
                    for k, f in enumerate(filas, base + 1):
                        fila(f"{etq}|{b}|{k}", f)
    ult = max(r, 2)
    dl = wb["Datos_listas"]
    c = 1 + 3 * len(vistas_div)
    _cabecera(dl, 1, ["Jornada (cambios)", "Descripción"], [40, 100], col0=c, alto=30)
    for i, (e, d) in enumerate(lista, 2):
        dl.cell(i, c, e)
        dl.cell(i, c + 1, d)
    rl = f"Datos_listas!${L(c)}$2:${L(c)}${max(len(lista) + 1, 2)}"
    rd = f"Datos_listas!${L(c + 1)}$2:${L(c + 1)}${max(len(lista) + 1, 2)}"

    ws = wb.create_sheet("Cambios")
    _titulo(ws, "Cambios de la jornada: qué equipos han ganado o perdido más opciones")
    for col, a in zip("ABCDEFGH", (5, 28, 11, 11, 11, 13, 12, 70)):
        ws.column_dimensions[col].width = a
    if not lista:
        ws["B3"] = ("Todavía no hay jornadas guardadas para comparar. La tarea diaria de GitHub guarda una simulación cada vez que "
                    "termina una jornada (carpeta data/simulador/jornadas_2026_27).")
        ws["B3"].font = _f(italic=True, color="7F3F00")
        return
    _selector(ws, 2, "Jornada ▸", lista[0][0], rl, 8)
    ws["B3"] = f'=IFERROR(INDEX({rd},MATCH($C$2,{rl},0)),"")'
    ws["B3"].font = _f(italic=True, color="404040")
    ws["B4"] = (f"Solo aparecen los cambios de {round(100 * UMBRAL_PP)} puntos porcentuales o más ({UMBRAL_PUNTOS:.0f} punto en los puntos "
                "esperados): por debajo puede ser ruido de la simulación. El cambio suma el efecto de los resultados y el de las nuevas "
                "probabilidades de los partidos que quedan (ver Ayuda).")
    ws["B4"].font = _f(italic=True, color="595959")
    rc = f"Datos_cambios!$A$2:$A${ult}"
    aux = L(COL_AUX)

    def fila_datos(r, clave_formula, cols):
        ws.cell(r, COL_AUX, f'=IFERROR(MATCH($C$2&"{clave_formula}",{rc},0),"")')
        for c, (col_dc, fmt, h) in cols.items():
            fx = f'=IF(ISNUMBER(${aux}{r}),INDEX(Datos_cambios!${col_dc}$2:${col_dc}${ult},${aux}{r})&"","")'
            if col_dc == "E":
                fx = f'=IF(ISNUMBER(${aux}{r}),IF(INDEX(Datos_cambios!$E$2:$E${ult},${aux}{r})="","",INDEX(Datos_cambios!$E$2:$E${ult},${aux}{r})),"")'
            _celda(ws, r, c, fx, fmt=fmt, h=h, wrap=(c == 8))

    r = 6
    ws.cell(r, 2, "Lo más destacado").font = _f(bold=True, size=13, color=OSCURO)
    _cabecera(ws, r + 1, ["", "Equipo", "Antes", "Ahora", "Cambio (pp)", "Zona", "", "Resultados de la jornada"], alto=30)
    ws.merge_cells(start_row=r + 1, start_column=6, end_row=r + 1, end_column=7)
    for k in range(1, TOP_DESTACADOS + 1):
        rr = r + 1 + k
        fila_datos(rr, f"|0|{k}", {2: ("B", None, None), 3: ("C", None, "center"), 4: ("D", None, "center"),
                                   5: ("E", "+0.0;-0.0;0.0", "center"), 6: ("I", None, None), 8: ("H", None, None)})
        ws.merge_cells(start_row=rr, start_column=6, end_row=rr, end_column=7)
        ws.row_dimensions[rr].height = 30
    filas_cambio = [f"E{r + 2}:E{r + 1 + TOP_DESTACADOS}"]
    r = r + 2 + TOP_DESTACADOS + 1
    for b in range(1, NBLOQ + 1):
        ws.cell(r, COL_AUX, f'=IFERROR(MATCH($C$2&"|{b}|0",{rc},0),"")')
        x = ws.cell(r, 2, f'=IF(ISNUMBER(${aux}{r}),INDEX(Datos_cambios!$B$2:$B${ult},${aux}{r}),"")')
        x.font = _f(bold=True, size=13, color=OSCURO)
        ws.row_dimensions[r].height = 22
        _cabecera(ws, r + 1, ["", "Equipo", "Antes", "Ahora", "Cambio", "Puesto", "Puntos", "Resultados de la jornada"], alto=30)
        for k in range(1, 2 * TOP + 1):
            rr = r + 1 + k
            _celda(ws, rr, 1, f'=IF(ISNUMBER(E{rr}),IF(E{rr}>0,"▲","▼"),"")', h="center", color="2E7D32" if k <= TOP else "C62828", bold=True)
            fila_datos(rr, f"|{b}|{k}", {2: ("B", None, None), 3: ("C", None, "center"), 4: ("D", None, "center"),
                                         5: ("E", "+0.0;-0.0;0.0", "center"), 6: ("F", None, "center"), 7: ("G", None, "center"),
                                         8: ("H", None, None)})
            if k == TOP + 1:
                for c in range(1, 9):
                    x = ws.cell(rr, c)
                    x.border = Border(left=x.border.left, right=x.border.right, bottom=x.border.bottom, top=Side(style="medium", color="263238"))
        filas_cambio.append(f"E{r + 2}:E{r + 1 + 2 * TOP}")
        r += 2 * TOP + 4
    for rng in filas_cambio:
        c0 = rng.split(":")[0]
        ws.conditional_formatting.add(rng, FormulaRule(formula=[f"AND(ISNUMBER({c0}),{c0}>0)"], font=Font(name=FUENTE, size=10, bold=True, color="2E7D32"),
                                                       fill=PatternFill("solid", bgColor="E2F0D9")))
        ws.conditional_formatting.add(rng, FormulaRule(formula=[f"AND(ISNUMBER({c0}),{c0}<0)"], font=Font(name=FUENTE, size=10, bold=True, color="C62828"),
                                                       fill=PatternFill("solid", bgColor="FBE2E0")))
    ws.column_dimensions[aux].hidden = True
    ws.freeze_panes = "A5"


# ------------------------------------------------------------------ posiciones (mapa de calor)
def _posiciones(wb, divs):
    ws = wb.create_sheet("Posiciones")
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = ws.column_dimensions["C"].width = 9
    maxn = max(l.n for l, _ in divs.values())
    for j in range(maxn):
        ws.column_dimensions[L(4 + j)].width = 6.5
    _titulo(ws, "Probabilidad de acabar en cada puesto", "Cada fila suma 100 %. Las celdas con menos de 0,5 % se dejan en blanco. Las líneas verticales separan las zonas.")
    r = 4
    for cod, (liga, res) in divs.items():
        n = liga.n
        t = liga.tabla_actual(np.random.default_rng(0))
        P = res.posiciones()
        pe = res.puntos_esperados()
        pm = (P * np.arange(1, n + 1)).sum(1)
        ws.cell(r, 1, NOMBRES[cod]).font = _f(bold=True, size=13, color=OSCURO)
        banda, cab = r + 1, r + 2
        for etq, a, b, col in EXCLUSIVAS[cod]:
            if b > a:
                ws.merge_cells(start_row=banda, start_column=3 + a, end_row=banda, end_column=3 + b)
            x = ws.cell(banda, 3 + a, etq)
            x.fill = PatternFill("solid", fgColor=col)
            x.font = _f(bold=True, size=8, color="FFFFFF" if col in OSCUROS else "263238")
            x.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True, shrink_to_fit=(a == b))
            for j in range(a, b + 1):
                ws.cell(banda, 3 + j).fill = PatternFill("solid", fgColor=col)
        ws.row_dimensions[banda].height = 28
        _cabecera(ws, cab, ["Equipo", "Puntos actuales", "Puntos esperados"] + [f"{j}º" for j in range(1, n + 1)], alto=30)
        inicios = {a for _, a, _, _ in EXCLUSIVAS[cod]}
        for i, e in enumerate(np.argsort(pm, kind="stable")):
            rr = cab + 1 + i
            fondo = BANDA if i % 2 else None
            _celda(ws, rr, 1, nombre(liga.equipos[e]), bold=True, fill=fondo)
            _celda(ws, rr, 2, int(t["pts"][e]), fmt="0", h="center", fill=fondo)
            _celda(ws, rr, 3, round(float(pe[e]), 1), fmt="0.0", h="center", fill=fondo)
            for j in range(n):
                _celda(ws, rr, 4 + j, float(P[e, j]), fmt=PCT_MAPA, h="center")
        ult = cab + n
        for rr in range(banda, ult + 1):
            for a in inicios:
                x = ws.cell(rr, 3 + a)
                x.border = Border(left=Side(style="medium", color="263238"), right=x.border.right, top=x.border.top, bottom=x.border.bottom)
        rng = f"D{cab + 1}:{L(3 + n)}{ult}"
        ws.conditional_formatting.add(rng, ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF", mid_type="num", mid_value=0.2,
                                                         mid_color="9BD3A8", end_type="num", end_value=0.7, end_color="1B7F3B"))
        ws.conditional_formatting.add(rng, CellIsRule(operator="lessThan", formula=["0.02"], font=Font(name=FUENTE, size=10, color="9E9E9E")))
        r = ult + 3
    ws.freeze_panes = "D4"


# ------------------------------------------------------------------ partidos clave
def _frase(loc, vis, eq, zona, pl, pe_, pv):
    lab = [f"gana {nombre(loc)}", "empatan", f"gana {nombre(vis)}"]
    v = [pl, pe_, pv]
    mx, mn = int(np.argmax(v)), int(np.argmin(v))
    return (f"Probabilidad de «{zona}» de {nombre(eq)}: {_fmt_pct_texto(v[mx])} si {lab[mx]}; "
            f"{_fmt_pct_texto(v[mn])} si {lab[mn]}.")


def _partidos_clave(wb, divs):
    ws = wb.create_sheet("Partidos clave")
    _titulo(ws, "Partidos clave: los que más mueven las opciones",
            "Para cada división, los 25 partidos pendientes cuyo resultado más cambia la probabilidad de una zona. Es una asociación en las simulaciones, no una causa.")
    h = 4
    _cabecera(ws, h, ["División", "Jornada", "Fecha", "Local", "Visitante", "P(1)", "P(X)", "P(2)", "Fuente de p", "Equipo afectado", "Zona",
                      "Impacto (puntos porcentuales)", "Qué cambia"],
              [10, 9, 11, 26, 26, 8, 8, 8, 11, 26, 11, 17, 78], alto=36)
    filas = []
    for cod, (liga, res) in divs.items():
        pc = res.partidos_clave(25)
        if pc.empty:
            continue
        idx = {(r.local_id, r.visitante_id): r for r in liga.pend.itertuples(index=False)}
        for f in pc.itertuples(index=False):
            p = idx[(f.local, f.visitante)]
            filas.append((f.oscilacion_pp, [NOMBRES[cod], f.jornada, _fecha(f.fecha), nombre(f.local), nombre(f.visitante), float(p.p1), float(p.pX),
                                            float(p.p2), p.fuente, nombre(f.equipo_afectado), f.zona, round(float(f.oscilacion_pp), 1),
                                            _frase(f.local, f.visitante, f.equipo_afectado, f.zona, f.P_si_gana_local, f.P_si_empate,
                                                   f.P_si_gana_visitante)]))
    filas.sort(key=lambda x: -x[0])
    for i, (_, vals) in enumerate(filas):
        r = h + 1 + i
        for j, v in enumerate(vals, 1):
            fmt = {3: "dd/mm/yyyy", 6: "0%", 7: "0%", 8: "0%", 12: "0.0"}.get(j)
            _celda(ws, r, j, v, fmt=fmt, h="center" if j in (1, 2, 3, 6, 7, 8, 9, 11) else None, wrap=(j == 13), bold=(j == 10))
        ws.row_dimensions[r].height = 30
    ult = h + max(len(filas), 1)
    if filas:
        ws.conditional_formatting.add(f"L{h + 1}:L{ult}", DataBarRule(start_type="num", start_value=0, end_type="max", color="F4A261", showValue=True))
        ws.conditional_formatting.add(f"F{h + 1}:H{ult}", ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF", end_type="num",
                                                                        end_value=0.7, end_color="6FA8DC"))
        ws.conditional_formatting.add(f"A{h + 1}:E{ult}", FormulaRule(formula=[f"MOD(ROW(),2)=0"], fill=PatternFill("solid", bgColor=BANDA)))
    ws.auto_filter.ref = f"A{h}:M{ult}"
    ws.freeze_panes = f"A{h + 1}"
    ws.cell(ult + 2, 1, "Cómo se calcula: con las mismas simulaciones se compara, para cada partido, la probabilidad de la zona si gana el local, si empatan y si gana "
                        "el visitante; el impacto es la diferencia entre el mejor y el peor caso (en puntos porcentuales). Hacen falta al menos 300 simulaciones por resultado.").font = _f(italic=True, color="595959")


# ------------------------------------------------------------------ calendario
def _calendario(wb, divs):
    ws = wb.create_sheet("Calendario")
    _titulo(ws, "Calendario: partidos jugados y pendientes",
            "Los jugados salen en gris con su resultado; los pendientes llevan la probabilidad de 1 (gana el local), X (empate) y 2 (gana el visitante).")
    h = 4
    _cabecera(ws, h, ["Estado", "División", "Jornada", "Fecha", "Local", "Visitante", "Resultado", "P(1)", "P(X)", "P(2)", "Fuente de p",
                      "Cuota media 1 / X / 2", "Captura de la cuota (UTC)"], [11, 10, 9, 11, 26, 26, 10, 8, 8, 8, 12, 20, 22], alto=32)
    r = h
    for cod, (liga, res) in divs.items():
        jug = getattr(liga, "jug_info", None)
        if jug is not None and len(jug):
            jj = jug.assign(_f=pd.to_datetime(jug.fecha, errors="coerce")).sort_values(["_f", "local_id"])
            for f in jj.itertuples(index=False):
                r += 1
                jor = f.jornada_aprox if hasattr(f, "jornada_aprox") and pd.notna(f.jornada_aprox) else None
                vals = ["Jugado", NOMBRES[cod], int(jor) if jor is not None else None, _fecha(f.fecha), nombre(f.local_id), nombre(f.visitante_id),
                        f"{int(f.gl)}-{int(f.gv)}", None, None, None, None, None, None]
                _fila_cal(ws, r, vals)
        for f in liga.pend.itertuples(index=False):
            r += 1
            ca = getattr(f, "cuota_avg", None)
            cuota = " / ".join(f"{x:.2f}" for x in ca) if isinstance(ca, (list, tuple)) else ""
            vals = ["Pendiente", NOMBRES[cod], int(f.jornada) if pd.notna(f.jornada) else None, _fecha(f.fecha), nombre(f.local_id),
                    nombre(f.visitante_id), None, float(f.p1), float(f.pX), float(f.p2), f.fuente, cuota, getattr(f, "cuota_captura_utc", None) or ""]
            _fila_cal(ws, r, vals)
    ult = max(r, h + 1)
    ws.auto_filter.ref = f"A{h}:M{ult}"
    ws.freeze_panes = f"A{h + 1}"
    ws.conditional_formatting.add(f"H{h + 1}:J{ult}", ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF", end_type="num",
                                                                    end_value=0.7, end_color="6FA8DC"))
    ws.conditional_formatting.add(f"A{h + 1}:G{ult}", FormulaRule(formula=[f'$A{h + 1}="Jugado"'], font=Font(name=FUENTE, size=10, color="7F7F7F"),
                                                                 fill=PatternFill("solid", bgColor="F2F2F2")))


def _fila_cal(ws, r, vals):
    for j, v in enumerate(vals, 1):
        fmt = {4: "dd/mm/yyyy", 8: "0%", 9: "0%", 10: "0%"}.get(j)
        _celda(ws, r, j, v, fmt=fmt, h="center" if j in (1, 2, 3, 4, 7, 8, 9, 10, 11) else None)


# ------------------------------------------------------------------ selector de equipo
def _datos_selector(divs):
    filas_pos, filas_cal = [], []
    for cod, (liga, res) in divs.items():
        n = liga.n
        t = liga.tabla_actual(np.random.default_rng(0))
        P = res.posiciones()
        pe = res.puntos_esperados()
        ppo = res.p_ascenso_playoff()
        pm = (P * np.arange(1, n + 1)).sum(1)
        puesto = {e: k + 1 for k, e in enumerate(t["orden"])}
        zon = [z for z in ZONAS_EXCEL[cod] if z[2] is not None]
        for e in range(n):
            pa = float(res.prob_zona(1, 2)[e]) if cod == "SP2" else None
            filas_pos.append(dict(cod=cod, eq=nombre(liga.equipos[e]), P=P[e], pa=int(t["pts"][e]), pe=float(pe[e]), pu=puesto[e], n=n,
                                  zonas=[(z[1], float(res.prob_zona(z[2], z[3])[e])) for z in zon] + [("", "")] * (NZF - len(zon)),
                                  ppo=float(ppo[e]) if ppo is not None else None,
                                  ptot=(pa + float(ppo[e])) if (ppo is not None and pa is not None) else None, pm=float(pm[e])))
        for f in liga.pend.itertuples(index=False):
            a, b = nombre(f.local_id), nombre(f.visitante_id)
            fe = _fecha(f.fecha)
            filas_cal.append((a, int(f.jornada) if pd.notna(f.jornada) else None, fe, b, "L", float(f.p1), float(f.pX), float(f.p2), f.fuente))
            filas_cal.append((b, int(f.jornada) if pd.notna(f.jornada) else None, fe, a, "V", float(f.p2), float(f.pX), float(f.p1), f.fuente))
    return filas_pos, filas_cal


def _hoja_equipo(wb, filas_pos, filas_cal):
    dp = wb.create_sheet("Datos_posiciones")
    maxn = max(f["n"] for f in filas_pos)
    cab = ["Equipo", "División"] + [f"Puesto {j}" for j in range(1, maxn + 1)] + [
        "Pts actuales", "Pts esperados", "Puesto actual"] + [x for k in range(1, NZF + 1) for x in (f"Zona {k}", f"P zona {k}")] + [
        "P ascenso playoff", "P ascenso total", "Puesto medio"]
    _cabecera(dp, 1, cab, None, alto=30)
    dp.column_dimensions["A"].width = 28
    for f in sorted(filas_pos, key=lambda x: x["eq"]):
        fila = [f["eq"], NOMBRES[f["cod"]]] + [float(v) for v in f["P"]] + [0.0] * (maxn - f["n"]) + [f["pa"], round(f["pe"], 2), f["pu"]]
        for etq, v in f["zonas"]:
            fila += [etq, v]
        fila += [f["ppo"] if f["ppo"] is not None else "", f["ptot"] if f["ptot"] is not None else "", round(f["pm"], 3)]
        dp.append(fila)
    ne = len(filas_pos)
    col_pt = 3 + maxn
    dc = wb.create_sheet("Datos_calendario")
    _cabecera(dc, 1, ["Equipo", "Jornada", "Fecha", "Rival", "L/V", "P victoria", "P empate", "P derrota", "Fuente de p", "Pts esperados"], None, alto=30)
    for c, a in zip("ABCDEFGHIJ", (28, 9, 12, 28, 6, 11, 11, 11, 12, 13)):
        dc.column_dimensions[c].width = a
    for i, f in enumerate(sorted(filas_cal, key=lambda x: (x[0], x[1] or 0, str(x[2]))), 2):
        dc.append(list(f) + [f"=3*F{i}+G{i}"])
        dc.cell(i, 3).number_format = "dd/mm/yyyy"
    nc = len(filas_cal)
    ws = wb.create_sheet("Equipo")
    _titulo(ws, "Ficha de equipo", "Elige un equipo en la celda amarilla (lista desplegable): todo lo demás se actualiza solo.")
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 30
    for c, a in zip("CDEFGHI", (10, 11, 11, 11, 12, 13, 13)):
        ws.column_dimensions[c].width = a
    _celda(ws, 3, 1, "Equipo", bold=True, fill="D9E1F2")
    sel = _celda(ws, 3, 2, sorted(filas_pos, key=lambda x: x["eq"])[0]["eq"], bold=True, fill="FFF2CC", size=11)
    dv = DataValidation(type="list", formula1=f"=Datos_posiciones!$A$2:$A${ne + 1}", allow_blank=False, showErrorMessage=True,
                        errorTitle="Equipo no válido", error="Elige un equipo de la lista.")
    ws.add_data_validation(dv)
    dv.add("B3")
    rngA = f"Datos_posiciones!$A$2:$A${ne + 1}"
    m = f"MATCH($B$3,{rngA},0)"

    def idx(col):
        return f"INDEX(Datos_posiciones!${L(col)}$2:${L(col)}${ne + 1},{m})"

    c_ppo = col_pt + 3 + 2 * NZF
    ficha = [("División", idx(2), None), ("Puesto actual", idx(col_pt + 2), "0"), ("Puntos actuales", idx(col_pt), "0"),
             ("Puntos esperados al final", idx(col_pt + 1), "0.0"), ("Puesto medio esperado", idx(c_ppo + 2), "0.0")]
    for k, (txt, fx, fmt) in enumerate(ficha, 5):
        _celda(ws, k, 1, txt, bold=True, fill="D9E1F2")
        _celda(ws, k, 2, "=" + fx, fmt=fmt, h="right")
    for z in range(NZF):
        r = 10 + z
        _celda(ws, r, 1, f'=IF({idx(col_pt + 3 + 2 * z)}="","",{idx(col_pt + 3 + 2 * z)})', bold=True, fill="D9E1F2")
        _celda(ws, r, 2, f'=IF({idx(col_pt + 4 + 2 * z)}="","",{idx(col_pt + 4 + 2 * z)})', fmt=PCT1, h="right")
    _celda(ws, 14, 1, "Ascenso vía playoff (solo Segunda)", bold=True, fill="D9E1F2")
    _celda(ws, 14, 2, '=IF($B$5="Segunda",' + idx(c_ppo) + ',"")', fmt=PCT1, h="right")
    _celda(ws, 15, 1, "Ascenso total (solo Segunda)", bold=True, fill="D9E1F2")
    _celda(ws, 15, 2, '=IF($B$5="Segunda",' + idx(c_ppo + 1) + ',"")', fmt=PCT1, h="right")
    ws.conditional_formatting.add("B10:B15", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="63BE7B", showValue=True))
    # tabla auxiliar de la gráfica (columnas N:U); una serie por zona para colorear cada columna
    series = [("Título", "Primera", 1, 1, "1B5E20"), ("Champions (2º-4º)", "Primera", 2, 4, "43A047"),
              ("Europa League / Conference (5º-7º)", "Primera", 5, 7, "AED581"), ("Zona media (Primera)", "Primera", 8, 17, "CFD8DC"),
              ("Descenso (Primera)", "Primera", 18, 20, "C62828"), ("Ascenso directo (1º-2º)", "Segunda", 1, 2, "2E7D32"),
              ("Playoff (3º-6º)", "Segunda", 3, 6, "90A4AE"), ("Zona media (Segunda)", "Segunda", 7, 18, "CFD8DC"),
              ("Descenso (Segunda)", "Segunda", 19, 22, "C62828")]
    ws.cell(3, 14, "Datos de la gráfica (no editar)").font = _f(italic=True, color="7F7F7F")
    _cabecera(ws, 4, ["Puesto", "Probabilidad"] + [s[0] for s in series], None, col0=14, alto=30)
    for c in range(14, 14 + 2 + len(series)):
        ws.column_dimensions[L(c)].width = 11
    for j in range(1, maxn + 1):
        r = 4 + j
        ws.cell(r, 14, j)
        ws.cell(r, 15, f"=INDEX(Datos_posiciones!$C$2:${L(2 + maxn)}${ne + 1},{m},N{r})").number_format = PCT1
        for k, (_, div, a, b, _) in enumerate(series):
            ws.cell(r, 16 + k, f'=IF($B$5="{div}",O{r},0)' if a <= j <= b else 0).number_format = PCT1
    ch = BarChart()
    ch.type, ch.grouping, ch.overlap, ch.gapWidth = "col", "stacked", 100, 30
    ch.title = "Probabilidad de acabar en cada puesto (equipo elegido)"
    ch.add_data(Reference(ws, min_col=16, max_col=15 + len(series), min_row=4, max_row=4 + maxn), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=14, min_row=5, max_row=4 + maxn))
    for s, (_, _, _, _, col) in zip(ch.series, series):
        s.graphicalProperties.solidFill = col
    ch.x_axis.title = "Puesto final en la clasificación"
    ch.y_axis.title = "Probabilidad (%)"
    ch.y_axis.number_format = "0%"
    ch.x_axis.delete = ch.y_axis.delete = False
    ch.legend.position = "b"
    _sin_solape(ch)
    ch.height, ch.width = 8, 22
    ws.add_chart(ch, "D5")
    # próximos partidos
    ws.cell(22, 1, "Próximos partidos").font = _f(bold=True, size=13, color=OSCURO)
    ra = f"Datos_calendario!$A$2:$A${nc + 1}"
    _celda(ws, 23, 1, "Partidos pendientes", bold=True, fill="D9E1F2")
    _celda(ws, 23, 2, f"=COUNTIF({ra},$B$3)", fmt="0", h="right")
    _celda(ws, 24, 1, "Puntos esperados que quedan", bold=True, fill="D9E1F2")
    _celda(ws, 24, 2, f"=SUMIF({ra},$B$3,Datos_calendario!$J$2:$J${nc + 1})", fmt="0.0", h="right")
    h = 26
    _cabecera(ws, h, ["Rival", "Fecha", "Jornada", "L/V", "P victoria", "P empate", "P derrota", "Dificultad", "Fuente de p"], None, alto=30)
    maxrest = int(max(pd.Series([f[0] for f in filas_cal]).value_counts().max(), 1))
    st = f"MATCH($B$3,{ra},0)+ROW()-{h}-1"
    mapa = [("D", 1, None), ("C", 2, "dd/mm/yyyy"), ("B", 3, "0"), ("E", 4, None), ("F", 5, "0%"), ("G", 6, "0%"), ("H", 7, "0%"), (None, 8, None), ("I", 9, None)]
    for k in range(1, maxrest + 1):
        r = h + k
        for col, c, fmt in mapa:
            if col:
                fx = f'=IF(ROW()-{h}>$B$23,"",INDEX(Datos_calendario!${col}$2:${col}${nc + 1},{st}))'
            else:
                fx = f'=IF(ROW()-{h}>$B$23,"",IF(E{r}>=0.55,"Favorable",IF(E{r}>=0.35,"Igualado","Difícil")))'
            _celda(ws, r, c, fx, fmt=fmt, h=None if c == 1 else "center")
    u = h + maxrest
    ws.conditional_formatting.add(f"E{h + 1}:E{u}", ColorScaleRule(start_type="num", start_value=0.1, start_color="F8696B", mid_type="num",
                                                                  mid_value=0.4, mid_color="FFFFFF", end_type="num", end_value=0.8, end_color="63BE7B"))
    for txt, col in (("Favorable", "C6E7CF"), ("Igualado", "FFF2CC"), ("Difícil", "F4C7C3")):
        ws.conditional_formatting.add(f"H{h + 1}:H{u}", FormulaRule(formula=[f'$H{h + 1}="{txt}"'], fill=PatternFill("solid", bgColor=col)))
    ws.cell(u + 2, 1, "Dificultad según la probabilidad de ganar: Favorable ≥ 55 %, Igualado 35-55 %, Difícil < 35 %.").font = _f(italic=True, color="595959")
    ws.freeze_panes = "A4"


# ------------------------------------------------------------------ ayuda
def _hoja_ayuda(wb, divs, metas, n_sims, semilla, ahora):
    ws = wb.create_sheet("Ayuda")
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 120
    _titulo(ws, "Ayuda: cómo leer este Excel")
    nm = lambda n: f"{n:,}".replace(",", ".")
    filas = [
        ("HOJAS", None),
        ("Resumen Primera / Resumen Segunda", "Elige en la celda amarilla la situación: hoy o tras cualquier jornada ya jugada (p. ej. cuántos puntos tenía "
                                              "un equipo tras la jornada 10 y cuántos proyectaba). Una fila por equipo, ordenada por puesto medio esperado. "
                                              "La franja de color de la izquierda es la zona según la clasificación de ese momento. Las barras muestran la "
                                              "probabilidad de cada zona (título, Champions, Europa League/Conference, ascenso, playoff, descenso). Debajo hay dos "
                                              "gráficas de la situación elegida: reparto de zonas por equipo y puntos frente a puntos esperados."),
        ("Cambios", "Elige una jornada en la celda amarilla: los equipos que más han ganado o perdido en cada zona respecto a la jornada anterior "
                    f"(cambios de {round(100 * UMBRAL_PP)} puntos porcentuales o más; {UMBRAL_PUNTOS:.0f} punto en los puntos esperados), con sus "
                    "resultados de esa jornada. «Hoy» compara la última jornada terminada con la situación actual."),
        ("Posiciones", "Mapa de calor: probabilidad de que cada equipo acabe en cada puesto. Cada fila suma 100 %. Las líneas verticales separan las zonas."),
        ("Partidos clave", "Los partidos pendientes cuyo resultado más mueve la probabilidad de una zona, con una frase que lo explica y filtros por equipo, zona y división."),
        ("Calendario", "Todos los partidos de la temporada: los jugados en gris con su resultado y los pendientes con P(1), P(X) y P(2) y la fuente de la probabilidad."),
        ("Equipo", "Elige un equipo en la celda amarilla: ficha (puesto, puntos, probabilidades), gráfica de su distribución de puestos y sus próximos partidos con dificultad."),
        ("Datos_*", "Hojas auxiliares (grises) que alimentan las gráficas y la hoja Equipo. No hace falta tocarlas."),
        ("CÓMO LEER LAS PROBABILIDADES", None),
        ("Qué significan", f"Se simula {nm(n_sims)} veces lo que queda de temporada. Un 30 % de «Europa» quiere decir que en unas {nm(int(n_sims * 0.3))} de las {nm(n_sims)} "
                           "simulaciones el equipo acaba entre los 7 primeros. No es una garantía: un 30 % ocurre 3 de cada 10 veces."),
        ("Puesto medio / puntos esperados", "Son promedios de las simulaciones. Un equipo puede acabar mucho mejor o peor que su puesto medio."),
        ("Ascenso en Segunda", "Ascenso directo: 1º-2º. Playoff: 3º-6º. «Ascenso vía playoff» es la probabilidad de ganar la eliminatoria; «Ascenso total» suma las dos vías."),
        ("Por qué cambia una probabilidad", "Entre una jornada y la siguiente cambian dos cosas: (1) los resultados de la jornada (puntos y goles "
                                            "que ya no se pueden perder) y (2) la probabilidad de los partidos que quedan: el modelo v2 actualiza la "
                                            "fuerza de cada equipo con los nuevos resultados y aparecen cuotas de la jornada siguiente. La hoja Cambios "
                                            "muestra la suma de las dos; los resultados de la jornada suelen explicar la mayor parte."),
        ("Jornadas pasadas", "Cada jornada guardada es la situación al final de su último día: solo resultados hasta ese día, el modelo con el "
                             "estado de entonces y solo las cuotas capturadas antes (no hay cuotas guardadas antes del 14/11/2026, así que las "
                             "jornadas anteriores usan solo v2). Las guarda la tarea diaria de GitHub en data/simulador/jornadas_2026_27; "
                             "las anteriores al 03/12/2026 se reconstruyeron ese día con el mismo método. Los aplazados cuentan el día que se juegan."),
        ("Zonas europeas", "Champions: 1º-4º. Europa League / Conference: 5º-7º. Las plazas reales pueden variar (Copa del Rey, plaza extra por "
                           "el coeficiente UEFA, Supercopa): es una aproximación."),
        ("MODELOS (de dónde sale cada partido)", None),
        ("v4", "Si hay cuota capturada de Football-Data para el partido: cuota media sin margen más una calibración (modelo v4_M2). Es el modelo oficial de la quiniela."),
        ("v2", "En el resto de partidos: modelo estadístico propio (Elo v2 + XGBoost + Poisson/Dixon-Coles) con solo resultados históricos. La columna «Fuente de p» lo indica."),
        ("Goles y desempates", "Los goles se simulan con Poisson corregido (Dixon-Coles) para reproducir la p(1X2). Desempates de LaLiga: mini-liga entre empatados, diferencia de goles "
                               "general, goles a favor; si sigue el empate, sorteo."),
        ("Playoff de Segunda", "3º-6º: semifinales 3º-6º y 4º-5º y final, a ida y vuelta, sin valor doble de los goles fuera, con prórroga y, si persiste, pasa el mejor clasificado."),
        ("LIMITACIONES", None),
        ("Simplificaciones", "La p de cada partido es fija durante la simulación (no hay rachas, lesiones, fichajes ni cambios de entrenador). Football-Data no da la hora de captura de "
                             "las cuotas históricas. El playoff no se ha validado retrospectivamente."),
        ("Datos", "Parte de los resultados de la base de datos local; si el último resultado tiene más de 7 días, las hojas Resumen lo avisan en amarillo. "
                  "Actualiza los CSV de Football-Data y la base de datos antes de simular."),
        ("Validación", _estado_validacion()),
        ("NOMBRES DE EQUIPO", None),
        ("Criterio", "Se usa el nombre oficial corto con tildes y el prefijo de uso (Real, RCD, CD, UD, FC, CF...), p. ej. «Atlético de Madrid», «Athletic Club», «RCD Espanyol». "
                     "Diccionario clave de Football-Data a nombre: src/simulador/nombres_equipos.json (si falta un equipo, el Excel no se genera y avisa). "
                     "Solo cambia el Excel: el JSON del dashboard conserva las claves internas."),
        ("DATOS DE ESTA EJECUCIÓN", None),
        ("Generación", f"{ahora:%d/%m/%Y %H:%M}  ·  {nm(n_sims)} simulaciones  ·  semilla {semilla}  ·  protocolo en docs/protocolo_simulador.md."),
    ]
    for c, m in metas.items():
        filas.append((NOMBRES[c], f"Último resultado en la BD: {m.get('ultimo_resultado')}; jugados {m.get('jugados')}, pendientes {m.get('pendientes')}; "
                                  f"fuentes de p {m.get('fuentes_p')}; huella de entradas {m.get('huella_entradas')}."))
        for a in m.get("avisos", []):
            filas.append(("AVISO", a))
    r = 3
    for a, b in filas:
        if b is None:
            r += 1
            x = ws.cell(r, 1, a)
            x.font = _f(bold=True, color="FFFFFF")
            for j in (1, 2):
                ws.cell(r, j).fill = CAB
        else:
            ws.cell(r, 1, a).font = _f(bold=True, color="7F3F00" if a == "AVISO" else None)
            ws.cell(r, 1).alignment = Alignment(vertical="top", wrap_text=True)
            x = ws.cell(r, 2, b)
            x.font = _f()
            x.alignment = Alignment(wrap_text=True, vertical="top")
            ws.row_dimensions[r].height = 15 * max(1, -(-len(b) // 115))
            for j in (1, 2):
                ws.cell(r, j).border = BORDE
        r += 1
