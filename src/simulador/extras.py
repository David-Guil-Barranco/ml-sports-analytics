"""Hojas adicionales del Excel del simulador: Puntos necesarios, lo que viene (datos de las hojas Resumen) y Rendimiento. Solo presentación."""
from __future__ import annotations

import numpy as np
import pandas as pd
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

from . import rendimiento
from .config import NOMBRES
from .excel import BANDA, BORDE, OSCURO, PCT1, _cabecera, _celda, _f, _fecha, _titulo, nombre

# objetivo = acabar en el puesto indicado o mejor
OBJETIVOS = {"SP1": [("Ser campeón", 1), ("Champions (top 4)", 4), ("Europa (top 7)", 7), ("Salvarse", 17)],
             "SP2": [("Ascenso directo", 2), ("Playoff o mejor", 6), ("Salvarse", 18)]}
MAXPTS = 126              # 42 partidos x 3
FILAS_PTS = 40
HOJAS_DATOS = ["Datos_puntos"]
TIPOS = ["General", "Como local", "Como visitante", "Últimos 5 partidos"]


def _lista(ws, celda, formula):
    dv = DataValidation(type="list", formula1=formula, allow_blank=False, showErrorMessage=True,
                        errorTitle="Valor no válido", error="Elige un valor de la lista.")
    ws.add_data_validation(dv)
    dv.add(celda)


def _etiqueta(ws, r, texto, c=1):
    _celda(ws, r, c, texto, bold=True, fill="D9E1F2")


def _nota(ws, r, texto, c=1):
    ws.cell(r, c, texto).font = _f(italic=True, color="595959")


# ------------------------------------------------------------------ puntos necesarios
def curva(pts: np.ndarray, pos: np.ndarray, puesto: int, minimo: int = 30) -> np.ndarray:
    """P(acabar en `puesto` o mejor | puntos finales = k), con todos los equipos de la división; creciente en k."""
    p, ok = pts.ravel(), (pos.ravel() <= puesto - 1)
    n = np.bincount(p, minlength=MAXPTS + 1)[:MAXPTS + 1]
    s = np.bincount(p, weights=ok, minlength=MAXPTS + 1)[:MAXPTS + 1]
    validos = np.where(n >= minimo)[0]
    if not len(validos):
        return np.zeros(MAXPTS + 1)
    v = np.maximum.accumulate(s[validos] / n[validos])
    return np.interp(np.arange(MAXPTS + 1), validos, v, left=0.0 if v[0] < 0.5 else v[0], right=1.0 if v[-1] > 0.5 else v[-1])


def puntos_necesarios(wb, divs: dict) -> None:
    dd = wb.create_sheet("Datos_puntos")
    _cabecera(dd, 1, ["Clave", "Prob. objetivo", "Puntos actuales", "Partidos restantes", "Desde", "Hasta", "Con 50 %", "Con 75 %", "Con 95 %"]
              + [str(k) for k in range(MAXPTS + 1)], None, alto=20)
    dd.column_dimensions["A"].width = 52
    equipos, r = [], 1
    for cod, (liga, res) in divs.items():
        t = liga.tabla_actual(np.random.default_rng(0))
        rest = np.bincount(liga.Hp, minlength=liga.n) + np.bincount(liga.Ap, minlength=liga.n)
        curvas = {o: curva(res.pts, res.pos, p) for o, p in OBJETIVOS[cod]}
        for e, clave in enumerate(liga.equipos):
            equipos.append((nombre(clave), cod))
            actual, maximo = int(t["pts"][e]), int(t["pts"][e] + 3 * rest[e])
            llega = np.array([(res.pts[:, e] >= k).mean() for k in range(MAXPTS + 1)])
            for obj, puesto in OBJETIVOS[cod]:
                c = curvas[obj]

                def umbral(q):
                    k = int(np.argmax(c >= q)) if (c >= q).any() else MAXPTS
                    return max(k, actual)
                desde = min(max(umbral(0.01), actual), maximo)
                hasta = min(max(umbral(0.995), desde), maximo, desde + FILAS_PTS - 1)
                base = [float((res.pos[:, e] <= puesto - 1).mean()), actual, int(rest[e]), desde, hasta, umbral(0.5), umbral(0.75), umbral(0.95)]
                for tipo, valores in (("cond", c), ("llega", llega)):
                    r += 1
                    for j, x in enumerate([f"{tipo}|{nombre(clave)}|{obj}"] + base + [float(v) for v in valores], 1):
                        dd.cell(r, j, x)
    equipos.sort()
    ult = r
    for i, (eq, cod) in enumerate(equipos, 2):          # lista de equipos y listas de objetivos, a la derecha
        dd.cell(i, MAXPTS + 12, eq)
        dd.cell(i, MAXPTS + 13, NOMBRES[cod])
    rangos = {}
    for k, cod in enumerate(OBJETIVOS):
        col = MAXPTS + 15 + k
        for i, (obj, _) in enumerate(OBJETIVOS[cod], 2):
            dd.cell(i, col, obj)
        rangos[cod] = f"Datos_puntos!${L(col)}$2:${L(col)}${len(OBJETIVOS[cod]) + 1}"

    ws = wb.create_sheet("Puntos necesarios")
    _titulo(ws, "¿Cuántos puntos necesito?", "Elige equipo y objetivo en las celdas amarillas.")
    for c, a in zip("ABCDE", (34, 20, 18, 30, 30)):
        ws.column_dimensions[c].width = a
    primero = next(iter(divs))
    _etiqueta(ws, 3, "Equipo")
    _etiqueta(ws, 4, "Objetivo")
    _celda(ws, 3, 2, next(e for e, c in equipos if c == primero), bold=True, fill="FFF2CC", size=11)
    _celda(ws, 4, 2, "Salvarse", bold=True, fill="FFF2CC", size=11)
    ws.merge_cells("B3:C3")
    ws.merge_cells("B4:C4")
    ne = len(equipos) + 1
    _lista(ws, "B3", f"=Datos_puntos!${L(MAXPTS + 12)}$2:${L(MAXPTS + 12)}${ne}")
    div = f"INDEX(Datos_puntos!${L(MAXPTS + 13)}$2:${L(MAXPTS + 13)}${ne},MATCH($B$3,Datos_puntos!${L(MAXPTS + 12)}$2:${L(MAXPTS + 12)}${ne},0))"
    _lista(ws, "B4", f'=IF({div}="{NOMBRES["SP1"]}",{rangos["SP1"]},{rangos["SP2"]})' if len(divs) == 2 else "=" + rangos[primero])
    clave = f"Datos_puntos!$A$2:$A${ult}"
    ws["H3"] = f'=IFERROR(MATCH("cond|"&$B$3&"|"&$B$4,{clave},0),"")'
    ws["H4"] = f'=IFERROR(MATCH("llega|"&$B$3&"|"&$B$4,{clave},0),"")'
    ws.column_dimensions["H"].hidden = True
    ws["D4"] = '=IF(ISNUMBER($H$3),"","← elige un objetivo de la lista (cambia con la división)")'
    ws["D4"].font = _f(italic=True, color="C62828")

    def dato(col, fila="$H$3"):
        return f"INDEX(Datos_puntos!${L(col)}$2:${L(col)}${ult},{fila})"
    ficha = [("Puntos ahora", 3, "0"), ("Partidos que le quedan", 4, "0"), ("Probabilidad de conseguirlo", 2, PCT1),
             ("Puntos para tenerlo al 50 %", 7, "0"), ("Puntos para tenerlo al 75 %", 8, "0"), ("Puntos para tenerlo casi hecho (95 %)", 9, "0")]
    for r, (txt, col, fmt) in enumerate(ficha, 6):
        _etiqueta(ws, r, txt)
        _celda(ws, r, 2, f'=IF(ISNUMBER($H$3),{dato(col)},"")', fmt=fmt, h="center", bold=True, size=11)
        if col >= 7:
            _celda(ws, r, 3, f'=IF(ISNUMBER($H$3),IF(B{r}>$B$6+3*$B$7,"ya no llega","faltan "&MAX(B{r}-$B$6,0)),"")', h="center")
    h = 13
    _cabecera(ws, h, ["Puntos al final", "Puntos que le faltan", "Victorias que son (mín.)", "Si acaba con esos puntos, lo consigue",
                      "Probabilidad de que llegue a esos puntos"], alto=44)
    for i in range(FILAS_PTS):
        r = h + 1 + i
        vacio = f'OR(NOT(ISNUMBER($H$3)),A{r}="")'
        _celda(ws, r, 1, f'=IF(ISNUMBER($H$3),IF({dato(5)}+{i}<={dato(6)},{dato(5)}+{i},""),"")', fmt="0", h="center", bold=True, borde=False)
        _celda(ws, r, 2, f'=IF({vacio},"",A{r}-$B$6)', fmt="0", h="center", borde=False)
        _celda(ws, r, 3, f'=IF({vacio},"",ROUNDUP(B{r}/3,0))', fmt="0", h="center", borde=False)
        for c, fila in ((4, "$H$3"), (5, "$H$4")):
            _celda(ws, r, c, f'=IF({vacio},"",INDEX(Datos_puntos!$J$2:${L(MAXPTS + 10)}${ult},{fila},A{r}+1))', fmt="0%", h="center", borde=False)
    fin = h + FILAS_PTS
    # bordes y bandas solo en las filas con datos
    zona = f"A{h + 1}:E{fin}"
    ws.conditional_formatting.add(zona, FormulaRule(formula=[f'AND($A{h + 1}<>"",MOD(ROW(),2)=1)'], fill=PatternFill("solid", bgColor=BANDA), border=BORDE))
    ws.conditional_formatting.add(zona, FormulaRule(formula=[f'$A{h + 1}<>""'], border=BORDE))
    ws.conditional_formatting.add(f"D{h + 1}:D{fin}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="63BE7B", showValue=True))
    ws.conditional_formatting.add(f"E{h + 1}:E{fin}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="8EA9DB", showValue=True))
    _nota(ws, fin + 2, "«Si acaba con esos puntos» se calcula con todos los equipos de la división en las simulaciones (el mismo listón para todos); "
                       "«que llegue» es propio del equipo elegido.")
    ws.freeze_panes = "A3"


# ------------------------------------------------------------------ lo que viene
def datos_viene(wb, divs: dict, n: int = 5) -> tuple[int, dict]:
    """Datos_viene: por equipo, sus n próximos partidos (texto), los puntos esperados de cada uno y la suma.

    Devuelve (última fila, {división: ancho de cada columna de partido, ajustado a su texto más largo})."""
    dd = wb.create_sheet("Datos_viene")
    _cabecera(dd, 1, ["Equipo"] + [f"Partido {k}" for k in range(1, n + 1)] + [f"Puntos esperados {k}" for k in range(1, n + 1)] + ["Suma"], None, alto=30)
    dd.column_dimensions["A"].width = 28
    for k in range(n):
        dd.column_dimensions[L(2 + k)].width = 40
    r, anchos = 1, {}
    for cod, (liga, _) in divs.items():
        largo = [0] * n
        pend = liga.pend.assign(_f=pd.to_datetime(liga.pend.fecha, errors="coerce")).sort_values(["_f", "jornada"])
        for eq in liga.equipos:
            textos, xps = [""] * n, [""] * n
            for k, p in enumerate(pend[(pend.local_id == eq) | (pend.visitante_id == eq)].head(n).itertuples(index=False)):
                casa = p.local_id == eq
                gana = float(p.p1 if casa else p.p2)
                textos[k] = f"{nombre(p.visitante_id if casa else p.local_id)} ({'C' if casa else 'F'}) · {100 * gana:.0f} %"
                xps[k] = round(3 * gana + float(p.pX), 3)
                largo[k] = max(largo[k], len(textos[k]))
            r += 1
            for j, v in enumerate([nombre(eq)] + textos + xps + [round(sum(x for x in xps if x != ""), 1)], 1):
                dd.cell(r, j, v)
        anchos[cod] = [max(round(0.71 * x + 0.2, 1), 20.0) for x in largo]
    return max(r, 2), anchos


# ------------------------------------------------------------------ clasificaciones alternativas
def tabla(partidos: pd.DataFrame, equipos: list, tipo: str) -> list[dict]:
    """Clasificación de los partidos jugados según `tipo` (ver TIPOS), ordenada por puntos, diferencia de goles y goles a favor."""
    filas = []
    orden = partidos.assign(_f=pd.to_datetime(partidos.fecha)).sort_values("_f", kind="stable")
    for eq in equipos:
        propios = []
        for p in orden.itertuples(index=False):
            if p.local_id == eq and tipo != "Como visitante":
                propios.append((int(p.gl), int(p.gv)))
            elif p.visitante_id == eq and tipo != "Como local":
                propios.append((int(p.gv), int(p.gl)))
        if tipo == "Últimos 5 partidos":
            propios = propios[-5:]
        signos = ["G" if a > b else ("E" if a == b else "P") for a, b in propios]
        gf, gc = sum(a for a, _ in propios), sum(b for _, b in propios)
        filas.append({"equipo": eq, "pj": len(propios), "g": signos.count("G"), "e": signos.count("E"), "p": signos.count("P"), "gf": gf, "gc": gc,
                      "pts": 3 * signos.count("G") + signos.count("E"), "forma": signos[-5:]})
    return sorted(filas, key=lambda x: (-x["pts"], -(x["gf"] - x["gc"]), -x["gf"], x["equipo"]))


def _jugados(liga) -> pd.DataFrame:
    """Partidos jugados con fecha (las ligas de producción la traen en jug_info)."""
    info = getattr(liga, "jug_info", None)
    return info if info is not None else liga.jug.assign(fecha=pd.date_range("2000-01-01", periods=len(liga.jug)))


# ------------------------------------------------------------------ rendimiento
def _lectura(d: float) -> str:
    if d >= 4:
        return "Muy por encima"
    if d >= 1.5:
        return "Por encima"
    if d <= -4:
        return "Muy por debajo"
    if d <= -1.5:
        return "Por debajo"
    return "En línea"


def hoja_rendimiento(wb, divs: dict, partidos: pd.DataFrame) -> None:
    ws = wb.create_sheet("Rendimiento")
    _titulo(ws, "¿Quién rinde por encima de lo esperado?",
            "Puntos reales frente a los que el modelo (v2) esperaba antes de cada partido, con lo que se sabía entonces. Con pocos partidos, mucha diferencia es azar.")
    for c, a in zip("ABCDEFG", (28, 8, 8, 14, 16, 12, 18)):
        ws.column_dimensions[c].width = a
    esperados = rendimiento.por_equipo(partidos)
    r = 4
    for cod, (liga, _) in divs.items():
        t = liga.tabla_actual(np.random.default_rng(0))
        puesto = {liga.equipos[e]: k for k, e in enumerate(t["orden"], 1)}
        ws.cell(r, 1, NOMBRES[cod]).font = _f(bold=True, size=13, color=OSCURO)
        r += 1
        _cabecera(ws, r, ["Equipo", "Puesto", "PJ", "Puntos reales", "Puntos esperados", "Diferencia", "Lectura"])
        primera = r + 1
        filas = [(eq, *esperados.get(eq, (0, 0, 0.0))) for eq in liga.equipos]
        for i, (eq, pj, reales, esp) in enumerate(sorted(filas, key=lambda x: -(x[2] - x[3]))):
            r += 1
            fondo = BANDA if i % 2 else None
            _celda(ws, r, 1, nombre(eq), bold=True, fill=fondo)
            _celda(ws, r, 2, puesto[eq], h="center", fill=fondo)
            _celda(ws, r, 3, pj, h="center", fill=fondo)
            _celda(ws, r, 4, reales, h="center", fill=fondo, bold=True)
            _celda(ws, r, 5, esp, fmt="0.0", h="center", fill=fondo)
            _celda(ws, r, 6, reales - esp, fmt="+0.0;-0.0;0.0", h="center", bold=True)
            _celda(ws, r, 7, _lectura(reales - esp), h="center", fill=fondo)
        ws.conditional_formatting.add(f"F{primera}:F{r}", ColorScaleRule(start_type="num", start_value=-8, start_color="F4A6A0", mid_type="num",
                                                                        mid_value=0, mid_color="FFFFFF", end_type="num", end_value=8, end_color="92D0A0"))
        r += 3
    _nota(ws, r - 1, "El modelo es prudente: tiende a acercar a todos a la media, así que los de arriba suelen salir en positivo y los de abajo en negativo.")
    ws.freeze_panes = "B4"
