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

from .config import EXCEL_SALIDA, NOMBRES, RESUMEN_VALIDACION, ZONAS

RUTA_NOMBRES = Path(__file__).with_name("nombres_equipos.json")

# Categorías excluyentes (suman 100 %): (etiqueta, desde, hasta, color)
EXCLUSIVAS = {
    "SP1": [("Título", 1, 1, "1B5E20"), ("Europa (2º-7º)", 2, 7, "66BB6A"), ("Zona media (8º-17º)", 8, 17, "CFD8DC"), ("Descenso (18º-20º)", 18, 20, "C62828")],
    "SP2": [("Ascenso directo (1º-2º)", 1, 2, "1B5E20"), ("Playoff (3º-6º)", 3, 6, "90A4AE"), ("Zona media (7º-18º)", 7, 18, "CFD8DC"),
            ("Descenso (19º-22º)", 19, 22, "C62828")],
}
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


def _etq_zona(z) -> str:
    _, etq, d, h, _ = z
    return etq if d == h else f"{etq} ({d}º-{h}º)"


# ------------------------------------------------------------------ libro
def construir(divs: dict, metas: dict, n_sims: int, semilla: int, ruta: Path = EXCEL_SALIDA) -> Path:
    """divs: {codigo: (liga, resultado)}."""
    comprobar_nombres(divs)
    wb = Workbook()
    try:
        wb._named_styles["Normal"].font = _f()
    except Exception:  # pragma: no cover - solo estética
        pass
    wb.remove(wb.active)
    ahora = dt.datetime.now()
    dz = wb.create_sheet("Datos_zonas")
    bloques = {}
    fila_dz = 1
    for cod, (liga, res) in divs.items():
        bloques[cod] = fila_dz
        fila_dz += liga.n + 3
    for cod, (liga, res) in divs.items():
        _resumen(wb, dz, bloques[cod], cod, liga, res, metas.get(cod, {}), n_sims, ahora)
    _posiciones(wb, divs)
    _partidos_clave(wb, divs)
    _calendario(wb, divs)
    filas_pos, filas_cal = _datos_selector(divs)
    _hoja_equipo(wb, filas_pos, filas_cal)
    _hoja_ayuda(wb, divs, metas, n_sims, semilla, ahora)
    dz.cell(1, 12, "Datos auxiliares de las gráficas de las hojas Resumen (no editar).").font = _f(italic=True, color="7F7F7F")
    orden = ["Resumen " + NOMBRES[c] for c in divs] + ["Posiciones", "Partidos clave", "Calendario", "Equipo", "Ayuda",
                                                         "Datos_zonas", "Datos_posiciones", "Datos_calendario"]
    wb._sheets = [wb[n] for n in orden]
    for n in ("Datos_zonas", "Datos_posiciones", "Datos_calendario"):
        wb[n].sheet_properties.tabColor = "A6A6A6"
    for n in orden[:len(divs)]:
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


# ------------------------------------------------------------------ resumen por división
def _columnas_prob(cod, res):
    """[(cabecera, vector, tipo)] de las probabilidades clave de cada división."""
    cols = []
    ppo = res.p_ascenso_playoff()
    for z in ZONAS[cod]:
        cols.append((_etq_zona(z), res.prob_zona(z[2], z[3]), z[4]))
        if cod == "SP2" and z[0] == "playoff" and ppo is not None:
            directo = res.prob_zona(1, 2)
            cols.append(("Ascenso vía playoff", ppo, "bueno"))
            cols.append(("Ascenso total (directo + playoff)", directo + ppo, "bueno"))
    return cols


def _resumen(wb, dz, r0, cod, liga, res, meta, n_sims, ahora):
    n = liga.n
    t = liga.tabla_actual(np.random.default_rng(0))
    P = res.posiciones()
    pe = res.puntos_esperados()
    pm = (P * np.arange(1, n + 1)).sum(1)
    puesto_act = {e: k + 1 for k, e in enumerate(t["orden"])}
    orden = np.argsort(pm, kind="stable")
    ws = wb.create_sheet("Resumen " + NOMBRES[cod])
    pj = int(t["pj"].min())
    total_j = 2 * (n - 1)
    _titulo(ws, f"{NOMBRES[cod]} 2026/27: cómo puede acabar la temporada")
    fuentes = ", ".join(f"{k} {v}" for k, v in (meta.get("fuentes_p") or {}).items()) or "sin partidos pendientes"
    ws["A2"] = (f"Generado el {ahora:%d/%m/%Y a las %H:%M}  ·  {n_sims:,} simulaciones".replace(",", ".") +
                f"  ·  Jornadas jugadas: {pj} de {total_j}  ·  Fuente de p por partido pendiente: {fuentes}")
    ws["A2"].font = _f(color="404040")
    avisos = list(meta.get("avisos") or [])
    if avisos:
        ws["A3"] = "AVISO: " + " ".join(avisos)
        ws["A3"].font = _f(bold=True, color="7F3F00")
        ws["A3"].fill = PatternFill("solid", fgColor="FFE699")
        for j in range(2, 12):
            ws.cell(3, j).fill = PatternFill("solid", fgColor="FFE699")
    else:
        ws["A3"] = f"Datos al día: último resultado en la base de datos el {_fecha(meta.get('ultimo_resultado')):%d/%m/%Y}." if meta.get("ultimo_resultado") else ""
        ws["A3"].font = _f(color="2E7D32")
    # leyenda de zonas (color de la franja izquierda = zona de la clasificación actual)
    cols = _columnas_prob(cod, res)
    c0 = 7
    _celda(ws, 4, 2, "Color de la franja = zona según la clasificación actual:", borde=False, italic=True, color="595959")
    for k, (etq, a, b, col) in enumerate(EXCLUSIVAS[cod]):
        _celda(ws, 4, c0 + k, etq, fill=col, color="FFFFFF" if col in ("1B5E20", "C62828") else "263238", h="center", size=8, wrap=True, bold=True)
    ws.row_dimensions[4].height = 30
    h = 6
    cab = ["", "Equipo", "Puesto actual", "Puntos actuales", "Puntos esperados al final", "Puesto medio esperado"] + [c[0] for c in cols]
    _cabecera(ws, h, cab, [2.5, 28, 10, 10, 12, 12] + [15] * len(cols), alto=44)
    for i, e in enumerate(orden):
        r = h + 1 + i
        k, col = _categoria(cod, puesto_act[e])
        _celda(ws, r, 1, None, fill=col or "FFFFFF", borde=False)
        fondo = BANDA if i % 2 else None
        _celda(ws, r, 2, nombre(liga.equipos[e]), fill=fondo, bold=True)
        _celda(ws, r, 3, puesto_act[e], fmt="0", fill=fondo, h="center")
        _celda(ws, r, 4, int(t["pts"][e]), fmt="0", fill=fondo, h="center")
        _celda(ws, r, 5, round(float(pe[e]), 1), fmt="0.0", fill=fondo, h="center")
        _celda(ws, r, 6, round(float(pm[e]), 1), fmt="0.0", fill=fondo, h="center")
        for j, (_, v, _) in enumerate(cols):
            _celda(ws, r, 7 + j, float(v[e]), fmt=PCT_OCULTA, fill=fondo, h="right")
    ult = h + n
    for j, (_, _, tipo) in enumerate(cols):
        rng = f"{L(7 + j)}{h + 1}:{L(7 + j)}{ult}"
        ws.conditional_formatting.add(rng, DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1,
                                                       color=COLOR_TIPO[tipo], showValue=True))
    ws.conditional_formatting.add(f"F{h + 1}:F{ult}", ColorScaleRule(start_type="min", start_color="C6E7CF", mid_type="percentile", mid_value=50,
                                                                    mid_color="FFFFFF", end_type="max", end_color="F4C7C3"))
    ws.auto_filter.ref = f"A{h}:{L(6 + len(cols))}{ult}"
    ws.freeze_panes = f"C{h + 1}"
    ws.cell(ult + 2, 2, "Cada barra es la probabilidad (0-100 %) de que el equipo acabe en esa zona. «–» = menos de 0,05 %. "
                        "Se puede ordenar y filtrar con las flechas de la cabecera.").font = _f(italic=True, color="595959")
    if cod == "SP2":
        ws.cell(ult + 3, 2, "El playoff (3º-6º) no cambia la clasificación de liga: «Ascenso vía playoff» es la probabilidad de ascender ganándolo.").font = _f(italic=True, color="595959")
    # --- datos de las gráficas
    exc = EXCLUSIVAS[cod]
    _cabecera(dz, r0, ["Equipo"] + [e[0] for e in exc], None, alto=30)
    for i, e in enumerate(orden):
        dz.cell(r0 + 1 + i, 1, nombre(liga.equipos[e]))
        for j, (_, a, b, _) in enumerate(exc):
            dz.cell(r0 + 1 + i, 2 + j, float(res.prob_zona(a, b)[e])).number_format = PCT1
    _cabecera(dz, r0, ["Equipo", "Puntos actuales", "Puntos esperados al final"], None, col0=7, alto=30)
    for i, e in enumerate(np.argsort(-pe, kind="stable")):
        dz.cell(r0 + 1 + i, 7, nombre(liga.equipos[e]))
        dz.cell(r0 + 1 + i, 8, int(t["pts"][e]))
        dz.cell(r0 + 1 + i, 9, round(float(pe[e]), 1))
    dz.column_dimensions["A"].width = dz.column_dimensions["G"].width = 28
    for c in "BCDEHI":
        dz.column_dimensions[c].width = 16
    # --- gráfica 1: barras apiladas por zona
    ch = BarChart()
    ch.type, ch.grouping, ch.overlap, ch.gapWidth = "bar", "percentStacked", 100, 35
    ch.title = f"{NOMBRES[cod]}: probabilidad de cada zona por equipo"
    ch.add_data(Reference(dz, min_col=2, max_col=5, min_row=r0, max_row=r0 + n), titles_from_data=True)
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
    # --- gráfica 2: puntos actuales vs esperados
    ch2 = BarChart()
    ch2.type, ch2.grouping, ch2.gapWidth = "bar", "clustered", 50
    ch2.title = f"{NOMBRES[cod]}: puntos actuales y esperados al final de la temporada"
    ch2.add_data(Reference(dz, min_col=8, max_col=9, min_row=r0, max_row=r0 + n), titles_from_data=True)
    ch2.set_categories(Reference(dz, min_col=7, min_row=r0 + 1, max_row=r0 + n))
    for s, col in zip(ch2.series, ("8EA9DB", OSCURO)):
        s.graphicalProperties.solidFill = col
        s.dLbls = DataLabelList()
        s.dLbls.showVal = True
        for a in ("showSerName", "showCatName", "showLegendKey", "showPercent"):
            setattr(s.dLbls, a, False)
    ch2.x_axis.title = "Equipo (ordenado por puntos esperados)"
    ch2.y_axis.title = "Puntos"
    ch2.x_axis.scaling.orientation = "maxMin"
    ch2.y_axis.crosses = "max"
    ch2.x_axis.delete = ch2.y_axis.delete = False
    ch2.legend.position = "b"
    _sin_solape(ch2)
    ch2.height, ch2.width = 0.85 * n + 5, 30
    ws.add_chart(ch2, f"B{fila_g1 + int(ch.height / 0.5) + 2}")
    ws.sheet_view.zoomScale = 100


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
            x.font = _f(bold=True, size=8, color="FFFFFF" if col in ("1B5E20", "C62828") else "263238")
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
        zon = ZONAS[cod]
        for e in range(n):
            pa = float(res.prob_zona(1, 2)[e]) if cod == "SP2" else None
            filas_pos.append(dict(cod=cod, eq=nombre(liga.equipos[e]), P=P[e], pa=int(t["pts"][e]), pe=float(pe[e]), pu=puesto[e], n=n,
                                  zonas=[(_etq_zona(z), float(res.prob_zona(z[2], z[3])[e])) for z in zon],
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
        "Pts actuales", "Pts esperados", "Puesto actual", "Zona 1", "P zona 1", "Zona 2", "P zona 2", "Zona 3", "P zona 3",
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

    ficha = [("División", idx(2), None), ("Puesto actual", idx(col_pt + 2), "0"), ("Puntos actuales", idx(col_pt), "0"),
             ("Puntos esperados al final", idx(col_pt + 1), "0.0"), ("Puesto medio esperado", idx(col_pt + 11), "0.0")]
    for k, (txt, fx, fmt) in enumerate(ficha, 5):
        _celda(ws, k, 1, txt, bold=True, fill="D9E1F2")
        _celda(ws, k, 2, "=" + fx, fmt=fmt, h="right")
    for z in range(3):
        r = 10 + z
        _celda(ws, r, 1, "=" + idx(col_pt + 3 + 2 * z), bold=True, fill="D9E1F2")
        _celda(ws, r, 2, "=" + idx(col_pt + 4 + 2 * z), fmt=PCT1, h="right")
    _celda(ws, 13, 1, "Ascenso vía playoff (solo Segunda)", bold=True, fill="D9E1F2")
    _celda(ws, 13, 2, '=IF($B$5="Segunda",' + idx(col_pt + 9) + ',"")', fmt=PCT1, h="right")
    _celda(ws, 14, 1, "Ascenso total (solo Segunda)", bold=True, fill="D9E1F2")
    _celda(ws, 14, 2, '=IF($B$5="Segunda",' + idx(col_pt + 10) + ',"")', fmt=PCT1, h="right")
    ws.conditional_formatting.add("B10:B14", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="63BE7B", showValue=True))
    # tabla auxiliar de la gráfica (columnas N:U); una serie por zona para colorear cada columna
    series = [("Título", "Primera", 1, 1, "1B5E20"), ("Europa (2º-7º)", "Primera", 2, 7, "66BB6A"), ("Zona media (Primera)", "Primera", 8, 17, "CFD8DC"),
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
        ("Resumen Primera / Resumen Segunda", "Una fila por equipo, ordenada por puesto medio esperado. La franja de color de la izquierda es la zona de la clasificación actual. "
                                              "Las barras muestran la probabilidad de cada zona (título, Europa, ascenso, playoff, descenso). Debajo hay dos gráficas: "
                                              "reparto de zonas por equipo y puntos actuales frente a esperados."),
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
