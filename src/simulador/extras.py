"""Hojas adicionales del Excel del simulador: Puntos necesarios, lo que viene (datos de las hojas Resumen) y Rendimiento. Solo presentación."""
from __future__ import annotations

import numpy as np
import pandas as pd
from openpyxl.chart import AreaChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

from . import proyeccion, rendimiento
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
    _titulo(ws, "¿Quién lleva más puntos de los que tocaban?",
            "Puntos reales frente a tres referencias. Ordenado por la diferencia con las cuotas. Con pocos partidos, mucha diferencia es azar.")
    for c, a in zip("ABCDEFGHIJKLM", (28, 8, 6, 9, 11, 11, 11, 11, 11, 11, 3, 17, 25)):
        ws.column_dimensions[c].width = a
    esperados = rendimiento.por_equipo(partidos)
    r = 4
    for cod, (liga, _) in divs.items():
        t = liga.tabla_actual(np.random.default_rng(0))
        puesto = {liga.equipos[e]: k for k, e in enumerate(t["orden"], 1)}
        otros = proyeccion.segun_cuotas_y_ocasiones(liga, proyeccion.leer_partidos(cod))
        ws.cell(r, 1, NOMBRES[cod]).font = _f(bold=True, size=13, color=OSCURO)
        r += 1
        for c, txt, color in ((5, "Nuestro modelo", "2E75B6"), (7, "Las cuotas", "385723"), (9, "Las ocasiones", "7F6000"), (12, "¿Es normal, según las cuotas?", "385723")):
            ws.merge_cells(start_row=r, start_column=c, end_row=r, end_column=c + 1)
            x = ws.cell(r, c, txt)
            x.fill, x.font = PatternFill("solid", fgColor=color), _f(bold=True, color="FFFFFF")
            x.alignment = Alignment(horizontal="center")
        r += 1
        _cabecera(ws, r, ["Equipo", "Puesto", "PJ", "Puntos reales"] + ["Puntos esperados", "Diferencia"] * 3, alto=32)
        _cabecera(ws, r, ["Probabilidad de sumar eso o más", "Lectura"], col0=12, alto=32)
        primera = r + 1
        filas = [(eq, *esperados.get(eq, (0, 0, 0.0)), otros[eq]) for eq in liga.equipos]

        def dif(x):
            return x[2] - (x[4]["cuotas"] if x[4]["cuotas"] is not None else x[3])
        for i, (eq, pj, reales, esp, o) in enumerate(sorted(filas, key=lambda x: -dif(x))):
            r += 1
            fondo = BANDA if i % 2 else None
            _celda(ws, r, 1, nombre(eq), bold=True, fill=fondo)
            _celda(ws, r, 2, puesto[eq], h="center", fill=fondo)
            _celda(ws, r, 3, pj, h="center", fill=fondo)
            _celda(ws, r, 4, reales, h="center", fill=fondo, bold=True)
            for c, v in ((5, esp), (7, o["cuotas"]), (9, o["ocasiones"])):
                _celda(ws, r, c, "–" if v is None else v, fmt="0.0", h="center", fill=fondo)
                _celda(ws, r, c + 1, "–" if v is None else reales - v, fmt="+0.0;-0.0;0.0", h="center", bold=True)
            _celda(ws, r, 12, "–" if o["p_mas"] is None else o["p_mas"], fmt='[<0.001]"<0,1 %";0.0%', h="center", fill=fondo)
            _celda(ws, r, 13, _lectura(reales - esp) if o["p_mas"] is None else proyeccion.lectura(o["p_mas"], o["p_menos"]), h="center", fill=fondo)
        for c in "FHJ":
            ws.conditional_formatting.add(f"{c}{primera}:{c}{r}", ColorScaleRule(start_type="num", start_value=-8, start_color="F4A6A0", mid_type="num",
                                                                                mid_value=0, mid_color="FFFFFF", end_type="num", end_value=8, end_color="92D0A0"))
        for txt, color in (("bien", "92D0A0"), ("Mejor", "CBE9D2"), ("mal", "F4A6A0"), ("Peor", "F9D0CC")):
            ws.conditional_formatting.add(f"M{primera}:M{r}", FormulaRule(formula=[f'ISNUMBER(FIND("{txt}",$M{primera}))' if txt not in ("mal",) else f'RIGHT($M{primera},8)="para mal"'],
                                                                         fill=PatternFill("solid", bgColor=color), stopIfTrue=True))
        r += 3
    for i, txt in enumerate(("Nuestro modelo es prudente: acerca a todos a la media, así que los de arriba suelen salir en positivo y los de abajo en negativo. Las cuotas afinan más.",
                             "Las cuotas: media de las casas al cierre, sin su margen. Las ocasiones: los puntos que daban los goles esperados de cada partido; la diferencia es, sobre todo, acierto y suerte.",
                             "Con 20 equipos, lo normal es que uno o dos salgan como «excepcional» en cada sentido solo por azar.")):
        _nota(ws, r - 1 + i, txt)
    ws.freeze_panes = "B4"


# ------------------------------------------------------------------ rango de puntos, cortes y trayectoria
def datos_proyeccion(wb, divs: dict) -> None:
    """Datos_proyeccion (rango de puntos finales por equipo) y Datos_abanico (trayectoria, una fila por equipo y partido)."""
    dp = wb.create_sheet("Datos_proyeccion")
    _cabecera(dp, 1, ["Equipo", "Percentil 5", "Percentil 25", "Percentil 75", "Percentil 95", "Rango 90 %", "Rango 50 %"], [28] + [13] * 6, alto=30)
    da = wb.create_sheet("Datos_abanico")
    _cabecera(da, 1, ["Clave", "Partidos jugados", "Puntos reales", "Puntos esperados", "Percentil 5", "De 5 a 25", "De 25 a 75", "De 75 a 95"], [34] + [13] * 7, alto=30)
    r = q = 1
    for liga, res in divs.values():
        c = proyeccion.cuantiles(res.pts)
        tray = proyeccion.trayectoria(liga, res)
        for e, clave in enumerate(liga.equipos):
            r += 1
            a, b, d, f = (int(x) for x in c[:, e])
            for j, v in enumerate((nombre(clave), a, b, d, f, f"{a}–{f}", f"{b}–{d}"), 1):
                dp.cell(r, j, v)
            filas = tray[clave]
            hueco = proyeccion.MAX_PJ + 1 - len(filas)          # Primera tiene menos partidos: se alinea por el final
            for k, (real, media, p5, p25, p75, p95) in enumerate(filas):
                q += 1
                ultimo_real = real is not None and (k + 1 == len(filas) or filas[k + 1][0] is None)
                vals = (f"{nombre(clave)}|{hueco + k}", k, "" if real is None else real, media if real is None or ultimo_real else "",
                        p5, p25 - p5, p75 - p25, p95 - p75)
                for j, v in enumerate(vals, 1):
                    da.cell(q, j, v)


def cuadro_cortes(ws, r: int, c: int, cod: str, liga, res) -> None:
    """¿Con cuántos puntos se conseguirá cada objetivo? Debajo de la tabla de las hojas Resumen, desde la fila r y la columna c."""
    pts = np.sort(liga.tabla_actual(np.random.default_rng(0))["pts"])[::-1]
    objetivos = [(o, p) for o, p in OBJETIVOS[cod] if p <= liga.n]
    cortes = proyeccion.cortes(res.pts, [p for _, p in objetivos])
    ws.cell(r, c, "¿Con cuántos puntos se conseguirá? (desde hoy)").font = _f(bold=True, size=12, color=OSCURO)
    textos = ["Objetivo", "", "Puesto que lo marca", "Puntos de ese puesto hoy", "Puntos al final (media)", "9 de cada 10 veces"]
    _cabecera(ws, r + 1, textos, col0=c, alto=32)
    ws.merge_cells(start_row=r + 1, start_column=c, end_row=r + 1, end_column=c + 1)
    for i, (obj, p) in enumerate(objetivos, r + 2):
        media, a, b = cortes[p]
        ws.merge_cells(start_row=i, start_column=c, end_row=i, end_column=c + 1)
        for j, (v, fmt) in enumerate(((obj, None), (None, None), (f"{p}º", None), (int(pts[p - 1]), "0"), (media, "0.0"), (f"{a}–{b}", None)), c):
            _celda(ws, i, j, v, fmt=fmt, h=None if j == c else "center", bold=j in (c, c + 4))


def grafica_abanico(ws, de, celda: str) -> None:
    """Trayectoria de puntos del equipo elegido en la hoja Equipo: real hasta hoy y, después, media y franjas (en conjunto, 9 de cada 10 simulaciones)."""
    c0, n = 20, proyeccion.MAX_PJ + 1
    _cabecera(de, 1, ["Fila", "Partidos jugados", " ", "Si va mal", "Lo más normal (la mitad de las veces)", "Si va bien", "Puntos hasta hoy", "Puntos esperados"], None, col0=c0, alto=44)
    for s in range(n):
        r = 2 + s
        h = f"${L(c0)}{r}"
        de.cell(r, c0, f'=IFERROR(MATCH(Equipo!$B$3&"|{s}",Datos_abanico!$A:$A,0),"")')
        for j, (col, vacio) in enumerate((("B", '""'), ("E", "0"), ("F", "0"), ("G", "0"), ("H", "0")), 1):
            de.cell(r, c0 + j, f"=IF(ISNUMBER({h}),INDEX(Datos_abanico!${col}:${col},{h}),{vacio})")
        for j, col in ((6, "C"), (7, "D")):
            x = f"INDEX(Datos_abanico!${col}:${col},{h})"
            de.cell(r, c0 + j, f'=IF(ISNUMBER({h}),IF({x}="",NA(),{x}),NA())')
    cats = Reference(de, min_col=c0 + 1, min_row=2, max_row=1 + n)
    ar = AreaChart()
    ar.grouping = "stacked"
    ar.add_data(Reference(de, min_col=c0 + 2, max_col=c0 + 5, min_row=1, max_row=1 + n), titles_from_data=True)
    ar.set_categories(cats)
    for s, color in zip(ar.series, (None, "F8CBC6", "9DC3E6", "C6E7CF")):
        s.graphicalProperties.line.noFill = True
        if color:
            s.graphicalProperties.solidFill = color
        else:
            s.graphicalProperties.noFill = True
    li = LineChart()
    li.add_data(Reference(de, min_col=c0 + 6, max_col=c0 + 7, min_row=1, max_row=1 + n), titles_from_data=True)
    li.set_categories(cats)
    for s, raya in zip(li.series, ("solid", "sysDash")):
        s.graphicalProperties.line.solidFill = OSCURO
        s.graphicalProperties.line.width = 28000
        s.graphicalProperties.line.dashStyle = raya
        s.marker.symbol = "none"
        s.smooth = False
    ar.title = "Trayectoria de puntos: hasta hoy y lo que puede pasar"
    ar.x_axis.title, ar.y_axis.title = "Partidos jugados", "Puntos"
    ar.x_axis.delete = ar.y_axis.delete = False
    ar.x_axis.tickLblSkip = ar.x_axis.tickMarkSkip = 4
    ar.legend.position = "b"
    ar.title.overlay = ar.legend.overlay = ar.x_axis.title.overlay = ar.y_axis.title.overlay = False
    ar += li
    ar.height, ar.width = 8.5, 20
    ws.add_chart(ar, celda)


# ------------------------------------------------------------------ notas de 0 a 100
def datos_notas(wb, divs: dict) -> None:
    """Datos_notas: una fila por equipo y partido, con la nota de cada faceta (la suya y la del rival). Columna B: 1 = su último partido."""
    dn = wb.create_sheet("Datos_notas")
    fac = list(proyeccion.FACETAS)
    _cabecera(dn, 1, ["Equipo", "Partidos atrás"] + [f"{f} (equipo)" for f in fac] + [f"{f} (rival)" for f in fac], [28] + [12] * (1 + 2 * len(fac)), alto=44)
    r = 1
    for cod in divs:
        for x in proyeccion.notas(cod).itertuples(index=False):
            r += 1
            for j, v in enumerate((nombre(x[0]), *x[1:]), 1):
                dn.cell(r, j, v)


def cuadro_notas(ws, r: int, c: int) -> dict:
    """Notas del equipo de la hoja Equipo en sus últimos partidos, frente a las que dejan hacer a sus rivales. Devuelve su barra."""
    from . import deslizables
    fac = list(proyeccion.FACETAS)
    for k, a in enumerate((30, 11, 11, 12)):
        ws.column_dimensions[L(c + k)].width = a
    ws.cell(r, c, "Notas de 0 a 100").font = _f(bold=True, size=13, color=OSCURO)
    _etiqueta(ws, r + 1, "Contar sus últimos partidos ▸", c)
    n = f"${L(c + 1)}${r + 1}"
    _celda(ws, r + 1, c + 1, proyeccion.MAX_PJ, bold=True, fill="FFF2CC", h="center", size=12)
    _cabecera(ws, r + 2, ["Faceta", "Equipo", "Sus rivales", "Diferencia"], col0=c, alto=20)
    for i, f in enumerate(["NOTA GLOBAL"] + fac):
        q = r + 3 + i
        fondo = "D9E1F2" if i == 0 else (BANDA if i % 2 == 0 else None)
        _celda(ws, q, c, f, bold=i == 0, fill=fondo)
        for k in (0, 1):
            col = L(3 + i - 1 + k * len(fac))
            fx = (f"=IFERROR(AVERAGE({L(c + 1 + k)}{r + 4}:{L(c + 1 + k)}{r + 3 + len(fac)}),\"–\")" if i == 0 else
                  f'=IFERROR(AVERAGEIFS(Datos_notas!${col}:${col},Datos_notas!$A:$A,$B$3,Datos_notas!$B:$B,"<="&{n}),"–")')
            _celda(ws, q, c + 1 + k, fx, fmt="0", h="center", bold=True)
        a, b = f"{L(c + 1)}{q}", f"{L(c + 2)}{q}"
        _celda(ws, q, c + 3, f'=IF(AND(ISNUMBER({a}),ISNUMBER({b})),ROUND({a},0)-ROUND({b},0),"–")', fmt="+0;-0;0", h="center", bold=True)
    fin = r + 3 + len(fac)
    for k, color in ((1, "8EA9DB"), (2, "F4A6A0")):
        ws.conditional_formatting.add(f"{L(c + k)}{r + 3}:{L(c + k)}{fin}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=100, color=color, showValue=True))
    ws.conditional_formatting.add(f"{L(c + 3)}{r + 3}:{L(c + 3)}{fin}", ColorScaleRule(start_type="num", start_value=-30, start_color="F4A6A0", mid_type="num",
                                                                                      mid_value=0, mid_color="FFFFFF", end_type="num", end_value=30, end_color="92D0A0"))
    for i, t in enumerate(("Cada partido se compara con todos los de su división: 50 es lo normal, 100 lo mejor visto y 0 lo peor.",
                           "«Sus rivales» es lo que hacen los demás cuando juegan contra él: cuanto más bajo, mejor defiende.")):
        _nota(ws, fin + 1 + i, t, c)
    return deslizables.barra(n, (c + 1, 8, r, 18, c + 5, 40, r, 40), proyeccion.MAX_PJ, 1, proyeccion.MAX_PJ, 5)
