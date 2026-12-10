"""Hojas del Excel de la Champions que repiten lo hecho para Primera y Segunda (diciembre de 2026): Resumen con clasificación y lista
desplegable de jornada, Cambios, Fase de liga por jornada, Puntos necesarios, Equipo (con evolución), Rendimiento y los datos de apoyo.

Solo presentación. Reutiliza `simulador.historial` (vistas, cambios) y los estilos de `simulador.excel`; las situaciones salen de
`champions.jornadas` (una foto por jornada cerrada) y de la simulación de hoy.
"""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
from openpyxl.chart import LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule, FormulaRule
from openpyxl.styles import Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L

from simulador import historial as H
from simulador.excel import BANDA, BORDE, FUENTE, OSCURO, PCT1, PCT_MAPA, PCT_OCULTA, _cabecera, _celda, _f, _selector, _sin_solape, _titulo
from simulador.extras import TIPOS, _etiqueta, _lectura, _lista, _nota, tabla

from . import datos as D

COD = "CL"
NOMBRE_DIV = "Champions"
# zonas de la fase de liga (id, etiqueta, desde, hasta, tipo)
ZONAS = [("top8", "Octavos directos (1º-8º)", 1, 8, "bueno"), ("top24", "Sigue vivo (1º-24º)", 1, 24, "bueno"),
         ("elim", "Eliminado (25º-36º)", 25, 36, "malo")]
H.ZONAS_EXCEL[COD] = ZONAS
H.ZONAS_CAMBIOS[COD] = ["top8", "top24", "elim"]
CATEGORIAS = [("Octavos directos (1º-8º)", 1, 8, "63BE7B"), ("Play-off (9º-24º)", 9, 24, "8EA9DB"), ("Eliminado (25º-36º)", 25, 36, "F8696B")]
N = 36
PROXIMOS = 5
MAXPROX = 8
FILA_CAB = 4
COL_AUX = 40
NBLOQ = 4
TOP = H.TOP
MAXPTS = 24


def nombre(clave: str) -> str:
    return D.nombre_club(clave)


def _categoria(puesto: int) -> int:
    return next(k for k, (_, a, b, _) in enumerate(CATEGORIAS, 1) if a <= puesto <= b)


# ------------------------------------------------------------------ vistas
def hacer_vistas(fotos: dict, hoy: dict, fecha: dt.date) -> list[dict]:
    return H.vistas(COD, fotos, hoy, fecha)


def datos_jornadas(wb, vistas: list[dict]):
    """Datos_jornadas (una fila por situación y puesto medio) y Datos_listas (situaciones). Devuelve (última fila, rangos, filas)."""
    dj = wb.create_sheet("Datos_jornadas")
    cab = ["Clave", "Equipo", "Puesto actual", "Partidos jugados", "Puntos", "Puntos esperados", "Puesto medio", "Octavos directos", "Play-off",
           "Eliminado", "Sigue vivo", "Equipo|situación"] + [f"Puesto {j}" for j in range(1, N + 1)]
    _cabecera(dj, 1, cab, None, alto=30)
    dj.column_dimensions["A"].width = 46
    dj.column_dimensions["B"].width = 28
    r, filas = 1, {}
    for v in vistas:
        inicio = v["jornada"] == 0
        for i, e in enumerate(sorted(v["doc"]["equipos"], key=lambda e: (H.puesto_medio(e), e["puesto"])), 1):
            r += 1
            filas[(v["etiqueta"], e["equipo"])] = r - 1
            pos = e["posiciones"]
            fila = [f"{v['etiqueta']}|{i}", nombre(e["equipo"]), "" if inicio else e["puesto"], e["pj"], e["puntos"], round(e["puntos_esperados"], 1),
                    round(H.puesto_medio(e), 1), float(sum(pos[:8])), float(sum(pos[8:24])), float(sum(pos[24:])), float(sum(pos[:24])),
                    f"{nombre(e['equipo'])}|{v['etiqueta']}"] + [float(x) for x in pos]
            for c, x in enumerate(fila, 1):
                dj.cell(r, c, x)
    dl = wb.create_sheet("Datos_listas")
    _cabecera(dl, 1, ["Situación (Champions)", "Descripción"], [40, 100], col0=1, alto=30)
    for i, v in enumerate(vistas, 2):
        dl.cell(i, 1, v["etiqueta"])
        dl.cell(i, 2, v["descripcion"])
    u = len(vistas) + 1
    return max(r, 2), (f"Datos_listas!$A$2:$A${u}", f"Datos_listas!$B$2:$B${u}"), filas


def datos_clasif(wb, vistas: list[dict], wiki_df: pd.DataFrame, filas_dj: dict) -> int:
    dd = wb.create_sheet("Datos_clasif")
    _cabecera(dd, 1, ["Clave", "Equipo", "PJ", "G", "E", "P", "GF", "GC", "DG", "Pts", "F1", "F2", "F3", "F4", "F5", "Zona", "Fila en Datos_jornadas"], None, alto=30)
    dd.column_dimensions["A"].width = 60
    dd.column_dimensions["B"].width = 28
    jug = wiki_df[wiki_df.jugado.astype(bool)].rename(columns={"local": "local_id", "visitante": "visitante_id"})
    jug = jug.assign(gl=jug.gl.astype(int), gv=jug.gv.astype(int))
    r = 1
    for v in vistas:
        corte = v["doc"].get("fecha_corte")
        hasta = jug if corte is None or v["jornada"] is None else jug[jug.fecha <= pd.Timestamp(corte)]
        claves = [e["equipo"] for e in v["doc"]["equipos"]]
        oficial = {e["equipo"]: e["puesto"] for e in v["doc"]["equipos"]}
        for tipo in TIPOS:
            filas = tabla(hasta, claves, tipo)
            general = tipo == TIPOS[0] and v["jornada"] != 0
            if general:
                filas.sort(key=lambda x: oficial[x["equipo"]])
            for i, x in enumerate(filas, 1):
                r += 1
                forma = [""] * (5 - len(x["forma"])) + x["forma"]
                vals = [f"{v['etiqueta']}|{tipo}|{i}", nombre(x["equipo"]), x["pj"], x["g"], x["e"], x["p"], x["gf"], x["gc"], x["gf"] - x["gc"], x["pts"]] \
                    + forma + [_categoria(i) if general else 0, filas_dj[(v["etiqueta"], x["equipo"])]]
                for j, val in enumerate(vals, 1):
                    dd.cell(r, j, val)
    for i, t in enumerate(TIPOS, 2):
        dd.cell(i, 19, t)
    return max(r, 2)


def datos_viene(wb, prod: dict) -> tuple[int, int]:
    """Datos_viene: por equipo, sus próximos partidos (texto), los puntos esperados de cada uno y la suma de los primeros PROXIMOS."""
    dd = wb.create_sheet("Datos_viene")
    n = MAXPROX
    _cabecera(dd, 1, ["Equipo"] + [f"Partido {k}" for k in range(1, n + 1)] + [f"Puntos esperados {k}" for k in range(1, n + 1)] + ["Suma"], None, alto=30)
    dd.column_dimensions["A"].width = 28
    for k in range(n):
        dd.column_dimensions[L(2 + k)].width = 38
    t = prod["torneo"]
    pen = prod["wiki_df"][~prod["wiki_df"].jugado.astype(bool)].reset_index(drop=True)
    pen = pen.assign(p1=t.p_pend[:, 0], pX=t.p_pend[:, 1], p2=t.p_pend[:, 2]).sort_values(["fecha", "jornada"], kind="stable")
    r, largo = 1, 20
    for eq in t.clubes:
        textos, xps = [""] * n, [""] * n
        for k, p in enumerate(pen[(pen.local == eq) | (pen.visitante == eq)].head(n).itertuples(index=False)):
            casa = p.local == eq
            gana = float(p.p1 if casa else p.p2)
            textos[k] = f"{nombre(p.visitante if casa else p.local)} ({'C' if casa else 'F'}) · {100 * gana:.0f} %"
            xps[k] = round(3 * gana + float(p.pX), 3)
            largo = max(largo, round(0.71 * len(textos[k]) + 0.2, 1))
        r += 1
        for j, v in enumerate([nombre(eq)] + textos + xps + [round(sum(x for x in xps[:PROXIMOS] if x != ""), 1)], 1):
            dd.cell(r, j, v)
    return r, largo


# ------------------------------------------------------------------ Resumen
def resumen(wb, vistas, rango, ult_dj, ult_dc, ult_dv, ancho_viene, avisos, ultimo_resultado, validacion):
    ws = wb.create_sheet("Resumen")
    h = FILA_CAB
    cab = ["Puesto", "Equipo", "PJ", "G", "E", "P", "GF", "GC", "DG", "Pts", "Forma (antiguo → reciente)", "", "", "", "",
           "Puntos esperados al final", "Puesto medio esperado", "Octavos directos (1º-8º)", "Play-off (9º-24º)", "Eliminado (25º-36º)"]
    _titulo(ws, "Champions League 2026/27: clasificación de la fase de liga y cómo puede acabar")
    _cabecera(ws, h, cab, [8, 28, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 6, 7, 4, 4, 4, 4, 4, 11, 11, 14, 14, 14], alto=44)
    ws.merge_cells(start_row=h, start_column=11, end_row=h, end_column=15)
    for c in range(16, len(cab) + 1):
        ws.cell(h, c).fill = PatternFill("solid", fgColor="2E75B6")
    _selector(ws, 2, "Situación ▸", vistas[0]["etiqueta"], rango[0], 6, col_texto=1)
    _selector(ws, 2, "Tabla ▸", TIPOS[0], f"Datos_clasif!$S$2:$S${len(TIPOS) + 1}", 15, col_texto=8)
    v0 = len(cab) + 2
    ws.column_dimensions[L(v0 - 1)].width = 3
    cab_v = [f"Próximo {k} (desde hoy)" if k == 1 else f"Próximo {k}" for k in range(1, PROXIMOS + 1)] + ["Puntos esperados en esos partidos"]
    _cabecera(ws, h, cab_v, [ancho_viene] * PROXIMOS + [14], col0=v0, alto=44)
    for c in range(v0, v0 + PROXIMOS + 1):
        ws.cell(h, c).fill = PatternFill("solid", fgColor="385723")
    a = COL_AUX
    aux, aux_dj, aux_z, aux_v = L(a), L(a + 1), L(a + 2), L(a + 3)
    desc = f'IFERROR(INDEX({rango[1]},MATCH($B$2,{rango[0]},0)),"")'
    if avisos:
        ws.cell(1, a, "AVISO (simulación de hoy): " + " ".join(avisos))
        ws["B3"] = f'={desc}&"   ·   "&${aux}$1'
        ws["B3"].font = _f(bold=True, color="7F3F00")
    else:
        ws["B3"] = "=" + desc
        ws["B3"].font = _f(italic=True, color="404040")
    rc = f"Datos_clasif!$A$2:$A${ult_dc}"
    for i in range(1, N + 1):
        r = h + i
        ws.cell(r, a, f'=IFERROR(MATCH($B$2&"|"&$I$2&"|{i}",{rc},0),"")')
        ws.cell(r, a + 1, f'=IF(ISNUMBER(${aux}{r}),INDEX(Datos_clasif!$Q$2:$Q${ult_dc},${aux}{r}),"")')
        ws.cell(r, a + 2, f'=IF(ISNUMBER(${aux}{r}),INDEX(Datos_clasif!$P$2:$P${ult_dc},${aux}{r}),0)')
        fondo = BANDA if i % 2 == 0 else None
        _celda(ws, r, 1, f'=IF(ISNUMBER(${aux}{r}),{i},"")', h="center", bold=True, fill=fondo)
        for c in range(2, 16):
            z = f"INDEX(Datos_clasif!{L(c)}$2:{L(c)}${ult_dc},${aux}{r})"
            _celda(ws, r, c, f'=IF(ISNUMBER(${aux}{r}),IF({z}="","",{z}),"")', fill=fondo,
                   h=None if c == 2 else "center", bold=c in (2, 10), fmt="+0;-0;0" if c == 9 else None)

        def val(col):
            x = f"INDEX(Datos_jornadas!${L(col)}$2:${L(col)}${ult_dj},${aux_dj}{r})"
            return f'=IF(ISNUMBER(${aux_dj}{r}),IF({x}="","",{x}),"")'
        _celda(ws, r, 16, val(6), fmt="0.0", fill=fondo, h="center", bold=True)
        _celda(ws, r, 17, val(7), fmt="0.0", fill=fondo, h="center")
        for j, col in enumerate((8, 9, 10)):
            _celda(ws, r, 18 + j, val(col), fmt=PCT_OCULTA, fill=fondo, h="right")
        ws.cell(r, a + 3, f'=IFERROR(MATCH($B{r},Datos_viene!$A$2:$A${ult_dv},0),"")')
        for k in range(PROXIMOS + 1):
            col = L(2 + k) if k < PROXIMOS else L(2 + 2 * MAXPROX)
            x = f"INDEX(Datos_viene!${col}$2:${col}${ult_dv},${aux_v}{r})"
            _celda(ws, r, v0 + k, f'=IF(ISNUMBER(${aux_v}{r}),IF({x}="","",{x}),"")', fill=fondo,
                   h="center", size=9 if k < PROXIMOS else 10, bold=k == PROXIMOS, fmt="0.0" if k == PROXIMOS else None)
            if k < PROXIMOS:
                col_xp = L(2 + MAXPROX + k)
                y = f"INDEX(Datos_viene!${col_xp}$2:${col_xp}${ult_dv},${aux_v}{r})"
                ws.cell(r, a + 4 + k, f'=IF(ISNUMBER(${aux_v}{r}),IF({y}="","",{y}),"")')
    ult = h + N
    for k in range(a, a + 4 + PROXIMOS):
        ws.column_dimensions[L(k)].hidden = True
    for r in range(h, ult + 1):
        for c in (16, v0):
            x = ws.cell(r, c)
            x.border = Border(left=Side(style="medium", color="263238"), right=x.border.right, top=x.border.top, bottom=x.border.bottom)
    x0 = f"{L(a + 4)}{h + 1}"
    for cond, color in ((f"{x0}<0.95", "F4A6A0"), (f"{x0}<1.2", "F9D0CC"), (f"{x0}>=1.8", "92D0A0"), (f"{x0}>=1.5", "CBE9D2")):
        ws.conditional_formatting.add(f"{L(v0)}{h + 1}:{L(v0 + PROXIMOS - 1)}{ult}",
                                      FormulaRule(formula=[f"AND(ISNUMBER({x0}),{cond})"], fill=PatternFill("solid", bgColor=color), stopIfTrue=True))
    total = L(v0 + PROXIMOS)
    ws.conditional_formatting.add(f"{total}{h + 1}:{total}{ult}", ColorScaleRule(start_type="min", start_color="F4C7C3", mid_type="percentile", mid_value=50,
                                                                                mid_color="FFFFFF", end_type="max", end_color="C6E7CF"))
    for k, (_, _, _, col) in enumerate(CATEGORIAS, 1):
        ws.conditional_formatting.add(f"A{h + 1}:A{ult}", FormulaRule(formula=[f"${aux_z}{h + 1}={k}"], fill=PatternFill("solid", bgColor=col),
                                                                     font=Font(color="FFFFFF" if k == 3 else "263238")))
    for letra, color in (("G", "92D0A0"), ("E", "FFE699"), ("P", "F4A6A0")):
        ws.conditional_formatting.add(f"K{h + 1}:O{ult}", FormulaRule(formula=[f'K{h + 1}="{letra}"'], fill=PatternFill("solid", bgColor=color)))
    for j, color in enumerate(("63BE7B", "8EA9DB", "F8696B")):
        ws.conditional_formatting.add(f"{L(18 + j)}{h + 1}:{L(18 + j)}{ult}",
                                      DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color=color, showValue=True, minLength=0))
    ws.conditional_formatting.add(f"Q{h + 1}:Q{ult}", ColorScaleRule(start_type="min", start_color="C6E7CF", mid_type="percentile", mid_value=50,
                                                                    mid_color="FFFFFF", end_type="max", end_color="F4C7C3"))
    ws.freeze_panes = f"C{h + 1}"
    r = ult + 2
    ws.cell(r, 2, "Color del puesto (solo en la tabla General):").font = _f(italic=True, color="595959")
    for etq, _, _, col in CATEGORIAS:
        r += 1
        _celda(ws, r, 2, etq, fill=col, color="FFFFFF" if col == "F8696B" else "263238", h="center", size=9, bold=True)
    notas = ["G = ganado, E = empatado, P = perdido. «Tabla» cambia solo la clasificación (en local, visitante o últimos 5 el orden es por puntos, "
             "diferencia de goles y goles a favor); las predicciones de la derecha son siempre de la fase de liga completa.",
             "Cada barra es la probabilidad de acabar en esa zona; «–» = menos de 0,05 %. «Situación» permite ver hoy o tras cualquier jornada ya jugada.",
             "A la derecha del todo, los próximos partidos desde hoy: rival, (C) en casa o (F) fuera y probabilidad de ganar. Verde = favorable, rojo = difícil.",
             "Las probabilidades de octavos, cuartos, semifinales y campeón están en la hoja «Probabilidades»."]
    if validacion:
        notas.append(validacion)
    if not avisos and ultimo_resultado:
        notas.append(f"Datos al día: último resultado de la fase de liga el {pd.Timestamp(ultimo_resultado):%d/%m/%Y}.")
    r += 1
    for t in notas:
        r += 1
        ws.cell(r, 2, t).font = _f(italic=True, color="595959")
    ws.sheet_view.zoomScale = 100
    return ws


# ------------------------------------------------------------------ Fase de liga (mapa de calor por situación)
def fase_liga(wb, vistas, rango, ult_dj):
    ws = wb.create_sheet("Fase de liga")
    _titulo(ws, "Fase de liga: probabilidad de acabar en cada puesto", None)
    _selector(ws, 2, "Situación ▸", vistas[0]["etiqueta"], rango[0], 6, col_texto=1)
    ws["H2"] = "Cada fila suma 100 %. Puestos 1-8: octavos directos; 9-24: play-off; 25-36: eliminado. Más oscuro = más probable."
    ws["H2"].font = _f(italic=True, color="595959")
    tit = ["Equipo", "Puesto medio", "Puntos", "Puntos esperados"] + [str(p) for p in range(1, N + 1)]
    _cabecera(ws, 4, tit, [28, 9, 9, 10] + [5.5] * N)
    rj = f"Datos_jornadas!$A$2:$A${ult_dj}"
    for i in range(1, N + 1):
        r = 4 + i
        ws.cell(r, 45, f'=IFERROR(MATCH($B$2&"|{i}",{rj},0),"")')
        ws.column_dimensions[L(45)].hidden = True

        def dato(col):
            return f'=IF(ISNUMBER($AS{r}),INDEX(Datos_jornadas!${L(col)}$2:${L(col)}${ult_dj},$AS{r}),"")'
        _celda(ws, r, 1, dato(2), bold=True)
        _celda(ws, r, 2, dato(7), "0.0", h="center")
        _celda(ws, r, 3, dato(5), "0", h="center")
        _celda(ws, r, 4, dato(6), "0.0", h="center")
        for p in range(N):
            _celda(ws, r, 5 + p, dato(13 + p), PCT_MAPA, h="center", size=8)
    ws.conditional_formatting.add(f"E5:{L(4 + N)}{4 + N}", ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF", end_type="num", end_value=0.6, end_color="4472C4"))
    ws.conditional_formatting.add(f"B5:B{4 + N}", DataBarRule(start_type="num", start_value=1, end_type="num", end_value=36, color="FFC000", showValue=True))
    ws.freeze_panes = "E5"


# ------------------------------------------------------------------ Cambios
def cambios_hoja(wb, vistas):
    dc = wb.create_sheet("Datos_cambios")
    _cabecera(dc, 1, ["Clave", "Equipo", "Antes", "Ahora", "Cambio", "Puesto", "Puntos", "Resultados", "Zona"], None, alto=30)
    dc.column_dimensions["A"].width = 50
    lista, r = [], 1
    for par in H.pares_cambios(COD, vistas):
        etq = par["etiqueta_corta"][0].upper() + par["etiqueta_corta"][1:]
        lista.append((etq, par["descripcion"]))
        c = H.cambios(par["antes"], par["despues"], COD, nombre)

        def fila(clave, f, zona=""):
            nonlocal r
            r += 1
            for k, x in enumerate([clave, f["equipo"], f["antes"], f["despues"], f["cambio"], f"{f['puesto_antes']}º → {f['puesto_despues']}º",
                                   f"{f['puntos_antes']} → {f['puntos_despues']}", f["resultados"], zona], 1):
                dc.cell(r, k, x)

        for k, f in enumerate(c["destacados"], 1):
            fila(f"{etq}|0|{k}", f, f["zona"])
        for b, bl in enumerate(c["bloques"], 1):
            r += 1
            dc.cell(r, 1, f"{etq}|{b}|0")
            dc.cell(r, 2, f"{bl['titulo']} (cambio en {'puntos porcentuales' if bl['unidad'] == 'pp' else 'puntos'})")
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
    _cabecera(dl, 1, ["Jornada (cambios)", "Descripción"], [40, 100], col0=4, alto=30)
    for i, (e, d) in enumerate(lista, 2):
        dl.cell(i, 4, e)
        dl.cell(i, 5, d)
    fin = max(len(lista) + 1, 2)
    rl, rd = f"Datos_listas!$D$2:$D${fin}", f"Datos_listas!$E$2:$E${fin}"
    ws = wb.create_sheet("Cambios")
    _titulo(ws, "Cambios de la jornada: qué equipos han ganado o perdido más opciones")
    for col, a in zip("ABCDEFGH", (5, 28, 11, 11, 11, 13, 12, 70)):
        ws.column_dimensions[col].width = a
    if not lista:
        ws["B3"] = "Todavía no hay jornadas guardadas para comparar. La tarea diaria de GitHub guarda una simulación cuando termina cada jornada (data/champions/jornadas_2026_27)."
        ws["B3"].font = _f(italic=True, color="7F3F00")
        return
    _selector(ws, 2, "Jornada ▸", lista[0][0], rl, 8)
    ws["B3"] = f'=IFERROR(INDEX({rd},MATCH($C$2,{rl},0)),"")'
    ws["B3"].font = _f(italic=True, color="404040")
    ws["B4"] = (f"Solo aparecen los cambios de {round(100 * H.UMBRAL_PP)} puntos porcentuales o más ({H.UMBRAL_PUNTOS:.0f} punto en los puntos esperados). "
                "El cambio suma el efecto de los resultados y el de las nuevas probabilidades de los partidos que quedan.")
    ws["B4"].font = _f(italic=True, color="595959")
    rc = f"Datos_cambios!$A$2:$A${ult}"
    aux = "Z"

    def fila_datos(r, clave, cols):
        ws.cell(r, 26, f'=IFERROR(MATCH($C$2&"{clave}",{rc},0),"")')
        for c, (col_dc, fmt, h) in cols.items():
            fx = f'=IF(ISNUMBER(${aux}{r}),INDEX(Datos_cambios!${col_dc}$2:${col_dc}${ult},${aux}{r})&"","")'
            if col_dc == "E":
                fx = f'=IF(ISNUMBER(${aux}{r}),IF(INDEX(Datos_cambios!$E$2:$E${ult},${aux}{r})="","",INDEX(Datos_cambios!$E$2:$E${ult},${aux}{r})),"")'
            _celda(ws, r, c, fx, fmt=fmt, h=h, wrap=(c == 8))

    r = 6
    ws.cell(r, 2, "Lo más destacado").font = _f(bold=True, size=13, color=OSCURO)
    _cabecera(ws, r + 1, ["", "Equipo", "Antes", "Ahora", "Cambio (pp)", "Zona", "", "Resultados de la jornada"], alto=30)
    ws.merge_cells(start_row=r + 1, start_column=6, end_row=r + 1, end_column=7)
    for k in range(1, H.TOP_DESTACADOS + 1):
        rr = r + 1 + k
        fila_datos(rr, f"|0|{k}", {2: ("B", None, None), 3: ("C", None, "center"), 4: ("D", None, "center"), 5: ("E", "+0.0;-0.0;0.0", "center"),
                                   6: ("I", None, None), 8: ("H", None, None)})
        ws.merge_cells(start_row=rr, start_column=6, end_row=rr, end_column=7)
        ws.row_dimensions[rr].height = 30
    rangos = [f"E{r + 2}:E{r + 1 + H.TOP_DESTACADOS}"]
    r = r + 2 + H.TOP_DESTACADOS + 1
    for b in range(1, NBLOQ + 1):
        ws.cell(r, 26, f'=IFERROR(MATCH($C$2&"|{b}|0",{rc},0),"")')
        x = ws.cell(r, 2, f'=IF(ISNUMBER(${aux}{r}),INDEX(Datos_cambios!$B$2:$B${ult},${aux}{r}),"")')
        x.font = _f(bold=True, size=13, color=OSCURO)
        ws.row_dimensions[r].height = 22
        _cabecera(ws, r + 1, ["", "Equipo", "Antes", "Ahora", "Cambio", "Puesto", "Puntos", "Resultados de la jornada"], alto=30)
        for k in range(1, 2 * TOP + 1):
            rr = r + 1 + k
            _celda(ws, rr, 1, f'=IF(ISNUMBER(E{rr}),IF(E{rr}>0,"▲","▼"),"")', h="center", color="2E7D32" if k <= TOP else "C62828", bold=True)
            fila_datos(rr, f"|{b}|{k}", {2: ("B", None, None), 3: ("C", None, "center"), 4: ("D", None, "center"), 5: ("E", "+0.0;-0.0;0.0", "center"),
                                         6: ("F", None, "center"), 7: ("G", None, "center"), 8: ("H", None, None)})
            if k == TOP + 1:
                for c in range(1, 9):
                    y = ws.cell(rr, c)
                    y.border = Border(left=y.border.left, right=y.border.right, bottom=y.border.bottom, top=Side(style="medium", color="263238"))
        rangos.append(f"E{r + 2}:E{r + 1 + 2 * TOP}")
        r += 2 * TOP + 4
    for rng in rangos:
        c0 = rng.split(":")[0]
        ws.conditional_formatting.add(rng, FormulaRule(formula=[f"AND(ISNUMBER({c0}),{c0}>0)"], font=Font(name=FUENTE, size=10, bold=True, color="2E7D32"),
                                                       fill=PatternFill("solid", bgColor="E2F0D9")))
        ws.conditional_formatting.add(rng, FormulaRule(formula=[f"AND(ISNUMBER({c0}),{c0}<0)"], font=Font(name=FUENTE, size=10, bold=True, color="C62828"),
                                                       fill=PatternFill("solid", bgColor="FBE2E0")))
    ws.column_dimensions[aux].hidden = True
    ws.freeze_panes = "A5"


# ------------------------------------------------------------------ Puntos necesarios
OBJETIVOS = [("Octavos directos (top 8)", "en_top8"), ("Seguir vivo (top 24)", "en_top24")]


def _curva(filas: list[dict], clave: str, minimo: int = 30) -> np.ndarray:
    """P(objetivo | puntos finales = k) para k = 0..MAXPTS, creciente en k, con todos los equipos."""
    n = np.zeros(MAXPTS + 1)
    s = np.zeros(MAXPTS + 1)
    for f in filas:
        n[f["puntos"]], s[f["puntos"]] = f["casos"], f[clave]
    validos = np.where(n >= minimo)[0]
    if not len(validos):
        return np.zeros(MAXPTS + 1)
    v = np.maximum.accumulate(s[validos] / n[validos])
    return np.interp(np.arange(MAXPTS + 1), validos, v, left=0.0 if v[0] < 0.5 else v[0], right=1.0 if v[-1] > 0.5 else v[-1])


def puntos_necesarios(wb, prod: dict, pp: dict):
    """pp: resultado de instantaneas.por_puntos(torneo)."""
    t = prod["torneo"]
    clasif = {int(i): r for i, r in __import__("champions.salida", fromlist=["x"]).clasificacion_actual(prod).iterrows()}
    rest = np.bincount(t.pendientes[:, 0], minlength=t.n) + np.bincount(t.pendientes[:, 1], minlength=t.n) if len(t.pendientes) else np.zeros(t.n, int)
    total = pp["n_simulaciones"]
    curvas = {o: _curva(pp["global"], clave) for o, clave in OBJETIVOS}
    dd = wb.create_sheet("Datos_puntos")
    _cabecera(dd, 1, ["Clave", "Prob. objetivo", "Puntos actuales", "Partidos restantes", "Desde", "Hasta", "Con 50 %", "Con 75 %", "Con 95 %"]
              + [str(k) for k in range(MAXPTS + 1)], None, alto=20)
    dd.column_dimensions["A"].width = 52
    r, nombres = 1, []
    for e, clave in enumerate(t.clubes):
        nom = nombre(clave)
        nombres.append(nom)
        actual, maximo = int(clasif[e]["pts"]), min(int(clasif[e]["pts"] + 3 * rest[e]), MAXPTS)
        dist = np.zeros(MAXPTS + 1)
        for f in pp["equipos"][clave]:
            dist[f["puntos"]] = f["casos"]
        llega = dist[::-1].cumsum()[::-1] / max(dist.sum(), 1)
        for obj, ck in OBJETIVOS:
            c = curvas[obj]
            filas = pp["equipos"][clave]
            prob = sum(f[ck] for f in filas) / max(sum(f["casos"] for f in filas), 1)

            def umbral(q):
                k = int(np.argmax(c >= q)) if (c >= q).any() else MAXPTS
                return max(k, actual)
            desde = min(max(umbral(0.01), actual), maximo)
            hasta = min(max(umbral(0.995), desde), maximo)
            base = [float(prob), actual, int(rest[e]), desde, hasta, umbral(0.5), umbral(0.75), umbral(0.95)]
            for tipo, valores in (("cond", c), ("llega", llega)):
                r += 1
                for j, x in enumerate([f"{tipo}|{nom}|{obj}"] + base + [float(v) for v in valores], 1):
                    dd.cell(r, j, x)
    ult = r
    colA = MAXPTS + 12
    for i, nom in enumerate(sorted(nombres), 2):
        dd.cell(i, colA, nom)
    for i, (obj, _) in enumerate(OBJETIVOS, 2):
        dd.cell(i, colA + 2, obj)
    ws = wb.create_sheet("Puntos necesarios")
    _titulo(ws, "¿Cuántos puntos necesito?", "Elige equipo y objetivo en las celdas amarillas. Puntos de la fase de liga (8 partidos, máximo 24).")
    for c, a in zip("ABCDE", (34, 20, 18, 30, 30)):
        ws.column_dimensions[c].width = a
    _etiqueta(ws, 3, "Equipo")
    _etiqueta(ws, 4, "Objetivo")
    _celda(ws, 3, 2, sorted(nombres)[0], bold=True, fill="FFF2CC", size=11)
    _celda(ws, 4, 2, OBJETIVOS[0][0], bold=True, fill="FFF2CC", size=11)
    ws.merge_cells("B3:C3")
    ws.merge_cells("B4:C4")
    _lista(ws, "B3", f"=Datos_puntos!${L(colA)}$2:${L(colA)}${len(nombres) + 1}")
    _lista(ws, "B4", f"=Datos_puntos!${L(colA + 2)}$2:${L(colA + 2)}${len(OBJETIVOS) + 1}")
    clave = f"Datos_puntos!$A$2:$A${ult}"
    ws["H3"] = f'=IFERROR(MATCH("cond|"&$B$3&"|"&$B$4,{clave},0),"")'
    ws["H4"] = f'=IFERROR(MATCH("llega|"&$B$3&"|"&$B$4,{clave},0),"")'
    ws.column_dimensions["H"].hidden = True

    def dato(col, fila="$H$3"):
        return f"INDEX(Datos_puntos!${L(col)}$2:${L(col)}${ult},{fila})"
    for r_, (txt, col, fmt) in enumerate([("Puntos ahora", 3, "0"), ("Partidos que le quedan", 4, "0"), ("Probabilidad de conseguirlo", 2, PCT1),
                                          ("Puntos para tenerlo al 50 %", 7, "0"), ("Puntos para tenerlo al 75 %", 8, "0"),
                                          ("Puntos para tenerlo casi hecho (95 %)", 9, "0")], 6):
        _etiqueta(ws, r_, txt)
        _celda(ws, r_, 2, f'=IF(ISNUMBER($H$3),{dato(col)},"")', fmt=fmt, h="center", bold=True, size=11)
        if col >= 7:
            _celda(ws, r_, 3, f'=IF(ISNUMBER($H$3),IF(B{r_}>$B$6+3*$B$7,"ya no llega","faltan "&MAX(B{r_}-$B$6,0)),"")', h="center")
    h = 13
    _cabecera(ws, h, ["Puntos al final", "Puntos que le faltan", "Victorias que son (mín.)", "Si acaba con esos puntos, lo consigue",
                      "Probabilidad de que llegue a esos puntos"], alto=44)
    filas = MAXPTS + 1
    for i in range(filas):
        r = h + 1 + i
        vacio = f'OR(NOT(ISNUMBER($H$3)),A{r}="")'
        _celda(ws, r, 1, f'=IF(ISNUMBER($H$3),IF({dato(5)}+{i}<={dato(6)},{dato(5)}+{i},""),"")', fmt="0", h="center", bold=True, borde=False)
        _celda(ws, r, 2, f'=IF({vacio},"",A{r}-$B$6)', fmt="0", h="center", borde=False)
        _celda(ws, r, 3, f'=IF({vacio},"",ROUNDUP(B{r}/3,0))', fmt="0", h="center", borde=False)
        for c, fila in ((4, "$H$3"), (5, "$H$4")):
            _celda(ws, r, c, f'=IF({vacio},"",INDEX(Datos_puntos!$J$2:${L(MAXPTS + 10)}${ult},{fila},A{r}+1))', fmt="0%", h="center", borde=False)
    fin = h + filas
    zona = f"A{h + 1}:E{fin}"
    ws.conditional_formatting.add(zona, FormulaRule(formula=[f'AND($A{h + 1}<>"",MOD(ROW(),2)=1)'], fill=PatternFill("solid", bgColor=BANDA), border=BORDE))
    ws.conditional_formatting.add(zona, FormulaRule(formula=[f'$A{h + 1}<>""'], border=BORDE))
    ws.conditional_formatting.add(f"D{h + 1}:D{fin}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="63BE7B", showValue=True))
    ws.conditional_formatting.add(f"E{h + 1}:E{fin}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="8EA9DB", showValue=True))
    _nota(ws, fin + 2, "«Si acaba con esos puntos» se calcula con los 36 equipos en las simulaciones (el mismo listón para todos); «que llegue» es propio del equipo elegido. "
                       f"Basado en {total:,} simulaciones de la fase de liga.".replace(",", "."))
    ws.freeze_panes = "A3"


# ------------------------------------------------------------------ Equipo
def equipo_hoja(wb, vistas, prod: dict, doc_hoy: dict, ult_dj, ult_dv):
    """Ficha de un equipo: situación de hoy, próximos partidos y evolución jornada a jornada (con gráfica)."""
    de = wb.create_sheet("Datos_equipo")
    campos = ["puesto_actual", "partidos_jugados", "puntos_actuales", "puntos_esperados", "puesto_medio", "elo", "p_top8", "p_playoff", "p_eliminado_liga",
              "p_octavos", "p_cuartos", "p_semifinales", "p_final", "p_campeon"]
    _cabecera(de, 1, ["Equipo", "País"] + campos, None, alto=30)
    eq = sorted(doc_hoy["equipos"], key=lambda e: nombre(e["clave"]))
    for i, e in enumerate(eq, 2):
        for j, x in enumerate([nombre(e["clave"]), e["pais"]] + [e[c] for c in campos], 1):
            de.cell(i, j, x)
    ne = len(eq) + 1
    ws = wb.create_sheet("Equipo")
    _titulo(ws, "Ficha de un equipo", "Elige el equipo en la celda amarilla: situación de hoy, próximos partidos y evolución tras cada jornada.")
    for c, a in zip("ABCDEFG", (30, 14, 14, 14, 14, 14, 14)):
        ws.column_dimensions[c].width = a
    _etiqueta(ws, 3, "Equipo")
    _celda(ws, 3, 2, "Real Madrid" if any(nombre(e["clave"]) == "Real Madrid" for e in eq) else nombre(eq[0]["clave"]), bold=True, fill="FFF2CC", size=12)
    ws.merge_cells("B3:C3")
    _lista(ws, "B3", f"=Datos_equipo!$A$2:$A${ne}")
    ws["H3"] = f'=IFERROR(MATCH($B$3,Datos_equipo!$A$2:$A${ne},0),"")'
    ws.column_dimensions["H"].hidden = True

    def d(col):
        return f"INDEX(Datos_equipo!${L(col)}$2:${L(col)}${ne},$H$3)"
    ficha = [("País", 2, None), ("Puesto actual", 3, "0"), ("Partidos jugados", 4, "0"), ("Puntos", 5, "0"), ("Puntos esperados al final", 6, "0.0"),
             ("Puesto medio esperado", 7, "0.0"), ("Elo europeo", 8, "0"), ("Octavos directos (1º-8º)", 9, PCT_OCULTA), ("Play-off (9º-24º)", 10, PCT_OCULTA),
             ("Eliminado en la fase de liga", 11, PCT_OCULTA), ("Llega a octavos", 12, PCT_OCULTA), ("Llega a cuartos", 13, PCT_OCULTA),
             ("Llega a semifinales", 14, PCT_OCULTA), ("Llega a la final", 15, PCT_OCULTA), ("Campeón", 16, PCT_OCULTA)]
    for i, (txt, col, fmt) in enumerate(ficha):
        r = 5 + i
        _etiqueta(ws, r, txt)
        _celda(ws, r, 2, f'=IF(ISNUMBER($H$3),{d(col)},"")', fmt=fmt, h="center", bold=True)
    for r in (12, 13, 14):
        ws.conditional_formatting.add(f"B{r}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="63BE7B", showValue=True))
    r0 = 5 + len(ficha) + 1
    ws.cell(r0, 1, "Próximos partidos").font = _f(bold=True, size=13, color=OSCURO)
    _cabecera(ws, r0 + 1, ["Partido", "Puntos esperados"], alto=34)
    ws.merge_cells(start_row=r0 + 1, start_column=2, end_row=r0 + 1, end_column=2)
    ws.cell(r0 + 1, 3, None)
    ws["I3"] = f'=IFERROR(MATCH($B$3,Datos_viene!$A$2:$A${ult_dv},0),"")'
    ws.column_dimensions["I"].hidden = True
    ws.column_dimensions["A"].width = 38
    for k in range(MAXPROX):
        r = r0 + 2 + k
        _celda(ws, r, 1, f'=IF(ISNUMBER($I$3),INDEX(Datos_viene!${L(2 + k)}$2:${L(2 + k)}${ult_dv},$I$3)&"","")', size=10)
        _celda(ws, r, 2, f'=IF(ISNUMBER($I$3),IF(INDEX(Datos_viene!${L(2 + MAXPROX + k)}$2:${L(2 + MAXPROX + k)}${ult_dv},$I$3)="","",'
                         f'INDEX(Datos_viene!${L(2 + MAXPROX + k)}$2:${L(2 + MAXPROX + k)}${ult_dv},$I$3)),"")', fmt="0.00", h="center")
    # evolución: de la más antigua a la de hoy
    r1 = r0 + 2 + MAXPROX + 2
    ws.cell(r1, 1, "Evolución tras cada jornada").font = _f(bold=True, size=13, color=OSCURO)
    _cabecera(ws, r1 + 1, ["Situación", "Puesto", "Puntos", "Puntos esperados", "Octavos directos", "Sigue vivo (top 24)", "Puesto medio"], alto=34)
    rj = f"Datos_jornadas!$L$2:$L${ult_dj}"
    orden = list(reversed(vistas))
    for i, v in enumerate(orden):
        r = r1 + 2 + i
        etq_corta = "Hoy" if v["jornada"] is None else ("Inicio" if v["jornada"] == 0 else f"Jornada {v['jornada']}")
        _celda(ws, r, 1, etq_corta, bold=True)
        ws.cell(r, 9, f'=IFERROR(MATCH($B$3&"|{v["etiqueta"]}",{rj},0),"")')
        for c, (col, fmt) in enumerate([(3, "0"), (5, "0"), (6, "0.0"), (8, PCT1), (11, PCT1), (7, "0.0")], 2):
            x = f"INDEX(Datos_jornadas!${L(col)}$2:${L(col)}${ult_dj},$I{r})"
            _celda(ws, r, c, f'=IF(ISNUMBER($I{r}),IF({x}="","",{x}),"")', fmt=fmt, h="center")
    ult_ev = r1 + 1 + len(orden)
    ch = LineChart()
    ch.title = "Probabilidad de octavos directos y de seguir vivo"
    ch.add_data(Reference(ws, min_col=5, max_col=6, min_row=r1 + 1, max_row=ult_ev), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=r1 + 2, max_row=ult_ev))
    ch.y_axis.number_format = "0%"
    ch.y_axis.scaling.min, ch.y_axis.scaling.max = 0, 1
    ch.x_axis.delete = ch.y_axis.delete = False
    ch.legend.position = "b"
    for sr, col in zip(ch.series, ("2E7D32", OSCURO)):
        sr.graphicalProperties.line.solidFill = col
        sr.graphicalProperties.line.width = 28000
        sr.marker.symbol = "circle"
        sr.marker.size = 5
        sr.marker.graphicalProperties.solidFill = col
        sr.marker.graphicalProperties.line.solidFill = col
        sr.smooth = False
    _sin_solape(ch)
    ch.height, ch.width = 9, 20
    ws.add_chart(ch, "D5")  # junto a la ficha: acaba antes de la tabla de evolución
    ws.freeze_panes = "A4"


# ------------------------------------------------------------------ Rendimiento
def rendimiento(wb, vistas, prod: dict):
    """Puntos reales frente a los esperados antes de cada partido, con la p de la última foto previa a ese partido."""
    fotos = sorted((v for v in vistas if v["jornada"] is not None), key=lambda v: v["jornada"])
    wd = prod["wiki_df"]
    jug = wd[wd.jugado.astype(bool)]
    reales, esp, pj = {}, {}, {}

    def suma(eq, pts, xp):
        reales[eq] = reales.get(eq, 0) + pts
        esp[eq] = esp.get(eq, 0.0) + xp
        pj[eq] = pj.get(eq, 0) + 1
    for r in jug.itertuples():
        previas = [v for v in fotos if v["doc"]["fecha_corte"] < str(r.fecha.date())]
        p = None
        for v in reversed(previas):
            p = next((x["p"] for x in v["doc"].get("partidos_pendientes", []) if x["local"] == r.local and x["visitante"] == r.visitante), None)
            if p:
                break
        if p is None:
            continue
        gl, gv = int(r.gl), int(r.gv)
        suma(r.local, 3 if gl > gv else int(gl == gv), 3 * p[0] + p[1])
        suma(r.visitante, 3 if gv > gl else int(gl == gv), 3 * p[2] + p[1])
    ws = wb.create_sheet("Rendimiento")
    _titulo(ws, "¿Quién rinde por encima de lo esperado?",
            "Puntos reales frente a los que el modelo esperaba antes de cada partido, con lo que se sabía entonces. Con pocos partidos, mucha diferencia es azar.")
    for c, a in zip("ABCDEFG", (28, 8, 8, 14, 16, 12, 18)):
        ws.column_dimensions[c].width = a
    clasif = {e["equipo"]: e["puesto"] for e in vistas[0]["doc"]["equipos"]}
    _cabecera(ws, 4, ["Equipo", "Puesto", "PJ", "Puntos reales", "Puntos esperados", "Diferencia", "Lectura"])
    filas = sorted(((c, pj.get(c, 0), reales.get(c, 0), esp.get(c, 0.0)) for c in prod["torneo"].clubes), key=lambda x: -(x[2] - x[3]))
    for i, (c, n, rl, xp) in enumerate(filas):
        r = 5 + i
        fondo = BANDA if i % 2 else None
        _celda(ws, r, 1, nombre(c), bold=True, fill=fondo)
        _celda(ws, r, 2, clasif[c], h="center", fill=fondo)
        _celda(ws, r, 3, n, h="center", fill=fondo)
        _celda(ws, r, 4, rl, h="center", fill=fondo, bold=True)
        _celda(ws, r, 5, xp, fmt="0.0", h="center", fill=fondo)
        _celda(ws, r, 6, rl - xp, fmt="+0.0;-0.0;0.0", h="center", bold=True)
        _celda(ws, r, 7, _lectura(rl - xp), h="center", fill=fondo)
    ws.conditional_formatting.add(f"F5:F{4 + len(filas)}", ColorScaleRule(start_type="num", start_value=-6, start_color="F4A6A0", mid_type="num", mid_value=0,
                                                                         mid_color="FFFFFF", end_type="num", end_value=6, end_color="92D0A0"))
    _nota(ws, 6 + len(filas), "El modelo es prudente: tiende a acercar a todos a la media, así que los de arriba suelen salir en positivo y los de abajo en negativo.")
    ws.freeze_panes = "B5"
