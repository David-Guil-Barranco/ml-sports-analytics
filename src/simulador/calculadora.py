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
from .excel import EXCLUSIVAS, OSCUROS, PCT1, _cabecera, _celda, _f, _fecha, _titulo, nombre
from .historial import ZONAS_EXCEL

HOJA = "Calculadora "
FILA0 = 6                       # primera fila de datos de las dos tablas
SALIDA = config.DIR_EXCELS / "calculadora_probabilidades.xlsx"
# columnas de la hoja: A-F partidos; H-O clasificación; Q en adelante, auxiliares ocultas
COL_G_LOCAL, COL_G_VISIT, COL_CLAVE_L, COL_CLAVE_V = 4, 5, 17, 18      # D, E, Q, R


# ------------------------------------------------------------------ hojas del Excel
def hoja(wb, cod: str, liga) -> None:
    ws = wb.create_sheet(HOJA + config.NOMBRES[cod])
    _titulo(ws, f"Calculadora {config.NOMBRES[cod]}: ¿y si…?",
            "Escribe goles en las celdas amarillas (los dos del partido). La clasificación de la derecha cambia al momento. Nada se guarda como real.")
    ws["A3"] = ("Para ver cómo cambian las probabilidades: guarda el Excel (Ctrl+G) y haz doble clic en calculadora.cmd (carpeta del proyecto). "
                "Este archivo se regenera con cada actualización y lo escrito se borra.")
    ws["A3"].font = _f(bold=True, color="7F3F00")
    pend = liga.pend.sort_values(["jornada", "fecha", "local_id"])
    ult = FILA0 + len(pend) - 1
    _cabecera(ws, FILA0 - 1, ["Jornada", "Fecha", "Local", "Goles local", "Goles visitante", "Visitante"], [9, 11, 26, 9, 10, 26], alto=30)
    dv = DataValidation(type="whole", operator="between", formula1="0", formula2="30", showErrorMessage=True,
                        errorTitle="Valor no válido", error="Escribe un número entero de goles (0-30).")
    ws.add_data_validation(dv)
    for r, f in enumerate(pend.itertuples(index=False), FILA0):
        _celda(ws, r, 1, int(f.jornada), h="center")
        _celda(ws, r, 2, _fecha(f.fecha), fmt="dd/mm/yyyy", h="center")
        _celda(ws, r, 3, nombre(f.local_id), h="right")
        _celda(ws, r, 4, None, fill="FFF2CC", h="center", bold=True)
        _celda(ws, r, 5, None, fill="FFF2CC", h="center", bold=True)
        _celda(ws, r, 6, nombre(f.visitante_id))
        ws.cell(r, COL_CLAVE_L, f.local_id)
        ws.cell(r, COL_CLAVE_V, f.visitante_id)
        ws.cell(r, 19, f'=IF(COUNT(D{r}:E{r})=2,IF(D{r}>E{r},3,IF(D{r}=E{r},1,0)),0)')      # S: puntos local
        ws.cell(r, 20, f'=IF(COUNT(D{r}:E{r})=2,IF(E{r}>D{r},3,IF(D{r}=E{r},1,0)),0)')      # T: puntos visitante
        ws.cell(r, 21, f'=IF(COUNT(D{r}:E{r})=2,1,0)')                                     # U: cuenta
        ws.cell(r, 22, f'=IF(U{r}=1,D{r},0)')                                              # V: goles local
        ws.cell(r, 23, f'=IF(U{r}=1,E{r},0)')                                              # W: goles visitante
    if len(pend):
        dv.add(f"D{FILA0}:E{ult}")
    u = max(ult, FILA0)

    def rango(col):
        return f"${col}${FILA0}:${col}${u}"

    def suma(col_local, col_visit, r):
        return f"SUMIF({rango('C')},$Z{r},{rango(col_local)})+SUMIF({rango('F')},$Z{r},{rango(col_visit)})"

    # auxiliares por equipo (Z:AF), en el orden de la clasificación actual
    t = liga.tabla_actual(np.random.default_rng(0))
    n = liga.n
    fin = FILA0 + n - 1
    for k, e in enumerate(t["orden"]):
        r = FILA0 + k
        ws.cell(r, 26, nombre(liga.equipos[e]))                                            # Z
        ws.cell(r, 27, f"={int(t['pts'][e])}+{suma('S', 'T', r)}")                         # AA puntos
        ws.cell(r, 28, f"={int(t['pj'][e])}+{suma('U', 'U', r)}")                          # AB jugados
        ws.cell(r, 29, f"={int(t['gf'][e])}+{suma('V', 'W', r)}")                          # AC goles a favor
        ws.cell(r, 30, f"={int(t['gc'][e])}+{suma('W', 'V', r)}")                          # AD goles en contra
        ws.cell(r, 31, f"=AA{r}*1000000+(AC{r}-AD{r}+500)*1000+AC{r}-{k + 1}/100")         # AE clave de orden
        ws.cell(r, 32, f"=RANK(AE{r},$AE${FILA0}:$AE${fin})")                              # AF puesto nuevo
    _cabecera(ws, FILA0 - 1, ["Puesto", "Equipo", "Puntos", "PJ", "Dif. goles", "Goles a favor", "Puesto ahora", "Cambio"],
              [8, 26, 8, 6, 9, 9, 9, 8], col0=8, alto=30)
    for i in range(1, n + 1):
        r = FILA0 + i - 1
        ws.cell(r, 25, f"=MATCH({i},$AF${FILA0}:$AF${fin},0)")                             # Y: fila del puesto i

        def idx(col):
            return f"INDEX(${col}${FILA0}:${col}${fin},$Y{r})"

        _, color = next(((k, c) for k, (_, a, b, c) in enumerate(EXCLUSIVAS[cod]) if a <= i <= b))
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
    for k, (etq, a, b, col) in enumerate(EXCLUSIVAS[cod]):
        _celda(ws, fin + 2 + k, 9, f"{etq}", fill=col, color="FFFFFF" if col in OSCUROS else "263238", size=9)
    ws.cell(fin + 3 + len(EXCLUSIVAS[cod]), 9, "Desempate aproximado: puntos, diferencia de goles y goles a favor (sin enfrentamiento directo).").font = _f(italic=True, color="595959")
    for c in ("Q", "R", "S", "T", "U", "V", "W", "Y", "Z", "AA", "AB", "AC", "AD", "AE", "AF"):
        ws.column_dimensions[c].hidden = True
    ws.freeze_panes = f"A{FILA0}"


# ------------------------------------------------------------------ lectura de lo escrito
def leer_supuestos(ruta: Path) -> dict:
    """{división: [(local_id, visitante_id, goles_local, goles_visitante)]} con las filas rellenas del Excel guardado."""
    wb = load_workbook(ruta, read_only=True, data_only=True)
    try:
        out = {}
        for cod, nom in config.NOMBRES.items():
            if HOJA + nom not in wb.sheetnames:
                continue
            for fila in wb[HOJA + nom].iter_rows(min_row=FILA0, max_col=COL_CLAVE_V, values_only=True):
                gl, gv = fila[COL_G_LOCAL - 1], fila[COL_G_VISIT - 1]
                local, visit = fila[COL_CLAVE_L - 1], fila[COL_CLAVE_V - 1]
                if gl in (None, "") and gv in (None, ""):
                    continue
                if not local:
                    continue
                try:
                    a, b = float(gl), float(gv)
                    if a != int(a) or b != int(b) or a < 0 or b < 0:
                        raise ValueError
                except (TypeError, ValueError):
                    raise ValueError(f"{nombre(local)} - {nombre(visit)}: escribe los dos marcadores como números enteros (hay «{gl}» y «{gv}»).")
                out.setdefault(cod, []).append((local, visit, int(a), int(b)))
        return out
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


def escribir(comparacion: dict, supuestos: dict, n_sims: int, ruta: Path = SALIDA) -> Path:
    wb = Workbook()
    wb.remove(wb.active)
    for cod, (base, rb, sup, rs, meta) in comparacion.items():
        ws = wb.create_sheet(config.NOMBRES[cod])
        _titulo(ws, f"{config.NOMBRES[cod]}: antes y después de tus resultados",
                f"{n_sims} simulaciones. «Antes» = datos reales; «Con tus resultados» = datos reales más lo supuesto. Cambios de menos de 1 punto pueden ser azar.")
        r = 3
        for local, visit, gl, gv in supuestos[cod]:
            ws.cell(r, 1, f"Supuesto: {nombre(local)} {gl}-{gv} {nombre(visit)}").font = _f(bold=True)
            r += 1
        for a in meta["avisos"]:
            ws.cell(r, 1, "AVISO: " + a).font = _f(bold=True, color="7F3F00")
            r += 1
        r += 1
        medidas = [("Puntos esperados", rb.puntos_esperados(), rs.puntos_esperados(), "0.0", "+0.0;-0.0;0.0")]
        for z in ZONAS_EXCEL[cod]:
            if z[2] is None:
                a, b = rb.p_ascenso_playoff(), rs.p_ascenso_playoff()
            else:
                a, b = rb.prob_zona(z[2], z[3]), rs.prob_zona(z[2], z[3])
            medidas.append((z[1], a, b, PCT1, "+0.0%;-0.0%;0.0%"))
        cab = ["Equipo"] + [x for m in medidas for x in (f"{m[0]}: antes", f"{m[0]}: con tus resultados", "Cambio")]
        _cabecera(ws, r, cab, [28] + [13, 13, 9] * len(medidas), alto=44)
        ws.freeze_panes = ws.cell(r + 1, 2)
        pm = (rs.posiciones() * np.arange(1, sup.n + 1)).sum(1)
        primera = r + 1
        for e in np.argsort(pm, kind="stable"):
            r += 1
            eq = sup.equipos[e]
            eb = base.idx[eq]
            _celda(ws, r, 1, nombre(eq), bold=True)
            c = 2
            for _, a, b, fmt, fmt_d in medidas:
                _celda(ws, r, c, float(a[eb]), fmt=fmt, h="center")
                _celda(ws, r, c + 1, float(b[e]), fmt=fmt, h="center")
                _celda(ws, r, c + 2, float(b[e] - a[eb]), fmt=fmt_d, h="center", bold=True)
                c += 3
        for k, m in enumerate(medidas):
            col = ws.cell(primera, 4 + 3 * k).column_letter
            rng = f"{col}{primera}:{col}{r}"
            umbral = 0.5 if k == 0 else 0.01
            # en la zona de descenso subir es malo
            malo = "descenso" in m[0].lower()
            verde, rojo = PatternFill("solid", bgColor="C6E7CF"), PatternFill("solid", bgColor="F4C7C3")
            ws.conditional_formatting.add(rng, CellIsRule(operator="greaterThanOrEqual", formula=[str(umbral)], fill=rojo if malo else verde))
            ws.conditional_formatting.add(rng, CellIsRule(operator="lessThanOrEqual", formula=[str(-umbral)], fill=verde if malo else rojo))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ruta)
    return ruta


def main(argv=None) -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="simulador.calculadora", description="Probabilidades con los resultados supuestos escritos en el Excel.")
    ap.add_argument("--excel", type=Path, default=config.EXCEL_SALIDA)
    ap.add_argument("--salida", type=Path, default=SALIDA)
    ap.add_argument("--sims", type=int, default=config.N_SIMS)
    a = ap.parse_args(argv)
    try:
        supuestos = leer_supuestos(a.excel)
        if not supuestos:
            print(f"No hay resultados escritos en las hojas Calculadora de {a.excel}. Escribe los goles, guarda el Excel y repite.")
            return 1
        for cod, lista in supuestos.items():
            for local, visit, gl, gv in lista:
                print(f"{config.NOMBRES[cod]}: {nombre(local)} {gl}-{gv} {nombre(visit)}")
        print("Simulando (tarda cerca de un minuto)...")
        comp = comparar(datos.conectar(), supuestos, a.sims, config.SEMILLA)
        for *_, meta in comp.values():
            for av in meta["avisos"]:
                print("AVISO:", av)
        ruta = escribir(comp, supuestos, a.sims, a.salida)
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
