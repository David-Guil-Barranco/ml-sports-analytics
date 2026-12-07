"""Calculadora de resultados supuestos: «¿qué pasa si este partido acaba así?».

Dos partes:
- Hojas «Calculadora Primera/Segunda» del Excel del simulador: se escriben goles y la clasificación se recalcula con fórmulas.
- `python -m simulador.calculadora` (o doble clic en calculadora.cmd): lee esas celdas del Excel guardado, simula con y sin esos
  resultados y escribe la comparación en EXCELS/calculadora_probabilidades.xlsx.

Nada se guarda en la BD, en los CSV ni en las salidas normales del simulador.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from . import config, datos, produccion
from .excel import EXCLUSIVAS, OSCUROS, PCT_OCULTA, _cabecera, _celda, _f, _fecha, _titulo, nombre
from .historial import ZONAS_EXCEL

HOJA = "Calculadora "
FILA0 = 6                       # primera fila de datos de las dos tablas
SALIDA = config.DIR_EXCELS / "calculadora_probabilidades.xlsx"
# columnas de la hoja: A-F partidos; H-O clasificación; Q en adelante, auxiliares ocultas
COL_G_LOCAL, COL_G_VISIT, COL_CLAVE_L, COL_CLAVE_V = 4, 5, 17, 18      # D, E, Q, R


# ------------------------------------------------------------------ hojas del Excel
def hoja(wb, cod: str, liga) -> None:
    t = liga.tabla_actual(np.random.default_rng(0))
    pend = liga.pend.sort_values(["jornada", "fecha", "local_id"])
    partidos = [(int(f.jornada), _fecha(f.fecha), f.local_id, f.visitante_id, nombre(f.local_id), nombre(f.visitante_id))
                for f in pend.itertuples(index=False)]
    tabla = [(nombre(liga.equipos[e]), int(t["pts"][e]), int(t["pj"][e]), int(t["gf"][e]), int(t["gc"][e])) for e in t["orden"]]
    hoja_generica(wb, HOJA + config.NOMBRES[cod], f"Calculadora {config.NOMBRES[cod]}: ¿y si…?", partidos, tabla, EXCLUSIVAS[cod],
                  "Desempate aproximado: puntos, diferencia de goles y goles a favor (sin enfrentamiento directo).")


def hoja_generica(wb, nombre_hoja: str, titulo: str, partidos: list, tabla: list, zonas: list, nota: str) -> None:
    """partidos: [(jornada, fecha, clave_local, clave_visitante, local, visitante)]; tabla: [(equipo, pts, pj, gf, gc)] en el orden actual;
    zonas: [(etiqueta, desde, hasta, color)]."""
    ws = wb.create_sheet(nombre_hoja)
    _titulo(ws, titulo,
            "Escribe goles en las celdas amarillas (los dos del partido). La clasificación de la derecha cambia al momento. Nada se guarda como real.")
    ws["A3"] = ("Para ver cómo cambian las probabilidades: guarda el Excel (Ctrl+G) y haz doble clic en calculadora.cmd (carpeta del proyecto). "
                "Este archivo se regenera con cada actualización y lo escrito se borra.")
    ws["A3"].font = _f(bold=True, color="7F3F00")
    ult = FILA0 + len(partidos) - 1
    _cabecera(ws, FILA0 - 1, ["Jornada", "Fecha", "Local", "Goles local", "Goles visitante", "Visitante"], [9, 11, 26, 9, 10, 26], alto=30)
    dv = DataValidation(type="whole", operator="between", formula1="0", formula2="30", showErrorMessage=True,
                        errorTitle="Valor no válido", error="Escribe un número entero de goles (0-30).")
    ws.add_data_validation(dv)
    for r, (jornada, fecha, clave_l, clave_v, local, visit) in enumerate(partidos, FILA0):
        _celda(ws, r, 1, jornada, h="center")
        _celda(ws, r, 2, fecha, fmt="dd/mm/yyyy", h="center")
        _celda(ws, r, 3, local, h="right")
        _celda(ws, r, 4, None, fill="FFF2CC", h="center", bold=True)
        _celda(ws, r, 5, None, fill="FFF2CC", h="center", bold=True)
        _celda(ws, r, 6, visit)
        ws.cell(r, COL_CLAVE_L, clave_l)
        ws.cell(r, COL_CLAVE_V, clave_v)
        ws.cell(r, 19, f'=IF(COUNT(D{r}:E{r})=2,IF(D{r}>E{r},3,IF(D{r}=E{r},1,0)),0)')      # S: puntos local
        ws.cell(r, 20, f'=IF(COUNT(D{r}:E{r})=2,IF(E{r}>D{r},3,IF(D{r}=E{r},1,0)),0)')      # T: puntos visitante
        ws.cell(r, 21, f'=IF(COUNT(D{r}:E{r})=2,1,0)')                                     # U: cuenta
        ws.cell(r, 22, f'=IF(U{r}=1,D{r},0)')                                              # V: goles local
        ws.cell(r, 23, f'=IF(U{r}=1,E{r},0)')                                              # W: goles visitante
    if partidos:
        dv.add(f"D{FILA0}:E{ult}")
    u = max(ult, FILA0)

    def rango(col):
        return f"${col}${FILA0}:${col}${u}"

    def suma(col_local, col_visit, r):
        return f"SUMIF({rango('C')},$Z{r},{rango(col_local)})+SUMIF({rango('F')},$Z{r},{rango(col_visit)})"

    # auxiliares por equipo (Z:AF), en el orden de la clasificación actual
    n = len(tabla)
    fin = FILA0 + n - 1
    for k, (equipo, pts, pj, gf, gc) in enumerate(tabla):
        r = FILA0 + k
        ws.cell(r, 26, equipo)                                                             # Z
        ws.cell(r, 27, f"={pts}+{suma('S', 'T', r)}")                         # AA puntos
        ws.cell(r, 28, f"={pj}+{suma('U', 'U', r)}")                          # AB jugados
        ws.cell(r, 29, f"={gf}+{suma('V', 'W', r)}")                          # AC goles a favor
        ws.cell(r, 30, f"={gc}+{suma('W', 'V', r)}")                          # AD goles en contra
        ws.cell(r, 31, f"=AA{r}*1000000+(AC{r}-AD{r}+500)*1000+AC{r}-{k + 1}/100")         # AE clave de orden
        ws.cell(r, 32, f"=RANK(AE{r},$AE${FILA0}:$AE${fin})")                              # AF puesto nuevo
    _cabecera(ws, FILA0 - 1, ["Puesto", "Equipo", "Puntos", "PJ", "Dif. goles", "Goles a favor", "Puesto ahora", "Cambio"],
              [8, 26, 8, 6, 9, 9, 9, 8], col0=8, alto=30)
    for i in range(1, n + 1):
        r = FILA0 + i - 1
        ws.cell(r, 25, f"=MATCH({i},$AF${FILA0}:$AF${fin},0)")                             # Y: fila del puesto i

        def idx(col):
            return f"INDEX(${col}${FILA0}:${col}${fin},$Y{r})"

        color = next(c for _, a, b, c in zonas if a <= i <= b)
        _celda(ws, r, 8, i, fill=color, color="FFFFFF" if color in OSCUROS else "263238", h="center", bold=True)
        _celda(ws, r, 9, f"={idx('Z')}", bold=True)
        _celda(ws, r, 10, f"={idx('AA')}", h="center")
        _celda(ws, r, 11, f"={idx('AB')}", h="center")
        _celda(ws, r, 12, f"={idx('AC')}-{idx('AD')}", fmt="+0;-0;0", h="center")
        _celda(ws, r, 13, f"={idx('AC')}", h="center")
        _celda(ws, r, 14, f"=$Y{r}", h="center")
        _celda(ws, r, 15, f"=N{r}-H{r}", fmt='"▲"0;"▼"0;"="', h="center")
    ws.conditional_formatting.add(f"O{FILA0}:O{fin}", CellIsRule(operator="greaterThan", formula=["0"], font=Font(color="2E7D32", bold=True)))
    ws.conditional_formatting.add(f"O{FILA0}:O{fin}", CellIsRule(operator="lessThan", formula=["0"], font=Font(color="C62828", bold=True)))
    ws.conditional_formatting.add(f"A{FILA0}:C{u}", FormulaRule(formula=[f"$U{FILA0}=1"], fill=PatternFill("solid", bgColor="E2EFDA")))
    for k, (etq, a, b, col) in enumerate(zonas):
        _celda(ws, fin + 2 + k, 9, f"{etq}", fill=col, color="FFFFFF" if col in OSCUROS else "263238", size=9)
    ws.cell(fin + 3 + len(zonas), 9, nota).font = _f(italic=True, color="595959")
    for c in ("Q", "R", "S", "T", "U", "V", "W", "Y", "Z", "AA", "AB", "AC", "AD", "AE", "AF"):
        ws.column_dimensions[c].hidden = True
    ws.freeze_panes = f"A{FILA0}"


# ------------------------------------------------------------------ lectura de lo escrito
def leer_hoja(ws) -> list:
    """[(clave_local, clave_visitante, goles_local, goles_visitante)] de las filas rellenas de una hoja calculadora."""
    out = []
    for fila in ws.iter_rows(min_row=FILA0, max_col=COL_CLAVE_V, values_only=True):
        gl, gv = fila[COL_G_LOCAL - 1], fila[COL_G_VISIT - 1]
        local, visit = fila[COL_CLAVE_L - 1], fila[COL_CLAVE_V - 1]
        if (gl in (None, "") and gv in (None, "")) or not local:
            continue
        try:
            a, b = float(gl), float(gv)
            if a != int(a) or b != int(b) or a < 0 or b < 0:
                raise ValueError
        except (TypeError, ValueError):
            raise ValueError(f"{fila[2] or local} - {fila[5] or visit}: escribe los dos marcadores como números enteros (hay «{gl}» y «{gv}»).")
        out.append((local, visit, int(a), int(b)))
    return out


def leer_supuestos(ruta: Path, hojas: dict | None = None) -> dict:
    """{código: supuestos} del Excel guardado. `hojas`: {código: nombre de hoja} (por defecto, las de las ligas)."""
    hojas = hojas or {cod: HOJA + nom for cod, nom in config.NOMBRES.items()}
    if not Path(ruta).exists():
        return {}
    wb = load_workbook(ruta, read_only=True, data_only=True)
    try:
        out = {cod: leer_hoja(wb[h]) for cod, h in hojas.items() if h in wb.sheetnames}
        return {cod: v for cod, v in out.items() if v}
    finally:
        wb.close()


# ------------------------------------------------------------------ probabilidades
def comparar(con, supuestos: dict, n_sims: int, semilla: int) -> dict:
    """{división: (liga_base, res_base, liga_sup, res_sup, meta_sup)}; misma semilla en las dos simulaciones."""
    out = {}
    for k, cod in enumerate(config.NOMBRES):
        if cod not in supuestos:
            continue
        base, _ = produccion.construir(con, cod)
        con_sup, meta = produccion.construir(con, cod, supuestos=supuestos[cod])
        s = semilla + k
        out[cod] = (base, base.simular(n_sims, s), con_sup, con_sup.simular(n_sims, s), meta)
    return out


def hoja_resultado(wb, hoja_nombre: str, titulo: str, filas: list, medidas: list, zonas: list, aviso: bool) -> None:
    """Clasificación resultante. filas: [(equipo, puesto_antes, puntos, pj, dg, índice_antes, índice_con_supuestos)] en el orden nuevo;
    medidas: [(etiqueta, antes, con_supuestos, formato, formato_cambio, umbral, subir_es_malo)]."""
    ws = wb.create_sheet(hoja_nombre)
    n = len(filas)
    ncol = 6 + 2 * len(medidas)
    _titulo(ws, titulo, "▲▼ = puestos que sube o baja. A la derecha, probabilidades y cuánto cambian."
            + (" Hay avisos: ver la hoja «Tus resultados»." if aviso else ""))
    _cabecera(ws, 3, ["Puesto", "▲▼", "Equipo", "Puntos", "PJ", "DG"], [7, 6, 28, 8, 5, 6], alto=32)
    for letra in "ABCDEF":
        ws.merge_cells(f"{letra}3:{letra}4")
    for k, m in enumerate(medidas):
        c = 7 + 2 * k
        _cabecera(ws, 3, [m[0], ""], [11, 8], col0=c, alto=32)
        ws.merge_cells(start_row=3, start_column=c, end_row=3, end_column=c + 1)
        _cabecera(ws, 4, ["Queda", "Cambio"], col0=c, alto=16)
    for i, (equipo, antes, pts, pj, dg, eb, e) in enumerate(filas, 1):
        r = 4 + i
        fondo = "F5F7FA" if i % 2 == 0 else None
        color = next(col for _, a, b, col in zonas if a <= i <= b)
        _celda(ws, r, 1, i, fill=color, color="FFFFFF" if color in OSCUROS else "263238", h="center", bold=True, size=11)
        _celda(ws, r, 2, antes - i, fmt='"▲"0;"▼"0;""', fill=fondo, h="center")
        _celda(ws, r, 3, equipo, fill=fondo, bold=True, size=11)
        _celda(ws, r, 4, pts, fill=fondo, h="center", bold=True, size=11)
        _celda(ws, r, 5, pj, fill=fondo, h="center")
        _celda(ws, r, 6, dg, fmt="+0;-0;0", fill=fondo, h="center")
        for k, (_, a, b, fmt, fmt_d, umbral, _malo) in enumerate(medidas):
            _celda(ws, r, 7 + 2 * k, float(b[e]), fmt=fmt, fill=fondo, h="center")
            d = float(b[e] - a[eb])
            _celda(ws, r, 8 + 2 * k, d if abs(d) >= umbral else 0.0, fmt=fmt_d, fill=fondo, h="center", bold=True)
    fin = 4 + n
    verde, rojo = Font(color="1B7F2A", bold=True), Font(color="C62828", bold=True)

    def colorear(col, malo=False):
        rng = f"{col}5:{col}{fin}"
        ws.conditional_formatting.add(rng, CellIsRule(operator="greaterThan", formula=["0"], font=rojo if malo else verde))
        ws.conditional_formatting.add(rng, CellIsRule(operator="lessThan", formula=["0"], font=verde if malo else rojo))

    colorear("B")
    for k, m in enumerate(medidas):
        colorear(ws.cell(5, 8 + 2 * k).column_letter, m[6])
    for k, (etq, _, _, col) in enumerate(zonas):
        _celda(ws, fin + 2 + k, 3, etq, fill=col, color="FFFFFF" if col in OSCUROS else "263238", size=9)
    ws.freeze_panes = "D5"
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToHeight = ws.page_setup.fitToWidth = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_area = f"A1:{ws.cell(1, ncol).column_letter}{fin + 1 + len(zonas)}"


def _hoja_liga(wb, cod: str, base, rb, sup, rs, meta) -> None:
    ta, tn = base.tabla_actual(np.random.default_rng(0)), sup.tabla_actual(np.random.default_rng(0))
    antes = {base.equipos[e]: k for k, e in enumerate(ta["orden"], 1)}
    medidas = [("Puntos al final", rb.puntos_esperados(), rs.puntos_esperados(), "0", '+0.0;-0.0;""', 0.5, False)]
    for z in ZONAS_EXCEL[cod]:
        a, b = (rb.p_ascenso_playoff(), rs.p_ascenso_playoff()) if z[2] is None else (rb.prob_zona(z[2], z[3]), rs.prob_zona(z[2], z[3]))
        medidas.append((z[1], a, b, PCT_OCULTA, '+0%;-0%;""', 0.01, "descenso" in z[1].lower()))
    filas = [(nombre(sup.equipos[e]), antes[sup.equipos[e]], int(tn["pts"][e]), int(tn["pj"][e]), int(tn["gf"][e] - tn["gc"][e]),
              base.idx[sup.equipos[e]], e) for e in tn["orden"]]
    hoja_resultado(wb, config.NOMBRES[cod], f"{config.NOMBRES[cod]}: clasificación con tus resultados", filas, medidas, EXCLUSIVAS[cod],
                   bool(meta["avisos"]))


def escribir(comparacion: dict, supuestos: dict, n_sims: int, ruta: Path = SALIDA, champions: dict | None = None) -> Path:
    """Una hoja por competición con la clasificación resultante arriba del todo; lo supuesto y los avisos van en la última hoja."""
    wb = Workbook()
    wb.remove(wb.active)
    bloques = []                   # (título, [(local, goles, visitante)], avisos)
    for cod, (base, rb, sup, rs, meta) in comparacion.items():
        _hoja_liga(wb, cod, base, rb, sup, rs, meta)
        bloques.append((config.NOMBRES[cod], [(nombre(a), f"{c} - {d}", nombre(b)) for a, b, c, d in supuestos[cod]], meta["avisos"]))
    if champions:
        champions["hoja"](wb)
        bloques.append(("Champions", champions["supuestos"], champions["avisos"]))
    ws = wb.create_sheet("Tus resultados")
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 10
    ws.column_dimensions["C"].width = 28
    _titulo(ws, "Resultados que has supuesto", f"{n_sims} simulaciones. Los cambios de menos de 1 punto porcentual se dejan en blanco (pueden ser azar).")
    r = 3
    for titulo, lista, avisos in bloques:
        r += 1
        ws.cell(r, 1, titulo).font = _f(bold=True, size=12)
        for local, marcador, visit in lista:
            r += 1
            _celda(ws, r, 1, local, h="right")
            _celda(ws, r, 2, marcador, h="center", bold=True)
            _celda(ws, r, 3, visit)
        for a in avisos:
            r += 1
            ws.cell(r, 1, "AVISO: " + a).font = _f(bold=True, color="7F3F00")
        r += 1
    ws.sheet_view.showGridLines = False
    ruta.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ruta)
    return ruta


def main(argv=None) -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="simulador.calculadora", description="Probabilidades con los resultados supuestos escritos en el Excel.")
    ap.add_argument("--excel", type=Path, default=config.EXCEL_SALIDA)
    ap.add_argument("--excel-champions", type=Path, default=None, help="Excel de la Champions con su hoja Calculadora")
    ap.add_argument("--salida", type=Path, default=SALIDA)
    ap.add_argument("--sims", type=int, default=config.N_SIMS)
    a = ap.parse_args(argv)
    try:
        from champions import calculadora as cc
        supuestos = leer_supuestos(a.excel)
        sup_ch = cc.leer(a.excel_champions or cc.EXCEL)
        if not supuestos and not sup_ch:
            print("No hay resultados escritos en ninguna hoja Calculadora. Escribe los goles en el Excel de las ligas o en el de la "
                  "Champions, guárdalo y repite.")
            return 1
        for cod, lista in supuestos.items():
            for local, visit, gl, gv in lista:
                print(f"{config.NOMBRES[cod]}: {nombre(local)} {gl}-{gv} {nombre(visit)}")
        print("Simulando (tarda uno o dos minutos)...")
        comp = comparar(datos.conectar(), supuestos, a.sims, config.SEMILLA) if supuestos else {}
        champions = cc.comparar(sup_ch, a.sims) if sup_ch else None
        for *_, meta in comp.values():
            for av in meta["avisos"]:
                print("AVISO:", av)
        ruta = escribir(comp, supuestos, a.sims, a.salida, champions)
    except PermissionError as e:
        print(f"ERROR: cierra el archivo y repite: {e.filename}", file=sys.stderr)
        return 1
    except (FileNotFoundError, RuntimeError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print("Escrito", ruta)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
