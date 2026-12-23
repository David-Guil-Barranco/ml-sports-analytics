"""Excel del simulador (openpyxl, sin macros): resumen por división, posiciones, calendario, ficha de equipo y ayuda.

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
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule, DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

from . import deslizables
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
              hoy_docs: dict | None = None, partidos_rend: pd.DataFrame | None = None) -> Path:
    """divs: {codigo: (liga, resultado)} de hoy. fotos: {(codigo, jornada): doc} guardadas por simulador/jornadas.py.
    hoy_docs: {codigo: doc} de la simulación de hoy (si falta, se construye sin los partidos desde la última jornada)."""
    from . import calculadora, extras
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
    ult_dj, rangos, filas_dj = _datos_jornadas(wb, vistas_div)
    ult_dc = _datos_clasif(wb, divs, vistas_div, filas_dj)
    ult_dv, anchos_v = extras.datos_viene(wb, divs)
    extras.datos_proyeccion(wb, divs)
    barras = {}
    for cod, (liga, res) in divs.items():
        barras["Resumen " + NOMBRES[cod]] = _resumen(wb, cod, liga, res, vistas_div[cod], rangos[cod], ult_dj, ult_dc, ult_dv, anchos_v[cod], metas.get(cod, {}))
    _cambios(wb, vistas_div)
    _posiciones(wb, vistas_div, rangos, ult_dj)
    _calendario(wb, divs)
    filas_pos, filas_cal = _datos_selector(divs)
    extras.datos_notas(wb, divs)
    barras["Equipo"] = _hoja_equipo(wb, filas_pos, filas_cal, vistas_div, rangos, ult_dj)
    extras.puntos_necesarios(wb, divs)
    if partidos_rend is not None:
        extras.hoja_rendimiento(wb, divs, partidos_rend)
    for cod, (liga, _) in divs.items():
        calculadora.hoja(wb, cod, liga)
    _hoja_ayuda(wb, divs, metas, n_sims, semilla, ahora)
    datos_h = ["Datos_posiciones", "Datos_calendario", "Datos_jornadas", "Datos_cambios", "Datos_listas", "Datos_evolucion", "Datos_clasif", "Datos_viene", "Datos_proyeccion", "Datos_abanico", "Datos_notas", "Datos_equipo"] + extras.HOJAS_DATOS
    orden = ["Resumen " + NOMBRES[c] for c in divs] + ["Cambios", "Posiciones", "Puntos necesarios", "Calendario",
                                                       "Equipo"] + (["Rendimiento"] if partidos_rend is not None else []) + ["Calculadora " + NOMBRES[c] for c in divs] + ["Ayuda"] + datos_h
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
    deslizables.anadir(tmp, barras)
    os.replace(tmp, ruta)
    return ruta


# ------------------------------------------------------------------ datos por jornada (selector)
FILA_CAB = 4          # cabecera de la tabla de las hojas Resumen (lo único fijo va hasta aquí)
COL_AUX_RES = 40      # primera columna oculta de las hojas Resumen (lejos de lo visible)
PROXIMOS = 5          # partidos de «lo que viene» en las hojas Resumen
COL_AUX = 26          # columna Z (oculta): fila de la situación elegida en la hoja de datos
NZ = 5                # columnas de zonas en Datos_jornadas (I:M)
NEXC = 5              # columnas de categorías excluyentes (N:R)
COL_CLAVE_EQ = 19     # S: "equipo|situación"
COL_POS0 = 20         # T: probabilidad de acabar 1º (y siguientes, hasta MAXP)
MAXP = 22
COL_CAMBIO = COL_POS0 + MAXP
X_DEFECTO = {"SP1": 40, "SP2": 50}   # puntos de la columna «Llega a X puntos» de las hojas Resumen


def _datos_jornadas(wb, vistas_div: dict) -> tuple[int, dict]:
    """Hoja Datos_jornadas (una fila por situación, división y orden) y Datos_listas (etiquetas de las listas desplegables).

    Devuelve (última fila de Datos_jornadas, {cod: (rango de etiquetas, rango de descripciones)},
    {(cod, etiqueta, equipo): posición de su fila dentro de los datos})."""
    dj = wb.create_sheet("Datos_jornadas")
    cab = ["Clave", "Equipo", "Puesto actual", "Partidos jugados", "Puntos", "Puntos esperados", "Puesto medio", "Franja"] + \
          [f"Zona {k}" for k in range(1, NZ + 1)] + [f"Categoría {k}" for k in range(1, NEXC + 1)] + ["Equipo|situación"] +           [f"Puesto {j}" for j in range(1, MAXP + 1)] + ["Cambio de puesto previsto"]
    _cabecera(dj, 1, cab, None, alto=30)
    dj.column_dimensions["A"].width = 46
    dj.column_dimensions["B"].width = 28
    r, filas = 1, {}
    for cod, lista in vistas_div.items():
        zonas = ZONAS_EXCEL[cod]
        for v in lista:
            eqs = v["doc"]["equipos"]
            for i, eq in enumerate(sorted(eqs, key=lambda e: (puesto_medio(e), e["puesto"])), 1):
                r += 1
                filas[(cod, v["etiqueta"], eq["equipo"])] = r - 1
                inicio = v["jornada"] == 0          # sin partidos jugados, el puesto no significa nada
                fila = [f"{cod}|{v['etiqueta']}|{i}", nombre(eq["equipo"]), "" if inicio else eq["puesto"], eq["pj"], eq["puntos"],
                        round(eq["puntos_esperados"], 1), round(puesto_medio(eq), 1), 0 if inicio else (_categoria(cod, eq["puesto"])[0] or 0) + 1]
                fila += [prob_zona(eq, z) for z in zonas] + [""] * (NZ - len(zonas))
                fila += [float(sum(eq["posiciones"][a - 1:b])) for _, a, b, _ in EXCLUSIVAS[cod]] + [0.0] * (NEXC - len(EXCLUSIVAS[cod]))
                fila += [f"{nombre(eq['equipo'])}|{v['etiqueta']}"] + [float(x) for x in eq["posiciones"]]
                for c, x in enumerate(fila, 1):
                    dj.cell(r, c, x)
                if not inicio:          # puestos que gana (+) o pierde (-) entre la clasificación de entonces y la prevista
                    dj.cell(r, COL_CAMBIO, eq["puesto"] - i)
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
    return max(r, 2), rangos, filas


def _selector(ws, fila, texto, valor, rango_lista, ancho_hasta=8, col_texto=2):
    c0 = col_texto + 1
    _celda(ws, fila, col_texto, texto, bold=True, fill="D9E1F2", h="right")
    ws.merge_cells(start_row=fila, start_column=c0, end_row=fila, end_column=ancho_hasta)
    sel = _celda(ws, fila, c0, valor, bold=True, fill="FFF2CC", size=12)
    for c in range(c0 + 1, ancho_hasta + 1):
        ws.cell(fila, c).fill = PatternFill("solid", fgColor="FFF2CC")
        ws.cell(fila, c).border = BORDE
    dv = DataValidation(type="list", formula1="=" + rango_lista, allow_blank=False, showErrorMessage=True,
                        errorTitle="Valor no válido", error="Elige un valor de la lista desplegable.")
    ws.add_data_validation(dv)
    dv.add(f"{L(c0)}{fila}")
    ws.row_dimensions[fila].height = 22
    return sel


def _situacion_con_barra(ws, fila, rango, n, cod_max, col=2, hasta=6):
    """La situación se elige con una barra: a la derecha del todo, hoy; a la izquierda, el principio de la temporada.

    El número de la barra queda a la vista en la celda siguiente, por si el programa no admite barras (móvil). rango: fórmula de la lista (hoy primero)."""
    c_num = hasta + 1
    if hasta > col:
        ws.merge_cells(start_row=fila, start_column=col, end_row=fila, end_column=hasta)
    num = f"${L(c_num)}${fila}"
    x = _celda(ws, fila, col, f"=INDEX({rango},MAX(1,ROWS({rango})-{num}))", bold=True, fill="FFF2CC", size=12)
    x.alignment = Alignment(horizontal="center", vertical="top")
    for c in range(col + 1, hasta + 1):
        ws.cell(fila, c).fill, ws.cell(fila, c).border = PatternFill("solid", fgColor="FFF2CC"), BORDE
    _celda(ws, fila, c_num, cod_max, fill="FFF2CC", h="center", size=9)
    ws.row_dimensions[fila].height = 40
    return deslizables.barra(num, (col - 1, 6, fila - 1, 27, hasta - 1, 32 if hasta > col else 200, fila - 1, 48), n, 0, n, 4)


# ------------------------------------------------------------------ resumen por división
def _datos_clasif(wb, divs, vistas_div, filas_dj) -> int:
    """Datos_clasif: la clasificación de cada división, situación y tipo (general, local, visitante, últimos 5). Devuelve la última fila."""
    from .extras import TIPOS, _jugados, tabla
    dd = wb.create_sheet("Datos_clasif")
    _cabecera(dd, 1, ["Clave", "Equipo", "PJ", "G", "E", "P", "GF", "GC", "DG", "Pts", "F1", "F2", "F3", "F4", "F5", "Zona",
                      "Fila en Datos_jornadas"], None, alto=30)
    dd.column_dimensions["A"].width = 60
    dd.column_dimensions["B"].width = 28
    r = 1
    for cod, (liga, _) in divs.items():
        jug = _jugados(liga)
        fechas = pd.to_datetime(jug.fecha, errors="coerce")
        for v in vistas_div[cod]:
            corte = v["doc"].get("fecha_corte")
            hasta = jug if corte is None else jug[fechas <= pd.Timestamp(corte)]
            oficial = {e["equipo"]: e["puesto"] for e in v["doc"]["equipos"]}
            for tipo in TIPOS:
                filas = tabla(hasta, liga.equipos, tipo)
                general = tipo == TIPOS[0] and v["jornada"] != 0
                if general:          # orden oficial, con los desempates de LaLiga
                    filas.sort(key=lambda x: oficial[x["equipo"]])
                for i, x in enumerate(filas, 1):
                    r += 1
                    forma = [""] * (5 - len(x["forma"])) + x["forma"]
                    zona = (_categoria(cod, i)[0] or 0) + 1 if general else 0
                    vals = [f"{cod}|{v['etiqueta']}|{tipo}|{i}", nombre(x["equipo"]), x["pj"], x["g"], x["e"], x["p"], x["gf"], x["gc"],
                            x["gf"] - x["gc"], x["pts"]] + forma + [zona, filas_dj[(cod, v["etiqueta"], x["equipo"])]]
                    for j, val in enumerate(vals, 1):
                        dd.cell(r, j, val)
    for i, t in enumerate(TIPOS, 2):
        dd.cell(i, 19, t)
    return max(r, 2)


def _resumen(wb, cod, liga, res, vistas_cod, rango, ult_dj, ult_dc, ult_dv, anchos_v, meta):
    """Hoja Resumen: la clasificación (situación y tipo elegibles), a la derecha de cada equipo cómo puede acabar y, al final, lo que le viene."""
    from .extras import TIPOS, cuadro_cortes
    n = liga.n
    ws = wb.create_sheet("Resumen " + NOMBRES[cod])
    zonas = ZONAS_EXCEL[cod]
    h = FILA_CAB
    cab = ["Puesto", "Equipo", "PJ", "G", "E", "P", "GF", "GC", "DG", "Pts", "Forma (antiguo → reciente)", "", "", "", "",
           "Puntos esperados al final", "Rango de puntos (9 de cada 10 veces)", "Puesto medio esperado", "Puestos que subirá o bajará"] + [z[1] for z in zonas] + [""]
    kx = len(cab)                 # columna «Llega a X puntos»
    xx = f"${L(kx)}$2"
    _titulo(ws, f"{NOMBRES[cod]} 2026/27: clasificación y cómo puede acabar")
    _cabecera(ws, h, cab, [11, 28, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 6, 7, 4, 4, 4, 4, 4, 11, 13, 11, 12] + [13.5] * len(zonas) + [13], alto=44)
    ws.merge_cells(start_row=h, start_column=11, end_row=h, end_column=15)
    for c in range(16, len(cab) + 1):          # el bloque de predicción, en otro azul
        ws.cell(h, c).fill = PatternFill("solid", fgColor="2E75B6")
    _celda(ws, 2, 1, "Jornada ▸", bold=True, fill="D9E1F2", h="right")
    barras = [_situacion_con_barra(ws, 2, rango[0], len(vistas_cod) - 1, len(vistas_cod) - 1)]
    _selector(ws, 2, "Tabla", TIPOS[0], f"Datos_clasif!$S$2:$S${len(TIPOS) + 1}", 15, col_texto=8)

    # puntos a elegir: probabilidad de que cada equipo llegue a esa cifra
    ws.merge_cells(start_row=2, start_column=kx - 2, end_row=2, end_column=kx - 1)
    _celda(ws, 2, kx - 2, "Puntos a alcanzar ▸", bold=True, fill="D9E1F2", h="right")
    ws.cell(2, kx - 1).border = BORDE
    _celda(ws, 2, kx, X_DEFECTO[cod], bold=True, fill="FFF2CC", h="center", size=12)
    dvx = DataValidation(type="whole", operator="between", formula1="0", formula2="126", allow_blank=False, showErrorMessage=True,
                         errorTitle="Puntos no válidos", error="Escribe un número de puntos entre 0 y 126.")
    ws.add_data_validation(dvx)
    dvx.add(f"{L(kx)}2")
    ws.cell(h, kx, f'="Llega a "&{xx}&" puntos o más"')
    ws.row_dimensions[2].height = 40
    for c in (kx - 2, kx):
        ws.cell(2, c).alignment = Alignment(horizontal="right" if c < kx else "center", vertical="top")
    barras.append(deslizables.barra(xx, (kx - 3, 6, 1, 27, kx - 1, 88, 1, 48), X_DEFECTO[cod], 0, 100, 5))

    # lo que viene: a la derecha de las zonas, con una columna en blanco de separación
    v0 = len(cab) + 2
    ws.column_dimensions[L(v0 - 1)].width = 13.4
    cab_v = [f"Próximo {k} (desde hoy)" if k == 1 else f"Próximo {k}" for k in range(1, PROXIMOS + 1)] + ["Puntos esperados en esos partidos"]
    _cabecera(ws, h, cab_v, anchos_v + [14], col0=v0, alto=44)
    for c in range(v0, v0 + PROXIMOS + 1):
        ws.cell(h, c).fill = PatternFill("solid", fgColor="385723")
    c_aux = COL_AUX_RES
    aux, aux_dj, aux_z, aux_v = L(c_aux), L(c_aux + 1), L(c_aux + 2), L(c_aux + 3)
    desc = f'IFERROR(INDEX({rango[1]},MATCH($B$2,{rango[0]},0)),"")'
    avisos = list(meta.get("avisos") or [])
    if avisos:
        ws.cell(1, c_aux, "AVISO (simulación de hoy): " + " ".join(avisos))
        ws["B3"] = f'={desc}&"   ·   "&${aux}$1'
        ws["B3"].font = _f(bold=True, color="7F3F00")
        for c in range(2, len(cab) + 1):
            ws.cell(3, c).fill = PatternFill("solid", fgColor="FFE699")
    else:
        ws["B3"] = "=" + desc
        ws["B3"].font = _f(italic=True, color="404040")

    rc = f"Datos_clasif!$A$2:$A${ult_dc}"
    for i in range(1, n + 1):
        r = h + i
        ws.cell(r, c_aux, f'=IFERROR(MATCH("{cod}|"&$B$2&"|"&$I$2&"|{i}",{rc},0),"")')
        ws.cell(r, c_aux + 1, f'=IF(ISNUMBER(${aux}{r}),INDEX(Datos_clasif!$Q$2:$Q${ult_dc},${aux}{r}),"")')
        ws.cell(r, c_aux + 2, f'=IF(ISNUMBER(${aux}{r}),INDEX(Datos_clasif!$P$2:$P${ult_dc},${aux}{r}),0)')
        fondo = BANDA if i % 2 == 0 else None
        _celda(ws, r, 1, f'=IF(ISNUMBER(${aux}{r}),{i},"")', h="center", bold=True, fill=fondo)
        for c in range(2, 16):
            _celda(ws, r, c, f'=IF(ISNUMBER(${aux}{r}),INDEX(Datos_clasif!{L(c)}$2:{L(c)}${ult_dc},${aux}{r}),"")', fill=fondo,
                   h=None if c == 2 else "center", bold=c in (2, 10), fmt="+0;-0;0" if c == 9 else None)

        def val(col):
            x = f"INDEX(Datos_jornadas!${L(col)}$2:${L(col)}${ult_dj},${aux_dj}{r})"
            return f'=IF(ISNUMBER(${aux_dj}{r}),IF({x}="","",{x}),"")'
        _celda(ws, r, 16, val(6), fmt="0.0", fill=fondo, h="center", bold=True)
        # el rango y «llega a X» salen de la simulación de hoy: en jornadas pasadas no se guardaron
        aux_pr, aux_pt = f"${L(c_aux + 4 + PROXIMOS)}{r}", f"${L(c_aux + 5 + PROXIMOS)}{r}"
        ws[aux_pr.replace("$", "")] = f'=IF(LEFT($B$2,3)="Hoy",IFERROR(MATCH($B{r},Datos_proyeccion!$A:$A,0),""),"")'
        ws[aux_pt.replace("$", "")] = f'=IF(LEFT($B$2,3)="Hoy",IFERROR(MATCH("llega|"&$B{r}&"|Salvarse",Datos_puntos!$A:$A,0),""),"")'
        _celda(ws, r, 17, f'=IF(ISNUMBER({aux_pr}),INDEX(Datos_proyeccion!$F:$F,{aux_pr}),"–")', fill=fondo, h="center")
        _celda(ws, r, 18, val(7), fmt="0.0", fill=fondo, h="center")
        _celda(ws, r, 19, val(COL_CAMBIO), fmt='"▲ "0;"▼ "0;"="', fill=fondo, h="center", bold=True)
        for j in range(len(zonas)):
            _celda(ws, r, 20 + j, val(9 + j), fmt=PCT_OCULTA, fill=fondo, h="right")
        _celda(ws, r, kx, f'=IF(AND(ISNUMBER({aux_pt}),ISNUMBER({xx})),INDEX(Datos_puntos!$J:$EF,{aux_pt},{xx}+1),"–")', fmt=PCT_OCULTA, fill=fondo, h="right")
        ws.cell(r, c_aux + 3, f'=IFERROR(MATCH($B{r},Datos_viene!$A$2:$A${ult_dv},0),"")')
        for k in range(PROXIMOS + 1):
            col = L(2 + k) if k < PROXIMOS else L(2 + 2 * PROXIMOS)
            _celda(ws, r, v0 + k, f'=IF(ISNUMBER(${aux_v}{r}),INDEX(Datos_viene!${col}$2:${col}${ult_dv},${aux_v}{r}),"")', fill=fondo,
                   h="center", size=9 if k < PROXIMOS else 10, bold=k == PROXIMOS, fmt="0.0" if k == PROXIMOS else None)
            if k < PROXIMOS:          # puntos esperados de ese partido, para el color
                col_xp = L(2 + PROXIMOS + k)
                ws.cell(r, c_aux + 4 + k, f'=IF(ISNUMBER(${aux_v}{r}),INDEX(Datos_viene!${col_xp}$2:${col_xp}${ult_dv},${aux_v}{r}),"")')
    ult = h + n
    for k in range(c_aux, c_aux + 6 + PROXIMOS):
        ws.column_dimensions[L(k)].hidden = True
    for r in range(h, ult + 1):          # separación entre los tres bloques
        for c in (16, v0):
            x = ws.cell(r, c)
            x.border = Border(left=Side(style="medium", color="263238"), right=x.border.right, top=x.border.top, bottom=x.border.bottom)
    x0 = f"{L(c_aux + 4)}{h + 1}"
    for condicion, color in ((f"{x0}<0.95", "F4A6A0"), (f"{x0}<1.2", "F9D0CC"), (f"{x0}>=1.8", "92D0A0"), (f"{x0}>=1.5", "CBE9D2")):
        ws.conditional_formatting.add(f"{L(v0)}{h + 1}:{L(v0 + PROXIMOS - 1)}{ult}",
                                      FormulaRule(formula=[f"AND(ISNUMBER({x0}),{condicion})"], fill=PatternFill("solid", bgColor=color), stopIfTrue=True))
    total = L(v0 + PROXIMOS)
    ws.conditional_formatting.add(f"{total}{h + 1}:{total}{ult}", ColorScaleRule(start_type="min", start_color="F4C7C3", mid_type="percentile",
                                                                                mid_value=50, mid_color="FFFFFF", end_type="max", end_color="C6E7CF"))
    for k, (_, _, _, col) in enumerate(EXCLUSIVAS[cod], 1):
        ws.conditional_formatting.add(f"A{h + 1}:A{ult}", FormulaRule(formula=[f"${aux_z}{h + 1}={k}"], fill=PatternFill("solid", bgColor=col),
                                                                     font=Font(color="FFFFFF" if col in OSCUROS else "263238")))
    for letra, color in (("G", "92D0A0"), ("E", "FFE699"), ("P", "F4A6A0")):
        ws.conditional_formatting.add(f"K{h + 1}:O{ult}", FormulaRule(formula=[f'K{h + 1}="{letra}"'], fill=PatternFill("solid", bgColor=color)))
    for j, z in enumerate(zonas):
        rng = f"{L(20 + j)}{h + 1}:{L(20 + j)}{ult}"
        ws.conditional_formatting.add(rng, DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1,
                                                       color=COLOR_TIPO[z[4]], showValue=True, minLength=0))
    ws.conditional_formatting.add(f"{L(kx)}{h + 1}:{L(kx)}{ult}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1,
                                                                             color=COLOR_TIPO["neutro"], showValue=True, minLength=0))
    for condicion, color in (("<0", "C62828"), (">0", "2E7D32")):
        ws.conditional_formatting.add(f"S{h + 1}:S{ult}", FormulaRule(formula=[f"AND(ISNUMBER(S{h + 1}),S{h + 1}{condicion})"], font=Font(color=color, bold=True)))
    ws.conditional_formatting.add(f"R{h + 1}:R{ult}", ColorScaleRule(start_type="min", start_color="C6E7CF", mid_type="percentile", mid_value=50,
                                                                    mid_color="FFFFFF", end_type="max", end_color="F4C7C3"))
    ws.freeze_panes = f"C{h + 1}"
    # --- leyenda y notas, debajo de la tabla
    r = ult + 2
    ws.cell(r, 2, "Color del puesto (solo en la tabla General):").font = _f(italic=True, color="595959")
    for etq, _, _, col in EXCLUSIVAS[cod]:
        r += 1
        _celda(ws, r, 2, etq, fill=col, color="FFFFFF" if col in OSCUROS else "263238", h="center", size=9, bold=True)
    cuadro_cortes(ws, ult + 1, 16, cod, liga, res)
    notas = ["G = ganado, E = empatado, P = perdido. «Tabla» cambia solo la clasificación (en local, visitante o últimos 5 el orden es por puntos, "
             "diferencia de goles y goles a favor); las predicciones de la derecha son siempre de la temporada completa.",
             "Cada barra es la probabilidad de acabar en esa zona; «–» = menos de 0,05 %. La barra de arriba permite volver a cualquier jornada ya jugada.",
             "«Rango de puntos»: en 9 de cada 10 simulaciones el equipo acaba entre esas dos cifras. «Puestos que subirá o bajará» compara el puesto de ese momento con "
             "el orden por puesto medio esperado. El rango y «Llega a… puntos» solo están para hoy.",
             "A la derecha del todo, los próximos partidos desde hoy: rival, (C) en casa o (F) fuera y probabilidad de ganar. Verde = favorable, rojo = difícil."]
    if cod == "SP2":
        notas.append("El playoff (3º-6º) no cambia la clasificación de liga: «Ascenso vía playoff» es la probabilidad de ascender ganándolo.")
    if not avisos and meta.get("ultimo_resultado"):
        notas.append(f"Datos al día: último resultado en la base de datos el {_fecha(meta.get('ultimo_resultado')):%d/%m/%Y}.")
    r += 1
    for t in notas:
        r += 1
        ws.cell(r, 2, t).font = _f(italic=True, color="595959")
    ws.sheet_view.zoomScale = 100
    return barras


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
def _posiciones(wb, vistas_div, rangos, ult_dj):
    """Mapa de calor de puestos, con una lista desplegable por división (hoy o tras cualquier jornada)."""
    ws = wb.create_sheet("Posiciones")
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = ws.column_dimensions["C"].width = 9
    for j in range(MAXP):
        ws.column_dimensions[L(4 + j)].width = 6.5
    _titulo(ws, "Probabilidad de acabar en cada puesto", "Cada fila suma 100 %. Las celdas con menos de 0,5 % se dejan en blanco. Las líneas verticales "
                                                         "separan las zonas. Elige en la celda amarilla de cada división la situación que quieres ver.")
    aux = L(COL_AUX)
    rj = f"Datos_jornadas!$A$2:$A${ult_dj}"
    r = 4
    for cod, lista in vistas_div.items():
        n = len(lista[0]["doc"]["equipos"])
        ws.cell(r, 1, NOMBRES[cod]).font = _f(bold=True, size=13, color=OSCURO)
        fsel = r + 1
        _selector(ws, fsel, "Situación ▸", lista[0]["etiqueta"], rangos[cod][0], 3 + n, col_texto=1)
        sel = f"$B${fsel}"
        banda, cab = r + 3, r + 4
        ws.cell(r + 2, 1, f'=IFERROR(INDEX({rangos[cod][1]},MATCH({sel},{rangos[cod][0]},0)),"")').font = _f(italic=True, color="404040")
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
        _cabecera(ws, cab, ["Equipo", "Puntos", "Puntos esperados"] + [f"{j}º" for j in range(1, n + 1)], alto=30)
        inicios = {a for _, a, _, _ in EXCLUSIVAS[cod]}
        for i in range(1, n + 1):
            rr = cab + i
            ws.cell(rr, COL_AUX, f'=IFERROR(MATCH("{cod}|"&{sel}&"|{i}",{rj},0),"")')

            def val(col):
                x = f"INDEX(Datos_jornadas!${L(col)}$2:${L(col)}${ult_dj},${aux}{rr})"
                return f'=IF(ISNUMBER(${aux}{rr}),IF({x}="","",{x}),"")'
            fondo = BANDA if i % 2 == 0 else None
            _celda(ws, rr, 1, val(2), bold=True, fill=fondo)
            _celda(ws, rr, 2, val(5), fmt="0", h="center", fill=fondo)
            _celda(ws, rr, 3, val(6), fmt="0.0", h="center", fill=fondo)
            for j in range(n):
                _celda(ws, rr, 4 + j, val(COL_POS0 + j), fmt=PCT_MAPA, h="center")
        ult = cab + n
        for rr in range(banda, ult + 1):
            for a in inicios:
                x = ws.cell(rr, 3 + a)
                x.border = Border(left=Side(style="medium", color="263238"), right=x.border.right, top=x.border.top, bottom=x.border.bottom)
        rng = f"D{cab + 1}:{L(3 + n)}{ult}"
        ws.conditional_formatting.add(rng, ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF", mid_type="num", mid_value=0.2,
                                                         mid_color="9BD3A8", end_type="num", end_value=0.7, end_color="1B7F3B"))
        ws.conditional_formatting.add(rng, FormulaRule(formula=[f"AND(ISNUMBER(D{cab + 1}),D{cab + 1}<0.02)"], font=Font(name=FUENTE, size=10, color="9E9E9E")))
        r = ult + 3
    ws.column_dimensions[aux].hidden = True
    ws.freeze_panes = "D4"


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


def _etq_corta(v) -> str:
    return "Hoy" if v["jornada"] is None else ("Inicio" if v["jornada"] == 0 else f"J{v['jornada']}")


def _datos_evolucion(wb, vistas_div) -> tuple[int, int]:
    """Datos_evolucion: una fila por equipo y situación, de la más antigua a hoy. Devuelve (última fila, máx. situaciones)."""
    de = wb.create_sheet("Datos_evolucion")
    _cabecera(de, 1, ["Clave", "Situación", "Fecha", "Puesto", "Puntos", "Puntos esperados"] + [f"Zona {k}" for k in range(1, NZ + 1)], None, alto=30)
    de.column_dimensions["A"].width = 32
    r, maxm = 1, 1
    for cod, lista in vistas_div.items():
        crono = list(reversed(lista))
        maxm = max(maxm, len(crono))
        zonas = ZONAS_EXCEL[cod]
        for k, v in enumerate(crono, 1):
            d = v["doc"]
            fecha = d.get("fecha_corte") or (d.get("ultimo_resultado") if v["jornada"] is None else None)
            for eq in d["equipos"]:
                r += 1
                fila = [f"{nombre(eq['equipo'])}|{k}", _etq_corta(v), _fecha(fecha), "" if v["jornada"] == 0 else eq["puesto"], eq["puntos"],
                        round(eq["puntos_esperados"], 1)]
                fila += [prob_zona(eq, z) for z in zonas] + [""] * (NZ - len(zonas))
                for c, x in enumerate(fila, 1):
                    de.cell(r, c, x)
                de.cell(r, 3).number_format = "dd/mm/yyyy"
    return max(r, 2), maxm


def _hoja_equipo(wb, filas_pos, filas_cal, vistas_div, rangos, ult_dj):
    from . import extras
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
    _titulo(ws, "Ficha de equipo", "Elige un equipo en la lista y mueve las barras: la jornada, los puntos a alcanzar y los últimos partidos de las notas.")
    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 30
    for c, a in zip("CDEFGHIJK", (10, 11, 11, 11, 12, 13, 13, 13, 3)):
        ws.column_dimensions[c].width = a
    _celda(ws, 3, 1, "Equipo", bold=True, fill="D9E1F2")
    sel = _celda(ws, 3, 2, sorted(filas_pos, key=lambda x: x["eq"])[0]["eq"], bold=True, fill="FFF2CC", size=11)
    dv = DataValidation(type="list", formula1=f"=Datos_posiciones!$A$2:$A${ne + 1}", allow_blank=False, showErrorMessage=True,
                        errorTitle="Equipo no válido", error="Elige un equipo de la lista.")
    ws.add_data_validation(dv)
    dv.add("B3")
    # situación (lista que depende de la división del equipo)
    _celda(ws, 4, 1, "Jornada", bold=True, fill="D9E1F2")
    if len(rangos) == 2:
        f_lista = f'IF($B$5="{NOMBRES["SP1"]}",{rangos["SP1"][0]},{rangos["SP2"][0]})'
    else:
        f_lista = next(iter(rangos.values()))[0]
    n_sit = max(len(v) for v in vistas_div.values()) - 1
    barras = [_situacion_con_barra(ws, 4, f_lista, n_sit, n_sit, hasta=2)]
    aux = f"${L(COL_AUX)}$4"
    ws.cell(4, COL_AUX, f'=IFERROR(MATCH($B$3&"|"&$B$4,Datos_jornadas!${L(COL_CLAVE_EQ)}$2:${L(COL_CLAVE_EQ)}${ult_dj},0),"")')
    ws.column_dimensions[L(COL_AUX)].hidden = True

    def dj(col):
        x = f"INDEX(Datos_jornadas!${L(col)}$2:${L(col)}${ult_dj},{aux})"
        return f'IF(ISNUMBER({aux}),IF({x}="","",{x}),"")'
    rngA = f"Datos_posiciones!$A$2:$A${ne + 1}"
    m = f"MATCH($B$3,{rngA},0)"

    def idx(col):
        return f"INDEX(Datos_posiciones!${L(col)}$2:${L(col)}${ne + 1},{m})"

    ficha = [("División", "=" + idx(2), None), ("Puesto", "=" + dj(3), "0"), ("Puntos", "=" + dj(5), "0"),
             ("Puntos esperados al final", "=" + dj(6), "0.0"), ("Puesto medio esperado", "=" + dj(7), "0.0")]
    for k, (txt, fx, fmt) in enumerate(ficha, 5):
        _celda(ws, k, 1, txt, bold=True, fill="D9E1F2")
        _celda(ws, k, 2, fx, fmt=fmt, h="right")
    etq = {c: [z[1] for z in ZONAS_EXCEL[c]] + [""] * (NZ - len(ZONAS_EXCEL[c])) for c in ("SP1", "SP2")}
    for z in range(NZ):
        r = 10 + z
        _celda(ws, r, 1, f'=IF($B$5="{NOMBRES["SP1"]}","{etq["SP1"][z]}","{etq["SP2"][z]}")', bold=True, fill="D9E1F2")
        _celda(ws, r, 2, "=" + dj(9 + z), fmt=PCT1, h="right")
    ws.conditional_formatting.add("B10:B14", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="63BE7B", showValue=True))
    for r, txt, col in ((15, "Rango de puntos (9 de cada 10 veces)", "F"), (16, "Rango de puntos (la mitad de las veces)", "G")):
        _celda(ws, r, 1, txt, bold=True, fill="D9E1F2")
        _celda(ws, r, 2, f'=IF(LEFT($B$4,3)="Hoy",IFERROR(INDEX(Datos_proyeccion!${col}:${col},MATCH($B$3,Datos_proyeccion!$A:$A,0)),""),"solo para hoy")', h="right")
    _celda(ws, 17, 1, "Puntos a alcanzar", bold=True, fill="D9E1F2")
    x = _celda(ws, 17, 2, 50, bold=True, fill="FFF2CC", h="center", size=12)
    x.alignment = Alignment(horizontal="center", vertical="top")
    ws.row_dimensions[17].height = 40
    barras.append(deslizables.barra("$B$17", (1, 6, 16, 27, 1, 200, 16, 48), 50, 0, 100, 5))
    _celda(ws, 18, 1, '="Probabilidad de llegar a "&$B$17&" puntos o más"', bold=True, fill="D9E1F2")
    _celda(ws, 18, 2, '=IF(LEFT($B$4,3)="Hoy",IFERROR(INDEX(Datos_puntos!$J:$EF,MATCH("llega|"&$B$3&"|Salvarse",Datos_puntos!$A:$A,0),$B$17+1),""),"solo para hoy")',
           fmt=PCT1, h="right", bold=True)
    # tabla auxiliar de la gráfica en Datos_equipo; una serie por zona para colorear cada columna
    series = [("Título", "Primera", 1, 1, "1B5E20"), ("Champions (2º-4º)", "Primera", 2, 4, "43A047"),
              ("Europa League / Conference (5º-7º)", "Primera", 5, 7, "AED581"), ("Zona media (Primera)", "Primera", 8, 17, "CFD8DC"),
              ("Descenso (Primera)", "Primera", 18, 20, "C62828"), ("Ascenso directo (1º-2º)", "Segunda", 1, 2, "2E7D32"),
              ("Playoff (3º-6º)", "Segunda", 3, 6, "90A4AE"), ("Zona media (Segunda)", "Segunda", 7, 18, "CFD8DC"),
              ("Descenso (Segunda)", "Segunda", 19, 22, "C62828")]
    de = wb.create_sheet("Datos_equipo")
    _cabecera(de, 1, ["Puesto", "Probabilidad"] + [s[0] for s in series], None, alto=44)
    for c in range(1, 3 + len(series)):
        de.column_dimensions[L(c)].width = 14
    for j in range(1, maxn + 1):
        r = 1 + j
        de.cell(r, 1, j)
        x = f"INDEX(Datos_jornadas!${L(COL_POS0 + j - 1)}$2:${L(COL_POS0 + j - 1)}${ult_dj},Equipo!{aux})"
        de.cell(r, 2, f"=IF(ISNUMBER(Equipo!{aux}),N({x}),0)").number_format = PCT1
        for k, (_, div, a, b, _) in enumerate(series):
            de.cell(r, 3 + k, f'=IF(Equipo!$B$5="{div}",B{r},0)' if a <= j <= b else 0).number_format = PCT1
    ch = BarChart()
    ch.type, ch.grouping, ch.overlap, ch.gapWidth = "col", "stacked", 100, 30
    ch.title = "Probabilidad de acabar en cada puesto (equipo elegido)"
    ch.add_data(Reference(de, min_col=3, max_col=2 + len(series), min_row=1, max_row=1 + maxn), titles_from_data=True)
    ch.set_categories(Reference(de, min_col=1, min_row=2, max_row=1 + maxn))
    for s, (_, _, _, _, col) in zip(ch.series, series):
        s.graphicalProperties.solidFill = col
    ch.x_axis.title = "Puesto final en la clasificación"
    ch.y_axis.title = "Probabilidad (%)"
    ch.y_axis.number_format = "0%"
    ch.x_axis.delete = ch.y_axis.delete = False
    _sin_solape(ch)
    ch.legend = None          # mezclaría las zonas de las dos divisiones; las del equipo ya están en la ficha
    ch.height, ch.width = 8.5, 16.5
    ws.add_chart(ch, "D5")
    extras.grafica_abanico(ws, de, "L5")
    # evolución jornada a jornada
    ult_ev, maxm = _datos_evolucion(wb, vistas_div)
    r0 = 23               # debajo de la gráfica de puestos (D5, ~16 filas)
    ws.cell(r0, 1, "Evolución jornada a jornada").font = _f(bold=True, size=13, color=OSCURO)
    ws.cell(r0, 2, "Puntos y proyección del equipo tras cada jornada (la tabla no depende de la situación elegida arriba).").font = _f(italic=True, color="595959")
    cab_ev = ["Situación", "Fecha", "Puesto", "Puntos", "Puntos esperados al final"] + [
        f'=IF($B$5="{NOMBRES["SP1"]}","{etq["SP1"][z]}","{etq["SP2"][z]}")' for z in range(NZ)]
    _cabecera(ws, r0 + 1, cab_ev, None, alto=44)
    rk = f"Datos_evolucion!$A$2:$A${ult_ev}"
    cols_ev = [("B", None), ("C", "dd/mm/yyyy"), ("D", "0"), ("E", "0"), ("F", "0.0")] + [(L(7 + z), PCT_OCULTA) for z in range(NZ)]
    for k in range(1, maxm + 1):
        r = r0 + 1 + k
        hx = f"${L(COL_AUX)}{r}"
        ws.cell(r, COL_AUX, f'=IFERROR(MATCH($B$3&"|{k}",{rk},0),"")')
        for c, (col, fmt) in enumerate(cols_ev, 1):
            x = f"INDEX(Datos_evolucion!${col}$2:${col}${ult_ev},{hx})"
            fx = f'=IF(ISNUMBER({hx}),IF({x}="","",{x}),"")'
            _celda(ws, r, c, fx, fmt=fmt, h="center" if c > 1 else None, bold=(c == 4), fill=BANDA if k % 2 == 0 else None)
    u_ev = r0 + 1 + maxm
    for z in range(NZ):
        ws.conditional_formatting.add(f"{L(6 + z)}{r0 + 2}:{L(6 + z)}{u_ev}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1,
                                                                                         color="63BE7B", showValue=True))
    barras.append(extras.cuadro_notas(ws, r0, 12))
    # próximos partidos (siempre los de hoy)
    p0 = max(u_ev, r0 + 18) + 3
    ws.cell(p0, 1, "Próximos partidos (hoy)").font = _f(bold=True, size=13, color=OSCURO)
    ra = f"Datos_calendario!$A$2:$A${nc + 1}"
    _celda(ws, p0 + 1, 1, "Partidos pendientes", bold=True, fill="D9E1F2")
    _celda(ws, p0 + 1, 2, f"=COUNTIF({ra},$B$3)", fmt="0", h="right")
    _celda(ws, p0 + 2, 1, "Puntos esperados que quedan", bold=True, fill="D9E1F2")
    _celda(ws, p0 + 2, 2, f"=SUMIF({ra},$B$3,Datos_calendario!$J$2:$J${nc + 1})", fmt="0.0", h="right")
    h = p0 + 4
    _cabecera(ws, h, ["Rival", "Fecha", "Jornada", "L/V", "P victoria", "P empate", "P derrota", "Dificultad", "Fuente de p"], None, alto=30)
    maxrest = int(max(pd.Series([f[0] for f in filas_cal]).value_counts().max(), 1))
    st = f"MATCH($B$3,{ra},0)+ROW()-{h}-1"
    mapa = [("D", 1, None), ("C", 2, "dd/mm/yyyy"), ("B", 3, "0"), ("E", 4, None), ("F", 5, "0%"), ("G", 6, "0%"), ("H", 7, "0%"), (None, 8, None), ("I", 9, None)]
    for k in range(1, maxrest + 1):
        r = h + k
        for col, c, fmt in mapa:
            if col:
                fx = f'=IF(ROW()-{h}>$B${p0 + 1},"",INDEX(Datos_calendario!${col}$2:${col}${nc + 1},{st}))'
            else:
                fx = f'=IF(ROW()-{h}>$B${p0 + 1},"",IF(E{r}>=0.55,"Favorable",IF(E{r}>=0.35,"Igualado","Difícil")))'
            _celda(ws, r, c, fx, fmt=fmt, h=None if c == 1 else "center")
    u = h + maxrest
    ws.conditional_formatting.add(f"E{h + 1}:E{u}", ColorScaleRule(start_type="num", start_value=0.1, start_color="F8696B", mid_type="num",
                                                                  mid_value=0.4, mid_color="FFFFFF", end_type="num", end_value=0.8, end_color="63BE7B"))
    for txt, col in (("Favorable", "C6E7CF"), ("Igualado", "FFF2CC"), ("Difícil", "F4C7C3")):
        ws.conditional_formatting.add(f"H{h + 1}:H{u}", FormulaRule(formula=[f'$H{h + 1}="{txt}"'], fill=PatternFill("solid", bgColor=col)))
    ws.cell(u + 2, 1, "Dificultad según la probabilidad de ganar: Favorable ≥ 55 %, Igualado 35-55 %, Difícil < 35 %.").font = _f(italic=True, color="595959")
    ws.freeze_panes = "A4"
    return barras


# ------------------------------------------------------------------ ayuda
def _hoja_ayuda(wb, divs, metas, n_sims, semilla, ahora):
    ws = wb.create_sheet("Ayuda")
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 120
    _titulo(ws, "Ayuda: cómo leer este Excel")
    nm = lambda n: f"{n:,}".replace(",", ".")
    filas = [
        ("HOJAS", None),
        ("Resumen Primera / Resumen Segunda", "La clasificación (puesto, partidos, goles, puntos y forma) y, a la derecha de cada equipo, puntos esperados, "
                                              "puesto medio y la probabilidad de cada zona. Con la barra de la izquierda se va de una jornada a otra (a la derecha del "
                                              "todo, hoy) y en la lista se elige la tabla (general, como local, como visitante o últimos 5 partidos). Desplazando a la derecha, los próximos 5 partidos de cada "
                                              "equipo coloreados por dificultad. También: el rango de puntos con el que acaba en 9 de cada 10 simulaciones, los puestos "
                                              "que se espera que suba o baje, la probabilidad de llegar a los puntos que marques con la barra de la derecha y, "
                                              "debajo de la tabla, con cuántos puntos se conseguirá cada objetivo."),
        ("Cambios", "Elige una jornada en la celda amarilla: los equipos que más han ganado o perdido en cada zona respecto a la jornada anterior "
                    f"(cambios de {round(100 * UMBRAL_PP)} puntos porcentuales o más; {UMBRAL_PUNTOS:.0f} punto en los puntos esperados), con sus "
                    "resultados de esa jornada. «Hoy» compara la última jornada terminada con la situación actual."),
        ("Posiciones", "Mapa de calor: probabilidad de que cada equipo acabe en cada puesto, con una lista desplegable por división (hoy o tras "
                       "cualquier jornada). Cada fila suma 100 %. Las líneas verticales separan las zonas."),
        ("Calendario", "Todos los partidos de la temporada: los jugados en gris con su resultado y los pendientes con P(1), P(X) y P(2) y la fuente de la probabilidad."),
        ("Equipo", "Elige un equipo en la lista y una jornada con la barra: ficha (puesto, puntos, probabilidades) y gráfica de su distribución de puestos "
                   "en ese momento. Debajo, su evolución jornada a jornada (puesto, puntos, puntos esperados y zonas), sus notas de 0 a 100 y sus próximos partidos de hoy. "
                   "La gráfica de trayectoria muestra los puntos sumados hasta hoy y, desde ahí, lo más normal (azul: la mitad de las veces), si va mal (rojo) y si va bien (verde); las tres franjas juntas cubren 9 de cada 10 simulaciones. "
                   "Notas: cada partido se compara con todos los de su división (50 es lo normal) y se hace la media de los últimos que marques con la barra; se enseña también lo que hacen sus rivales contra él."),
        ("Barras deslizables", "Funcionan en Excel de ordenador. En el móvil o en otros programas, escribe el número en la celda amarilla que hay junto a la barra o debajo de ella."),
        ("Puntos necesarios", "Elige equipo y objetivo: con cuántos puntos finales se suele conseguir, cuántos le faltan y qué probabilidad tiene de llegar."),
        ("Rendimiento", "Puntos reales frente a tres referencias: nuestro modelo (v2) antes de cada partido, las cuotas de cierre y las ocasiones de cada partido (goles "
                        "esperados de Football-Data). Positivo = lleva más de lo que tocaba. La última parte dice, según las cuotas, cómo de raro es sumar tanto o tan poco."),
        ("Calculadora Primera / Segunda", "Para probar resultados que aún no están: escribe los goles en las celdas amarillas y la clasificación cambia "
                                          "al momento. Para las probabilidades, guarda el Excel y haz doble clic en calculadora.cmd (carpeta del proyecto): "
                                          "crea EXCELS/calculadora_probabilidades.xlsx con el antes y el después. Nada queda guardado como real."),
        ("Datos_*", "Hojas auxiliares (grises) que alimentan las gráficas, las notas y la hoja Equipo. No hace falta tocarlas."),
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
