"""EXCELS/mi_quiniela.xlsx: marca tus signos y ve la probabilidad de acertar 10, 11... 14 y dónde rinde más un doble.

Lee outputs/jornada_actual.json. Todo se calcula con fórmulas. Si el archivo ya existe y es de la misma jornada, conserva tus signos.

Uso (desde la raíz): python src/quiniela/excel_mi_quiniela.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule, FormulaRule
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from simulador.excel import BANDA, OSCURO, PCT1, _cabecera, _celda, _f, _titulo  # noqa: E402

JSON_JORNADA = ROOT / "outputs/jornada_actual.json"
SALIDA = ROOT / "EXCELS/mi_quiniela.xlsx"
HOJA = "Mi quiniela"
SIGNOS = ["1", "X", "2", "1X", "12", "X2", "1X2"]
PRECIO = 0.75
FUENTES = {"v4_mercado": "Cuotas", "v2_respaldo": "Modelo", "modelo": "Modelo", "publico_LAE": "% del público", "frecuencia_historica": "Media histórica"}
F0 = 5                   # primera fila de partidos
COL_DP = 20              # T: P(0 aciertos) acumulando partido a partido (T..AH)


def marcas_previas(ruta: Path, marca_jornada: str) -> dict:
    """{número de partido: signo} del Excel existente, solo si es de la misma jornada."""
    if not ruta.exists():
        return {}
    wb = load_workbook(ruta, read_only=True, data_only=True)
    try:
        if HOJA not in wb.sheetnames:
            return {}
        ws = wb[HOJA]
        filas = list(ws.iter_rows(min_row=1, max_row=F0 + 13, max_col=COL_DP - 1, values_only=True))
        if len(filas) < F0 + 13 or filas[0][COL_DP - 2] != marca_jornada:
            return {}
        out = {}
        for i in range(14):
            v = filas[F0 - 1 + i][6]
            if v not in (None, ""):
                out[i + 1] = str(int(v)) if isinstance(v, float) else str(v).strip().upper()
        return out
    finally:
        wb.close()


def construir(doc: dict, ruta: Path = SALIDA) -> Path:
    if doc.get("estado") != "ok" or len(doc.get("partidos", [])) != 14:
        raise ValueError("outputs/jornada_actual.json no tiene una jornada válida: " + str(doc.get("error", "")))
    marca = f"{doc['temporada']}|{doc['jornada']}"
    marcas = marcas_previas(ruta, marca)
    modelo = doc.get("modelo_oficial", "v2")
    propuesta = (doc.get("propuesta") or {}).get("signos_por_partido") or [""] * 14
    wb = Workbook()
    ws = wb.active
    ws.title = HOJA
    _titulo(ws, f"Mi quiniela: jornada {doc['jornada']} ({doc['temporada']})",
            f"Cierre: {doc.get('cierre', '?')}. Elige tu signo en las celdas amarillas (1, X, 2, un doble o el triple): todo se calcula solo.")
    ws.cell(1, COL_DP - 1, marca).font = Font(color="FFFFFF", size=8)
    _cabecera(ws, F0 - 1, ["Nº", "Local", "Visitante", "1", "X", "2", "Tu signo", "Probabilidad de acertar", "Riesgo", "Si lo doblas",
                           "Mejora de tus opciones de 14", "Propuesta del modelo", "Origen de la probabilidad"],
              [5, 26, 26, 7, 7, 7, 10, 14, 9, 11, 15, 12, 17], alto=44)
    dv = DataValidation(type="list", formula1='"' + ",".join(SIGNOS) + '"', allow_blank=True, showErrorMessage=True,
                        errorTitle="Signo no válido", error="Elige 1, X, 2, 1X, 12, X2 o 1X2.")
    ws.add_data_validation(dv)
    ws.cell(F0 - 1, COL_DP, 1)                                   # P(0 aciertos) antes de empezar
    for k in range(1, 15):
        ws.cell(F0 - 1, COL_DP + k, 0)
    for i, m in enumerate(doc["partidos"]):
        r = F0 + i
        fondo = BANDA if i % 2 else None
        p = m[modelo]["p"] if modelo in m else m["v2"]["p"]
        fuente = m.get("fuente_v4") if modelo == "v4" else m.get("fuente_prob")
        _celda(ws, r, 1, m["n"], h="center", fill=fondo)
        _celda(ws, r, 2, m["local"], bold=True, fill=fondo)
        _celda(ws, r, 3, m["visitante"], bold=True, fill=fondo)
        for c, v in enumerate(p, 4):
            _celda(ws, r, c, float(v), fmt="0%", h="center", fill=fondo)
        s = _celda(ws, r, 7, marcas.get(m["n"]), fmt="@", h="center", bold=True, fill="FFF2CC", size=12)
        dv.add(s)
        prob = "+".join(f'IF(ISNUMBER(SEARCH("{x}",$G{r}&"")),{col}{r},0)' for x, col in (("1", "D"), ("X", "E"), ("2", "F")))
        _celda(ws, r, 8, f'=IF($G{r}="","",{prob})', fmt="0%", h="center", fill=fondo, bold=True)
        _celda(ws, r, 9, f'=IF($G{r}="","",IF(H{r}>=0.65,"Bajo",IF(H{r}>=0.45,"Medio","Alto")))', h="center", fill=fondo)
        # con un signo simple: el segundo signo más probable que falta
        otros = f'IF(G{r}&""="1",IF(E{r}>=F{r},"X","2"),IF(G{r}&""="X",IF(D{r}>=F{r},"1","2"),IF(D{r}>=E{r},"1","X")))'
        _celda(ws, r, 10, f'=IF(LEN($G{r}&"")<>1,"","+ "&{otros})', h="center", fill=fondo)
        gana = f'IF(RIGHT(J{r},1)="1",D{r},IF(RIGHT(J{r},1)="X",E{r},F{r}))'
        _celda(ws, r, 11, f'=IF(OR(J{r}="",N(H{r})=0),"",{gana}/H{r})', fmt='+0%', h="center", fill=fondo)
        _celda(ws, r, 12, propuesta[i], h="center", fill=fondo, color="7F7F7F")
        _celda(ws, r, 13, FUENTES.get(fuente, fuente or ""), h="center", fill=fondo, color="7F7F7F")
        for k in range(15):
            col = L(COL_DP + k)
            previo = f"+{L(COL_DP + k - 1)}{r - 1}*N($H{r})" if k else ""
            ws.cell(r, COL_DP + k, f"={col}{r - 1}*(1-N($H{r})){previo}")
    fin = F0 + 13
    for k in range(15):
        ws.column_dimensions[L(COL_DP + k)].hidden = True
    ws.column_dimensions[L(COL_DP - 1)].width = 3
    ws.conditional_formatting.add(f"D{F0}:F{fin}", ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF", end_type="num", end_value=0.8, end_color="6FA8DC"))
    for texto, color in (("Bajo", "92D0A0"), ("Medio", "FFE699"), ("Alto", "F4A6A0")):
        ws.conditional_formatting.add(f"I{F0}:I{fin}", FormulaRule(formula=[f'$I{F0}="{texto}"'], fill=PatternFill("solid", bgColor=color)))
    ws.conditional_formatting.add(f"K{F0}:K{fin}", DataBarRule(start_type="num", start_value=0, end_type="max", color="63BE7B", showValue=True))

    r = fin + 2
    marcados = f'COUNTIF($H${F0}:$H${fin},">0")'
    ws.cell(r, 2, f'=IF({marcados}<14,"Te faltan "&(14-{marcados})&" partidos por marcar.","Los 14 partidos marcados.")').font = _f(bold=True, color="7F3F00")
    resumen = [("Apuestas (columnas)", "=" + "*".join(f'MAX(LEN($G${x}&""),1)' for x in range(F0, fin + 1)), "#,##0"),
               ("Coste", f"=C{r + 1}*{PRECIO}", '#,##0.00 "€"'),
               ("Aciertos esperados", f"=SUM(H{F0}:H{fin})", "0.0")]
    for k in (14, 13, 12, 11, 10):
        nombre_fila = "Acertar los 14" if k == 14 else f"Acertar {k} o más"
        resumen.append((nombre_fila, f"=SUM({L(COL_DP + k)}{fin}:{L(COL_DP + 14)}{fin})", "0.00%"))
    for j, (texto, formula, fmt) in enumerate(resumen, r + 1):
        _celda(ws, j, 2, texto, bold=True, fill="D9E1F2")
        if texto.startswith("Acertar"):
            formula = f'=IF({marcados}<14,"",{formula[1:]})'
        _celda(ws, j, 3, formula, fmt=fmt, h="right", bold=True, size=11)
    nota = r + len(resumen) + 2
    for j, t in enumerate(("Con dobles y triples, «acertar N» es la probabilidad de que alguna de tus columnas llegue a N. No incluye el Pleno al 15.",
                           "«Mejora de tus opciones de 14»: cuánto sube la probabilidad de acertar los 14 si doblas ese partido (cada doble multiplica el coste por 2).",
                           "Donde el origen es «% del público» no hay modelo: es lo que apuesta la gente. Ninguna estrategia ha dado beneficio en las pruebas del proyecto.")):
        ws.cell(nota + j, 2, t).font = _f(italic=True, color="595959")
    ws.freeze_panes = f"D{F0}"
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = OSCURO
    wb.calculation.fullCalcOnLoad = True
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp.xlsx")
    wb.save(tmp)
    try:
        os.replace(tmp, ruta)
    except PermissionError:
        tmp.unlink()
        raise
    return ruta


def main() -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    try:
        print("Escrito", construir(json.loads(JSON_JORNADA.read_text(encoding="utf-8"))))
    except PermissionError:
        print(f"{SALIDA} está abierto; ciérralo y repite.", file=sys.stderr)
        return 1
    except (FileNotFoundError, ValueError, KeyError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
