"""Excel del simulador (openpyxl, sin macros): clasificación, posiciones, zonas, partidos clave, calendario, selector de equipo."""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

from .config import EXCEL_SALIDA, NOMBRES, RESUMEN_VALIDACION, ZONAS

# Categorías excluyentes para las barras apiladas (suman 100 %)
EXCLUSIVAS = {
    "SP1": [("Título", 1, 1), ("Europa (2-7)", 2, 7), ("Zona media (8-17)", 8, 17), ("Descenso (18-20)", 18, 20)],
    "SP2": [("Ascenso directo (1-2)", 1, 2), ("Playoff (3-6)", 3, 6), ("Zona media (7-18)", 7, 18), ("Descenso (19-22)", 19, 22)],
}
COLORES = ["2E7D32", "81C784", "BDBDBD", "C62828"]
CAB = PatternFill("solid", fgColor="1F3864")
FCAB = Font(bold=True, color="FFFFFF")


def _cabecera(ws, fila, textos, ancho=None):
    for j, t in enumerate(textos, 1):
        c = ws.cell(fila, j, t)
        c.fill, c.font = CAB, FCAB
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    if ancho:
        for j, a in enumerate(ancho, 1):
            ws.column_dimensions[L(j)].width = a


def _estado_validacion() -> str:
    if RESUMEN_VALIDACION.exists():
        try:
            r = json.loads(RESUMEN_VALIDACION.read_text(encoding="utf-8"))
            return r.get("texto_estado", "Validación retrospectiva ejecutada: ver docs/simulador/validacion_simulador.md.")
        except ValueError:
            pass
    return "Validación retrospectiva todavía no ejecutada (python -m simulador.validar)."


def construir(divs: dict, metas: dict, n_sims: int, semilla: int, ruta: Path = EXCEL_SALIDA) -> Path:
    """divs: {codigo: (liga, resultado)}."""
    wb = Workbook()
    ayuda = wb.active
    ayuda.title = "Ayuda"
    filas_pos, filas_cal = [], []
    for cod, (liga, res) in divs.items():
        _hojas_division(wb, cod, liga, res, filas_pos, filas_cal)
    _hoja_equipo(wb, filas_pos, filas_cal)
    _hoja_ayuda(ayuda, divs, metas, n_sims, semilla)
    wb.move_sheet("Equipo", offset=-(len(wb.sheetnames) - 2))
    wb.calculation.fullCalcOnLoad = True
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp.xlsx")
    wb.save(tmp)
    os.replace(tmp, ruta)
    return ruta


def _hojas_division(wb, cod, liga, res, filas_pos, filas_cal):
    n = liga.n
    t = liga.tabla_actual(np.random.default_rng(0))
    P = res.posiciones()
    pe = res.puntos_esperados()
    pj = t["pj"]
    # --- clasificación actual
    ws = wb.create_sheet(f"{cod} Clasificación")
    _cabecera(ws, 1, ["Puesto", "Equipo", "PJ", "G", "E", "P", "GF", "GC", "DG", "Pts"], [8, 22, 6, 6, 6, 6, 7, 7, 7, 7])
    jug = liga.jug
    for k, e in enumerate(t["orden"]):
        h = jug[jug.local_id == liga.equipos[e]]
        a = jug[jug.visitante_id == liga.equipos[e]]
        g = int((h.gl > h.gv).sum() + (a.gv > a.gl).sum())
        em = int((h.gl == h.gv).sum() + (a.gv == a.gl).sum())
        ws.append([k + 1, liga.equipos[e], int(pj[e]), g, em, int(pj[e]) - g - em, int(t["gf"][e]), int(t["gc"][e]),
                   int(t["gf"][e] - t["gc"][e]), int(t["pts"][e])])
    ws.cell(n + 3, 2, "Desempates de LaLiga (mini-liga, diferencia de goles general, goles a favor); detalle en Ayuda.")
    ws.freeze_panes = "C2"
    # --- probabilidades por puesto
    ws = wb.create_sheet(f"{cod} Posiciones")
    _cabecera(ws, 1, ["Equipo", "Pts act.", "Pts esp."] + [f"{j}º" for j in range(1, n + 1)], [22, 8, 8] + [6.5] * n)
    orden_eq = np.argsort(res.pos.mean(0))
    for r, e in enumerate(orden_eq, 2):
        ws.cell(r, 1, liga.equipos[e])
        ws.cell(r, 2, int(t["pts"][e]))
        ws.cell(r, 3, round(float(pe[e]), 1))
        for j in range(n):
            c = ws.cell(r, 4 + j, float(P[e, j]))
            c.number_format = "0%" if P[e, j] >= 0.005 else "0.0%"
    ws.conditional_formatting.add(f"D2:{L(3 + n)}{n + 1}", ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF",
                                                                           mid_type="num", mid_value=0.25, mid_color="9BD3A8",
                                                                           end_type="num", end_value=0.8, end_color="1B7F3B"))
    ws.freeze_panes = "D2"
    ws.cell(n + 3, 1, "Cada fila suma 100 %. Probabilidad de acabar en cada puesto de la clasificación de liga.")
    # --- resumen por zona
    ws = wb.create_sheet(f"{cod} Zonas")
    exc = EXCLUSIVAS[cod]
    zon = ZONAS[cod]
    cab = ["Equipo", "Pts act.", "Pts esp."] + [f"P({z[1]}) [{z[2]}-{z[3]}]" for z in zon]
    if cod == "SP2":
        cab += ["P(ascenso vía playoff)", "P(ascenso total)"]
    cab += [e[0] for e in exc]
    _cabecera(ws, 1, cab, [22, 8, 8] + [14] * (len(cab) - 3))
    ws.row_dimensions[1].height = 45
    orden_pe = np.argsort(-pe)
    ppo = res.p_ascenso_playoff()
    for r, e in enumerate(orden_pe, 2):
        fila = [liga.equipos[e], int(t["pts"][e]), round(float(pe[e]), 1)]
        fila += [float(res.prob_zona(z[2], z[3])[e]) for z in zon]
        if cod == "SP2":
            pa = float(res.prob_zona(1, 2)[e])
            fila += [float(ppo[e]) if ppo is not None else None, pa + (float(ppo[e]) if ppo is not None else 0.0)]
        fila += [float(res.prob_zona(a, b)[e]) for _, a, b in exc]
        for j, v in enumerate(fila, 1):
            c = ws.cell(r, j, v)
            if j > 3:
                c.number_format = "0.0%"
    n_cols = len(cab)
    c0 = n_cols - len(exc) + 1
    ch = BarChart()
    ch.type, ch.grouping, ch.overlap = "bar", "percentStacked", 100
    ch.title = f"{NOMBRES[cod]}: probabilidad por zona de cada equipo"
    ch.add_data(Reference(ws, min_col=c0, max_col=n_cols, min_row=1, max_row=n + 1), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=n + 1))
    for s, col in zip(ch.series, COLORES):
        s.graphicalProperties.solidFill = col
    ch.y_axis.scaling.min = 0
    ch.x_axis.scaling.orientation = "maxMin"
    ch.height, ch.width = 14 + n * 0.45, 24
    ws.add_chart(ch, f"A{n + 4}")
    ch2 = BarChart()
    ch2.type, ch2.grouping = "col", "clustered"
    ch2.title = f"{NOMBRES[cod]}: puntos actuales y esperados al final"
    ch2.add_data(Reference(ws, min_col=2, max_col=3, min_row=1, max_row=n + 1), titles_from_data=True)
    ch2.set_categories(Reference(ws, min_col=1, min_row=2, max_row=n + 1))
    ch2.height, ch2.width = 12, 24
    ws.add_chart(ch2, f"A{n + 4 + int(14 + n * 0.45) * 2 + 2}")
    ws.freeze_panes = "B2"
    if cod == "SP2":
        ws.cell(n + 2, 1, "El playoff (3.º-6.º) no cambia la clasificación de liga; 'ascenso vía playoff' se calcula aparte (ver Ayuda).")
    # --- partidos clave
    ws = wb.create_sheet(f"{cod} Partidos clave")
    pc = res.partidos_clave(25)
    _cabecera(ws, 1, ["Jornada", "Fecha", "Local", "Visitante", "Equipo más afectado", "Zona", "P si gana local", "P si empate",
                      "P si gana visitante", "Oscilación (pp)"], [9, 12, 20, 20, 22, 12, 13, 13, 14, 14])
    for r, f in enumerate(pc.itertuples(index=False), 2):
        vals = [f.jornada, f.fecha, f.local, f.visitante, f.equipo_afectado, f.zona, f.P_si_gana_local, f.P_si_empate,
                f.P_si_gana_visitante, f.oscilacion_pp]
        for j, v in enumerate(vals, 1):
            c = ws.cell(r, j, v)
            if j in (7, 8, 9):
                c.number_format = "0.0%"
            if j == 10:
                c.number_format = "0.0"
    ws.cell(len(pc) + 4, 1, "Métrica: para cada partido pendiente y cada (equipo, zona) se calcula P(zona | gana local), P(zona | empate), "
                            "P(zona | gana visitante) con las mismas simulaciones; oscilación = máximo - mínimo, en puntos porcentuales. "
                            "Se muestra para cada partido la combinación (equipo, zona) con mayor oscilación y se ordenan los 25 partidos "
                            "con más oscilación. Exige al menos 300 simulaciones por resultado.")
    ws.cell(len(pc) + 5, 1, "Es una asociación en las simulaciones, no un efecto causal: el equipo afectado puede ser uno de los dos que juegan.")
    # --- calendario pendiente
    ws = wb.create_sheet(f"{cod} Calendario")
    _cabecera(ws, 1, ["Jornada", "Fecha", "Local", "Visitante", "P(1)", "P(X)", "P(2)", "Fuente de p", "Cuota media (1/X/2)", "Captura cuota (UTC)"],
              [9, 12, 22, 22, 8, 8, 8, 14, 22, 22])
    for r, f in enumerate(liga.pend.itertuples(index=False), 2):
        cuota = " / ".join(f"{x:.2f}" for x in f.cuota_avg) if isinstance(f.cuota_avg, (list, tuple)) else ""
        vals = [f.jornada, f.fecha, f.local_id, f.visitante_id, f.p1, f.pX, f.p2, f.fuente, cuota, f.cuota_captura_utc or ""]
        for j, v in enumerate(vals, 1):
            c = ws.cell(r, j, v)
            if j in (5, 6, 7):
                c.number_format = "0.0%"
    ws.freeze_panes = "A2"
    # --- datos para el selector
    for e in range(n):
        filas_pos.append((cod, liga.equipos[e], P[e], float(t["pts"][e]), float(pe[e]),
                          1 + list(t["orden"]).index(e),
                          [(z[1], float(res.prob_zona(z[2], z[3])[e])) for z in zon],
                          float(ppo[e]) if ppo is not None else None, n))
    for f in liga.pend.itertuples(index=False):
        filas_cal.append((f.local_id, f.jornada, f.fecha, f.visitante_id, "L", f.p1, f.pX, f.p2, f.fuente))
        filas_cal.append((f.visitante_id, f.jornada, f.fecha, f.local_id, "V", f.p2, f.pX, f.p1, f.fuente))


def _hoja_equipo(wb, filas_pos, filas_cal):
    dp = wb.create_sheet("Datos_posiciones")
    maxn = max(f[8] for f in filas_pos)
    cab = ["Equipo", "División"] + [f"Puesto {j}" for j in range(1, maxn + 1)] + [
        "Pts actuales", "Pts esperados", "Puesto actual", "Zona 1", "P zona 1", "Zona 2", "P zona 2", "Zona 3", "P zona 3", "P ascenso playoff"]
    _cabecera(dp, 1, cab)
    for cod, eq, P, pa, pe, pu, zonas, ppo, n in sorted(filas_pos, key=lambda x: x[1]):
        fila = [eq, cod] + [float(v) for v in P] + [0.0] * (maxn - n) + [pa, round(pe, 2), pu]
        for etq, v in zonas:
            fila += [etq, v]
        fila += [ppo if ppo is not None else ""]
        dp.append(fila)
    ne = len(filas_pos)
    col_pt = 3 + maxn
    dc = wb.create_sheet("Datos_calendario")
    _cabecera(dc, 1, ["Equipo", "Jornada", "Fecha", "Rival", "L/V", "P victoria", "P empate", "P derrota", "Fuente de p", "Pts esperados"])
    for i, f in enumerate(sorted(filas_cal, key=lambda x: (x[0], x[1], str(x[2]))), 2):
        dc.append(list(f) + [f"=3*F{i}+G{i}"])
    nc = len(filas_cal)
    ws = wb.create_sheet("Equipo")
    ws["A1"] = "Selector de equipo (elige en la celda B2)"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"], ws["B2"] = "Equipo", sorted(filas_pos, key=lambda x: x[1])[0][1]
    ws["B2"].font = Font(bold=True, size=12)
    ws["B2"].fill = PatternFill("solid", fgColor="FFF2CC")
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 22
    for c in "CDEFGHI":
        ws.column_dimensions[c].width = 14
    dv = DataValidation(type="list", formula1=f"=Datos_posiciones!$A$2:$A${ne + 1}", allow_blank=False)
    ws.add_data_validation(dv)
    dv.add("B2")
    rngA = f"Datos_posiciones!$A$2:$A${ne + 1}"
    m = f"MATCH($B$2,{rngA},0)"
    etiquetas = [("División", 2), ("Puntos actuales", col_pt), ("Puntos esperados al final", col_pt + 1), ("Puesto actual", col_pt + 2)]
    for k, (txt, col) in enumerate(etiquetas, 3):
        ws.cell(k, 1, txt)
        ws.cell(k, 2, f"=INDEX(Datos_posiciones!${L(col)}$2:${L(col)}${ne + 1},{m})")
    for z in range(3):
        r = 7 + z
        ws.cell(r, 1, f"=INDEX(Datos_posiciones!${L(col_pt + 3 + 2 * z)}$2:${L(col_pt + 3 + 2 * z)}${ne + 1},{m})")
        c = ws.cell(r, 2, f"=INDEX(Datos_posiciones!${L(col_pt + 4 + 2 * z)}$2:${L(col_pt + 4 + 2 * z)}${ne + 1},{m})")
        c.number_format = "0.0%"
    ws.cell(10, 1, "Ascenso vía playoff (Segunda)")
    c = ws.cell(10, 2, f'=INDEX(Datos_posiciones!${L(col_pt + 9)}$2:${L(col_pt + 9)}${ne + 1},{m})')
    c.number_format = "0.0%"
    _cabecera(ws, 12, ["Puesto", "Probabilidad"])
    for j in range(1, maxn + 1):
        ws.cell(12 + j, 1, j)
        c = ws.cell(12 + j, 2, f"=INDEX(Datos_posiciones!$C$2:${L(2 + maxn)}${ne + 1},{m},A{12 + j})")
        c.number_format = "0.0%"
    ch = BarChart()
    ch.type, ch.title = "col", "Distribución de puestos finales del equipo elegido"
    ch.add_data(Reference(ws, min_col=2, min_row=12, max_row=12 + maxn), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=13, max_row=12 + maxn))
    ch.legend = None
    ch.height, ch.width = 8, 16
    ws.add_chart(ch, "D3")
    base = 14 + maxn
    ws.cell(base, 1, "Calendario restante").font = Font(bold=True, size=12)
    ws.cell(base + 1, 1, "Partidos pendientes")
    ra = f"Datos_calendario!$A$2:$A${nc + 1}"
    ws.cell(base + 1, 2, f"=COUNTIF({ra},$B$2)")
    ws.cell(base + 2, 1, "Puntos esperados que quedan")
    c = ws.cell(base + 2, 2, f"=SUMIF({ra},$B$2,Datos_calendario!$J$2:$J${nc + 1})")
    c.number_format = "0.0"
    _cabecera(ws, base + 4, ["Nº", "Jornada", "Fecha", "Rival", "L/V", "P victoria", "P empate", "P derrota", "Fuente de p"])
    maxrest = max(pd.Series([f[0] for f in filas_cal]).value_counts().max(), 1)
    for k in range(1, int(maxrest) + 1):
        r = base + 4 + k
        ws.cell(r, 1, k)
        st = f"MATCH($B$2,{ra},0)+A{r}-1"
        for j, col in enumerate("BCDEFGHI", 2):
            f = f'=IF(A{r}>$B${base + 1},"",INDEX(Datos_calendario!${col}$2:${col}${nc + 1},{st}))'
            c = ws.cell(r, j, f)
            if col in "FGH":
                c.number_format = "0.0%"
    dp.sheet_state = "visible"


def _hoja_ayuda(ws, divs, metas, n_sims, semilla):
    ws.column_dimensions["A"].width = 130
    lineas = [
        ("Simulador de ligas: Primera y Segunda", True),
        ("Qué es: Monte Carlo (" + f"{n_sims:,}".replace(",", ".") + " simulaciones, semilla " + str(semilla) + ") de lo que queda de temporada a partir de la "
         "clasificación actual de la BD local (data/bd/futbol.sqlite). Protocolo: docs/protocolo_simulador.md.", False),
        ("Probabilidad de cada partido pendiente: v4_M2 (cuota media de Football-Data sin margen + calibración) si hay cuota capturada; "
         "v2 (Elo v2 + XGBoost + Poisson/Dixon-Coles) en el resto. La hoja 'Calendario' dice la fuente de cada p. "
         "La p de cada partido es fija durante la simulación (un equipo no 'se hunde' dentro de una simulación): simplificación.", False),
        ("Goles: Poisson con corrección Dixon-Coles (rho congelado de v2) con tasas ajustadas para reproducir p(1X2); sirven para la diferencia "
         "de goles y los desempates.", False),
        ("Desempates (LaLiga): mini-liga entre empatados (puntos y diferencia de goles en esos partidos), diferencia de goles general, goles a favor "
         "general; si sigue el empate se sortea (no se modelan fair play ni criterios posteriores).", False),
        ("Playoff de Segunda (3.º-6.º): semifinales 3.º-6.º y 4.º-5.º y final, todas a ida y vuelta; la ida en casa del peor clasificado; goles fuera sin "
         "valor doble; empate: prórroga de 30 min y, si persiste, pasa el mejor clasificado en liga; sin penaltis. Fuente: laliga.com (noticia "
         "'¿Quiénes juegan el play-off de ascenso?', temporada 2025/26). 'Ascenso vía playoff' y 'Ascenso total' se calculan aparte; la clasificación "
         "de liga (hoja Posiciones, JSON) no cambia.", False),
        ("Hojas por división: Clasificación (actual), Posiciones (probabilidad de cada puesto, escala de color), Zonas (resumen + gráficas), "
         "Partidos clave y Calendario pendiente. Hoja 'Equipo': elige un equipo en B2 (lista desplegable) y verás su distribución de puestos y su "
         "calendario restante (fórmulas, sin macros). Hojas Datos_*: alimentan al selector.", False),
        ("Partidos clave: oscilación de la probabilidad de una zona según el resultado del partido (ver nota en cada hoja).", False),
        ("Validación retrospectiva: " + _estado_validacion(), False),
    ]
    for c, m in metas.items():
        lineas.append((f"{NOMBRES[c]}: último resultado en la BD {m['ultimo_resultado']}; partidos jugados {m['jugados']}, pendientes {m['pendientes']}; "
                       f"fuentes de p {m['fuentes_p']}; huella de entradas {m['huella_entradas']}.", False))
        for a in m["avisos"]:
            lineas.append(("AVISO: " + a, False))
    for i, (t, neg) in enumerate(lineas, 1):
        c = ws.cell(i, 1, t)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if neg:
            c.font = Font(bold=True, size=14)
