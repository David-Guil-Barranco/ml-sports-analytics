"""Seguimiento automático del Excel de La Quiniela.

Qué hace cada vez que se ejecuta (pensado para martes y viernes):

1. Busca en la API oficial de SELAE los resultados de las jornadas del
   Historial que aún tienen resultados pendientes, rellena la columna
   "Resultado real" y calcula en la hoja "Balance" cuántas apuestas se
   jugaron, cuántos aciertos hubo, el premio según el escrutinio oficial y el
   beneficio.
2. Lee la jornada abierta en la API de SELAE, la añade al
   Historial (si no está) para que rellenes tus pronósticos y escribe los
   porcentajes de lo más apostado por el público (se refrescan en cada
   ejecución mientras la jornada esté abierta).
3. Copia tus signos de "Resumen y Pronóstico" al Historial si los has
   rellenado allí y no en el Historial.

Uso (desde la raíz del repositorio):

    python src/quiniela/seguimiento_excel.py
    python src/quiniela/seguimiento_excel.py --excel ruta\\a\\otro.xlsx
    python src/quiniela/seguimiento_excel.py --sin-red --sorteos s.json --proximos p.json --fecha f.json --estadisticas e.json

Antes de guardar deja una copia en EXCELS/copias_seguridad/. Si el Excel está
abierto en Windows no puede guardarse: el script lo avisa en el log y lo
intenta de nuevo en la siguiente ejecución.
"""

from __future__ import annotations

import argparse
import datetime as dt
import itertools
import json
import logging
import re
import shutil
import sys
import unicodedata
import urllib.request
from copy import copy
from pathlib import Path

import openpyxl
from openpyxl.formula.translate import Translator
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.cell_range import MultiCellRange
from openpyxl.worksheet.datavalidation import DataValidation

RAIZ = Path(__file__).resolve().parents[2]
EXCEL_POR_DEFECTO = RAIZ / "EXCELS" / "Quiniela_seguimiento.xlsx"
LOG = RAIZ / "outputs" / "seguimiento_quiniela.log"

PRECIO_APUESTA = 0.75  # euros por columna (incluye Pleno al 15)

URL_SORTEOS = (
    "https://www.loteriasyapuestas.es/servicios/buscadorSorteos"
    "?game_id=LAQU&celebrados=true&fechaInicioInclusiva={desde}&fechaFinInclusiva={hasta}"
)
URL_PROXIMOS = "https://www.loteriasyapuestas.es/servicios/proximosv3?game_id=LAQU&num=2"
URL_FECHA = "https://www.loteriasyapuestas.es/servicios/fechav3?game_id=LAQU&fecha_sorteo={fecha}"
URL_ESTADISTICAS = "https://www.loteriasyapuestas.es/servicios/estadisticas?jornada={jornada}&temporada={temporada}"
CABECERAS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
    ),
    "Accept-Language": "es-ES,es;q=0.9",
    "Referer": "https://www.loteriasyapuestas.es/es/la-quiniela",
}

# Reducción oficial 2ª de 7 dobles en 16 apuestas (misma matriz que la hoja
# "Desarrollo 16 Apuestas"): fila = doble en orden de aparición, columna =
# apuesta; 0 = primer signo del doble, 1 = segundo.
MATRIZ_7_DOBLES = [
    [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1],
    [0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1],
    [0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1],
    [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1],
    [0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1, 0, 0, 1, 0, 1],
    [0, 1, 1, 0, 0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 0, 1],
    [0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0, 0, 1, 1],
]

HOJA_HIST = "Historial"
HOJA_RESUMEN = "Resumen y Pronóstico"
HOJA_DESARROLLO = "Desarrollo 16 Apuestas"
HOJA_BALANCE = "Balance"

# Columnas del Historial
C_JORNADA, C_FECHA, C_NUM, C_PARTIDO, C_MIO, C_REAL = "A", "B", "E", "F", "G", "H"
COLS_PCT = ["P", "Q", "R", "S"]  # % 1, % X, % 2, más apostado

log = logging.getLogger("quiniela")


# --------------------------------------------------------------------------
# Descarga de datos
# --------------------------------------------------------------------------
def _get_urllib(url: str) -> str:
    req = urllib.request.Request(url, headers=CABECERAS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def _get_curl_cffi(url: str) -> str:
    # El antibots de SELAE rechaza con 403 a urllib/requests por su huella TLS;
    # curl_cffi negocia la conexión igual que Chrome.
    from curl_cffi import requests as creq  # import diferido: dependencia opcional

    r = creq.get(url, impersonate="chrome", timeout=30,
                 headers={"Accept-Language": CABECERAS["Accept-Language"], "Referer": CABECERAS["Referer"]})
    r.raise_for_status()
    return r.text


_METODO_OK: list = []


def _get(url: str) -> str:
    """Descarga probando primero el método que ya funcionó en esta ejecución."""
    metodos = [_get_curl_cffi, _get_urllib]
    if _METODO_OK:
        metodos.sort(key=lambda m: m is not _METODO_OK[0])
    errores = []
    for m in metodos:
        try:
            texto = m(url)
            if not _METODO_OK:
                _METODO_OK.append(m)
                log.info("Descarga con %s", m.__name__.replace("_get_", ""))
            return texto
        except ImportError:
            errores.append("curl_cffi no instalado (pip install curl_cffi)")
        except Exception as e:  # noqa: BLE001
            errores.append(f"{m.__name__.replace('_get_', '')}: {e}")
    raise RuntimeError("; ".join(errores))


def _json(url: str):
    return json.loads(_get(url))


def descargar_sorteos(desde: dt.date, hasta: dt.date) -> list[dict]:
    url = URL_SORTEOS.format(desde=desde.strftime("%Y%m%d"), hasta=hasta.strftime("%Y%m%d"))
    datos = _json(url)
    return datos if isinstance(datos, list) else []


def descargar_proximos() -> list[dict]:
    datos = _json(URL_PROXIMOS)
    return datos if isinstance(datos, list) else []


def _nombre(equipo: str) -> str:
    """'Castellón (m)' -> 'Castellón (M)', como aparece en el boleto."""
    return re.sub(r"\((m|f)\)\s*$", lambda m: f"({m.group(1).upper()})", " ".join(str(equipo).split()))


def construir_jornada_abierta(proximo: dict, jornada_fecha: list[dict], estadisticas: dict | None) -> dict | None:
    """Partidos (fechav3) y % del público (estadisticas) de la jornada abierta."""
    if not jornada_fecha:
        return None
    j = jornada_fecha[0]
    partidos = {i + 1: f"{_nombre(p['local'])} - {_nombre(p['visitante'])}"
                for i, p in enumerate(j.get("partidos", []))}
    if len(partidos) < 15:
        return None
    pct, pleno = [], []
    if isinstance(estadisticas, dict):
        filas = {int(v["orden"]): v for k, v in estadisticas.items() if isinstance(v, dict) and "orden" in v}
        try:
            pct = [[int(filas[n]["valor1"]), int(filas[n]["valorx"]), int(filas[n]["valor2"])] for n in range(1, 15)]
        except (KeyError, TypeError, ValueError):
            log.warning("Los %% del público no tienen el formato esperado")
            pct = []
        f15 = filas.get(15, {})
        try:
            pleno = [[int(f15[f"valor{g}l"]) for g in ("0", "1", "2", "m")],
                     [int(f15[f"valor{g}v"]) for g in ("0", "1", "2", "m")]]
        except (KeyError, TypeError, ValueError):
            pleno = []
    cierre = None
    if proximo.get("cierre"):
        c = dt.datetime.fromisoformat(str(proximo["cierre"]))
        cierre = f"{c:%d/%m/%Y %H:%M}"
    return {"jornada": int(j.get("jornada") or proximo["jornada"]), "partidos": partidos,
            "pct": pct, "pleno": pleno, "cierre": cierre, "temporada": j.get("temporada")}


def descargar_jornada_abierta(proximos: list[dict]) -> dict | None:
    abiertos = [p for p in proximos if p.get("estado") == "abierto"]
    if not abiertos:
        log.info("No hay jornada abierta en este momento")
        return None
    p = abiertos[0]
    fecha = a_fecha(p["fecha"])
    jf = _json(URL_FECHA.format(fecha=fecha.strftime("%Y%m%d")))
    temporada = str((jf[0].get("temporada") if jf else None) or fecha.year)[:4]
    try:
        est = _json(URL_ESTADISTICAS.format(jornada=p["jornada"], temporada=temporada))
    except Exception as e:  # noqa: BLE001
        log.warning("No se pudieron descargar los %% del público: %s", e)
        est = None
    return construir_jornada_abierta(p, jf, est)


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------
def normalizar(nombre: str) -> str:
    s = unicodedata.normalize("NFKD", str(nombre)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"^p-15:\s*", "", s)
    s = re.sub(r"\((m|f)\)", r" \1 ", s)
    s = re.sub(r"\bde\b", " ", s)
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def partido_oficial(p: dict) -> str:
    return f"{p['local'].strip()} - {p['visitante'].strip()}"


_PALABRAS_VACIAS = {"m", "f", "at", "atletico", "r", "real", "club", "cf", "fc", "cd", "ud", "sd", "sc", "b"}


def _tokens(nombre: str) -> set[str]:
    return {t for t in normalizar(nombre).split() if t not in _PALABRAS_VACIAS} or set(normalizar(nombre).split())


def mismo_partido(mio: str, oficial: dict) -> bool:
    """Tolera abreviaturas ("At. Madrid" / "Atlético Madrid", "PSG" / "Psg")."""
    texto = re.sub(r"^\s*P-15:\s*", "", str(mio))
    partes = re.split(r"\s+-\s+", texto, maxsplit=1)
    if len(partes) != 2:
        return False
    return bool(_tokens(partes[0]) & _tokens(oficial["local"])) and bool(
        _tokens(partes[1]) & _tokens(oficial["visitante"]))


def signos(pron: str) -> set[str]:
    if pron is None:
        return set()
    s = str(pron).strip().upper().replace(" ", "")
    return set(p for p in re.split(r"[-/]", s) if p) if "-" in s or "/" in s else set(s)


def a_fecha(v) -> dt.date | None:
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    try:
        return dt.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def euros(texto) -> float:
    try:
        return float(str(texto).replace(".", "").replace(",", "."))
    except ValueError:
        return 0.0


# --------------------------------------------------------------------------
# Lectura de bloques del Historial
# --------------------------------------------------------------------------
def leer_bloques(ws) -> list[dict]:
    """Cada bloque: fila de cabecera (sin número de partido) + filas 1..15."""
    bloques: list[dict] = []
    actual = None
    for r in range(5, ws.max_row + 1):
        j = ws[f"{C_JORNADA}{r}"].value
        if not j:
            continue
        num = ws[f"{C_NUM}{r}"].value
        if num in (None, ""):
            actual = {"jornada": str(j).strip(), "cabecera": r, "filas": {},
                      "fecha": a_fecha(ws[f"{C_FECHA}{r}"].value)}
            bloques.append(actual)
        elif actual is not None and str(j).strip() == actual["jornada"]:
            actual["filas"][int(num)] = r
    return bloques


def numero_jornada(etiqueta: str) -> int | None:
    m = re.search(r"\d+", str(etiqueta))
    return int(m.group()) if m else None


# --------------------------------------------------------------------------
# Resultados y balance
# --------------------------------------------------------------------------
def rellenar_resultados(ws, bloque: dict, sorteo: dict) -> bool:
    oficiales = {p["posicion"]: p for p in sorteo["partidos"]}
    coincidencias = sum(
        1 for n, r in bloque["filas"].items()
        if n <= 14 and n in oficiales and mismo_partido(ws[f"{C_PARTIDO}{r}"].value or "", oficiales[n])
    )
    if coincidencias < min(10, len([n for n in bloque["filas"] if n <= 14])):
        log.warning("%s: los partidos no coinciden con la jornada oficial %s (%d/14). No se toca.",
                    bloque["jornada"], sorteo.get("jornada"), coincidencias)
        return False
    for n, r in bloque["filas"].items():
        p = oficiales.get(n)
        if not p:
            continue
        signo = p["signo"].strip()
        if not signo:
            continue  # partido sin resultado aún
        celda = ws[f"{C_REAL}{r}"]
        if celda.value in (None, ""):
            celda.value = signo
    return True


def columnas_jugadas(pron: list[set[str]], dobles_orden: list[int], usar_reducida: bool):
    if usar_reducida:
        cols = []
        for k in range(16):
            col = []
            for i, s in enumerate(pron):
                if len(s) == 1:
                    col.append(next(iter(s)))
                else:
                    d = dobles_orden.index(i)
                    a, b = s_ordenado(s)
                    col.append(b if MATRIZ_7_DOBLES[d][k] else a)
            cols.append(col)
        return cols, "Reducida 2ª (7 dobles)"
    opciones = [s_ordenado(s) for s in pron]
    return [list(c) for c in itertools.product(*opciones)], "Directa"


def s_ordenado(s: set[str]) -> list[str]:
    orden = {"1": 0, "X": 1, "2": 2}
    return sorted(s, key=lambda x: orden.get(x, 9))


def calcular_balance(ws, bloque: dict, sorteo: dict, textos_pron: list[str]) -> dict | None:
    pron = [signos(t) for t in textos_pron]
    if len(pron) != 14 or any(not s for s in pron):
        return None
    reales = {p["posicion"]: p["signo"].strip() for p in sorteo["partidos"]}
    if any(not reales.get(i) for i in range(1, 15)):
        return None
    n_dobles = sum(len(s) == 2 for s in pron)
    n_triples = sum(len(s) == 3 for s in pron)
    dobles_orden = [i for i, s in enumerate(pron) if len(s) == 2]
    usar_reducida = n_dobles == 7 and n_triples == 0
    cols, sistema = columnas_jugadas(pron, dobles_orden, usar_reducida)

    escr = {e["categoria"]: euros(e["premio"]) for e in sorteo.get("escrutinio", [])}
    premio_por_aciertos = {14: escr.get(2, 0), 13: escr.get(3, 0), 12: escr.get(4, 0),
                           11: escr.get(5, 0), 10: escr.get(6, 0)}
    fila15 = bloque["filas"].get(15)
    pleno_mio = str(ws[f"{C_MIO}{fila15}"].value or "").strip().upper() if fila15 else ""
    pleno_real = reales.get(15, "")
    pleno_ok = bool(pleno_mio) and pleno_mio.replace(" ", "") == pleno_real.replace(" ", "").upper()

    conteo = {k: 0 for k in (14, 13, 12, 11, 10)}
    plenos = 0
    for c in cols:
        a = sum(c[i] == reales[i + 1] for i in range(14))
        if a in conteo:
            conteo[a] += 1
        if a == 14 and pleno_ok:
            plenos += 1
    premio = sum(conteo[k] * premio_por_aciertos[k] for k in conteo) + plenos * escr.get(1, 0)
    coste = len(cols) * PRECIO_APUESTA
    cubiertos = sum(reales[i + 1] in pron[i] for i in range(14))
    mejor = max(sum(c[i] == reales[i + 1] for i in range(14)) for c in cols)
    return {
        "sistema": sistema, "apuestas": len(cols), "coste": coste, "cubiertos": cubiertos,
        "mejor": mejor, "conteo": conteo, "plenos": plenos, "premio": round(premio, 2),
        "beneficio": round(premio - coste, 2), "premios_ofic": premio_por_aciertos,
        "pleno_premio": escr.get(1, 0),
    }


CABECERA_BALANCE = [
    "Jornada", "Fecha sorteo", "Temporada", "Sistema", "Nº apuestas", "Coste (€)",
    "Partidos cubiertos (de 14)", "Mejor columna", "Nº de 14", "Nº de 13", "Nº de 12",
    "Nº de 11", "Nº de 10", "Pleno al 15", "Premio cobrado (€)", "Beneficio (€)",
    "Beneficio acumulado (€)", "Premios oficiales 14 / 13 / 12 / 11 / 10 (€)", "Actualizado",
]


def hoja_balance(wb):
    if HOJA_BALANCE in wb.sheetnames:
        return wb[HOJA_BALANCE]
    ws = wb.create_sheet(HOJA_BALANCE, index=wb.sheetnames.index(HOJA_HIST) + 1)
    ws["A1"] = "Balance por jornada (premios del escrutinio oficial de SELAE)"
    ws["A1"].font = Font(bold=True, size=14, color="FF17365D")
    ws["A2"] = (f"Coste: {PRECIO_APUESTA:.2f} € por apuesta. Con 7 dobles y ningún triple se asume la "
                "reducción oficial 2ª (16 apuestas, 12 €); en otro caso, apuesta directa completa.")
    ws["A2"].font = Font(italic=True, color="FF595959")
    for i, t in enumerate(CABECERA_BALANCE, start=1):
        c = ws.cell(row=4, column=i, value=t)
        c.font = Font(bold=True, color="FFFFFFFF")
        c.fill = PatternFill("solid", fgColor="FF17365D")
        c.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
    anchos = [9, 12, 11, 22, 11, 10, 13, 11, 8, 8, 8, 8, 8, 10, 13, 12, 14, 34, 17]
    for i, w in enumerate(anchos, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[4].height = 45
    ws.freeze_panes = "B5"
    return ws


def escribir_balance(wb, bloque: dict, sorteo: dict, b: dict) -> None:
    ws = hoja_balance(wb)
    fila = None
    for r in range(5, ws.max_row + 1):
        if str(ws[f"A{r}"].value or "").strip() == bloque["jornada"]:
            fila = r
            break
    if fila is None:
        fila = 5
        while ws[f"A{fila}"].value:
            fila += 1
    po = b["premios_ofic"]
    valores = [
        bloque["jornada"], a_fecha(sorteo["fecha_sorteo"]), sorteo.get("temporada"), b["sistema"],
        b["apuestas"], b["coste"], b["cubiertos"], b["mejor"], b["conteo"][14], b["conteo"][13],
        b["conteo"][12], b["conteo"][11], b["conteo"][10], "Sí" if b["plenos"] else "No",
        b["premio"], b["beneficio"], f"=SUM($P$5:P{fila})",
        " / ".join(f"{po[k]:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                   for k in (14, 13, 12, 11, 10)),
        dt.datetime.now().replace(microsecond=0),
    ]
    for i, v in enumerate(valores, start=1):
        c = ws.cell(row=fila, column=i, value=v)
        c.alignment = Alignment(horizontal="center")
    ws[f"B{fila}"].number_format = "dd/mm/yyyy"
    for col in ("F", "O", "P", "Q"):
        ws[f"{col}{fila}"].number_format = '#,##0.00 "€";[Red]-#,##0.00 "€"'
    ws[f"S{fila}"].number_format = "dd/mm/yyyy hh:mm"
    color = "FFE2EFDA" if b["beneficio"] >= 0 else "FFFCE4D6"
    ws[f"P{fila}"].fill = PatternFill("solid", fgColor=color)
    ordenar_balance(ws)


def ordenar_balance(ws) -> None:
    filas = []
    for r in range(5, ws.max_row + 1):
        if ws[f"A{r}"].value:
            filas.append([ws.cell(row=r, column=c).value for c in range(1, len(CABECERA_BALANCE) + 1)])
    filas.sort(key=lambda f: (a_fecha(f[1]) or dt.date.min, numero_jornada(f[0]) or 0))
    for i, f in enumerate(filas):
        r = 5 + i
        f[16] = f"=SUM($P$5:P{r})"
        for c, v in enumerate(f, start=1):
            ws.cell(row=r, column=c, value=v)


# --------------------------------------------------------------------------
# Nueva jornada y porcentajes
# --------------------------------------------------------------------------
def asegurar_cabecera_pct(ws) -> None:
    titulos = ["% 1 público", "% X público", "% 2 público", "Más apostado"]
    modelo = ws["O4"]
    for col, t in zip(COLS_PCT, titulos):
        c = ws[f"{col}4"]
        if c.value != t:
            c.value = t
            c.font, c.fill, c.alignment, c.border = (copy(modelo.font), copy(modelo.fill),
                                                    copy(modelo.alignment), copy(modelo.border))
        ws.column_dimensions[col].width = 12 if col != "S" else 14


def escribir_pct(ws, bloque: dict, datos: dict) -> None:
    if datos["pct"]:
        for n in range(1, 15):
            r = bloque["filas"].get(n)
            if not r:
                continue
            p1, px, p2 = datos["pct"][n - 1]
            for col, v in zip(COLS_PCT[:3], (p1, px, p2)):
                ws[f"{col}{r}"].value = v / 100
                ws[f"{col}{r}"].number_format = "0%"
            mayor = max((p1, "1"), (px, "X"), (p2, "2"))[1]
            ws[f"S{r}"].value = mayor
            ws[f"S{r}"].font = Font(bold=True)
    r15 = bloque["filas"].get(15)
    if r15 and datos["pleno"]:
        loc, vis = datos["pleno"]
        g = ["0", "1", "2", "M"]
        ws[f"P{r15}"].value = "Local " + " / ".join(f"{a}:{b}%" for a, b in zip(g, loc))
        ws[f"Q{r15}"].value = "Visit. " + " / ".join(f"{a}:{b}%" for a, b in zip(g, vis))
        ws[f"S{r15}"].value = f"{g[loc.index(max(loc))]}-{g[vis.index(max(vis))]}"
        ws[f"S{r15}"].font = Font(bold=True)
    if datos.get("cierre"):
        ws[f"P{bloque['cabecera']}"].value = f"% a {dt.datetime.now():%d/%m %H:%M}"
        ws[f"P{bloque['cabecera']}"].font = Font(italic=True, size=9)


def copiar_estilo_fila(ws, origen: int, destino: int, hasta_col: int = 19) -> None:
    for c in range(1, hasta_col + 1):
        a = ws.cell(row=origen, column=c)
        b = ws.cell(row=destino, column=c)
        if a.has_style:
            b.font, b.fill, b.border = copy(a.font), copy(a.fill), copy(a.border)
            b.alignment, b.number_format = copy(a.alignment), a.number_format
    ws.row_dimensions[destino].height = ws.row_dimensions[origen].height


def anadir_bloque(ws, bloques: list[dict], datos: dict, fecha: dt.date | None) -> dict:
    modelo = next(b for b in reversed(bloques) if len(b["filas"]) >= 15) if any(
        len(b["filas"]) >= 15 for b in bloques) else bloques[-1]
    cab0 = modelo["cabecera"]
    ultima = max(r for r in range(1, ws.max_row + 1) if ws[f"{C_JORNADA}{r}"].value not in (None, ""))
    inicio = ultima + 1
    etiqueta = f"J{datos['jornada']}"
    desplaz = inicio - cab0
    fin_modelo = max(modelo["filas"].values(), default=cab0)

    def traducir(f, origen_coord, destino_coord):
        f = Translator(f, origin=origen_coord).translate_formula(destino_coord)
        # Translator no mueve referencias absolutas ($A$6:$A$19): se desplazan
        # a mano las que apuntan dentro del bloque modelo.
        def mover(m):
            n = int(m.group(2))
            return f"{m.group(1)}{n + desplaz}" if cab0 <= n <= fin_modelo else m.group(0)
        return re.sub(r"(\$[A-Z]{1,3}\$)(\d+)", mover, f)

    # Fila de cabecera
    copiar_estilo_fila(ws, cab0, inicio)
    ws[f"A{inicio}"] = etiqueta
    ws[f"B{inicio}"] = fecha
    for col in ("C", "D"):
        f = ws[f"{col}{cab0}"].value
        if isinstance(f, str) and f.startswith("="):
            nueva = traducir(f, f"{col}{cab0}", f"{col}{inicio}")
            ws[f"{col}{inicio}"] = nueva
    fila_ref = modelo["filas"].get(1, cab0 + 1)
    fila_ref15 = modelo["filas"].get(15)
    nuevo = {"jornada": etiqueta, "cabecera": inicio, "filas": {}, "fecha": fecha}
    for n in range(1, 16):
        r = inicio + n
        ref = fila_ref15 if (n == 15 and fila_ref15) else fila_ref + min(n - 1, 13)
        copiar_estilo_fila(ws, ref, r)
        ws[f"A{r}"] = etiqueta
        ws[f"B{r}"] = fecha
        ws[f"E{r}"] = n
        ws[f"F{r}"] = datos["partidos"].get(n, "")
        for col in ("I", "J", "N", "O"):
            f = ws[f"{col}{ref}"].value
            if isinstance(f, str) and f.startswith("="):
                ws[f"{col}{r}"] = traducir(f, f"{col}{ref}", f"{col}{r}")
            elif n == 15 and col == "J":
                ws[f"{col}{r}"] = "Pleno"
            else:
                ws[f"{col}{r}"] = None
        ws.row_dimensions[r].outlineLevel = 1
        ws.row_dimensions[r].hidden = False
        nuevo["filas"][n] = r
    # Validaciones de datos para las nuevas filas
    rango_mios = f"G{inicio + 1}:G{inicio + 14} K{inicio + 1}:M{inicio + 14}"
    rango_real = f"H{inicio + 1}:H{inicio + 14}"
    hechas = set()
    for dv in ws.data_validations.dataValidation:
        if '"1,X,2,1-X' in (dv.formula1 or "") and "mios" not in hechas:
            dv.sqref = MultiCellRange(f"{dv.sqref} {rango_mios}")
            hechas.add("mios")
        elif (dv.formula1 or "") == '"1,X,2"' and "real" not in hechas:
            dv.sqref = MultiCellRange(f"{dv.sqref} {rango_real}")
            hechas.add("real")
    if "mios" not in hechas:
        dv = DataValidation(type="list", formula1='"1,X,2,1-X,1-2,X-2,1-X-2"', allow_blank=True)
        dv.add(rango_mios)
        ws.add_data_validation(dv)
    log.info("Añadida %s al Historial (filas %d-%d)", etiqueta, inicio, inicio + 15)
    return nuevo


# --------------------------------------------------------------------------
# Hoja "Resumen y Pronóstico"
# --------------------------------------------------------------------------
def jornada_resumen(ws) -> int | None:
    m = re.search(r"JORNADA\s*(\d+)", str(ws["A8"].value or ""), re.I)
    return int(m.group(1)) if m else None


def copiar_resumen_a_historial(wb, bloques: list[dict]) -> None:
    res, hist = wb[HOJA_RESUMEN], wb[HOJA_HIST]
    j = jornada_resumen(res)
    bloque = next((b for b in bloques if numero_jornada(b["jornada"]) == j), None)
    if not bloque:
        return
    copiados = 0
    # mientras la jornada está abierta (sin resultados reales) el Resumen manda: un signo cambiado se refleja;
    # cerrada, el Historial no se toca (puede contener lo realmente jugado)
    abierta = all(hist[f"{C_REAL}{r}"].value in (None, "") for r in bloque["filas"].values())
    for n in range(1, 16):
        r = bloque["filas"].get(n)
        v = res[f"C{9 + n}"].value
        if not r or v in (None, ""):
            continue
        actual = hist[f"{C_MIO}{r}"].value
        if actual in (None, "") or (abierta and str(actual).strip() != str(v).strip()):
            hist[f"{C_MIO}{r}"].value = str(v).strip()
            copiados += 1
    if copiados:
        log.info("Copiados %d pronósticos de '%s' a %s", copiados, HOJA_RESUMEN, bloque["jornada"])


def actualizar_resumen(wb, datos: dict) -> None:
    ws = wb[HOJA_RESUMEN]
    j_actual = jornada_resumen(ws)
    # una jornada menor es una respuesta atrasada, salvo que la diferencia sea grande (cambio de temporada)
    if j_actual is not None and j_actual - 10 <= datos["jornada"] < j_actual:
        return
    if j_actual != datos["jornada"]:
        cierre = f" (CIERRE {datos['cierre']})" if datos.get("cierre") else ""
        ws["A8"] = f"PRONOSTICO BASE - JORNADA {datos['jornada']}{cierre}"
        for n in range(1, 15):
            r = 9 + n
            ws[f"B{r}"] = datos["partidos"].get(n, "")
            ws[f"C{r}"] = None
            ws[f"E{r}"] = f'=IF(C{r}="","",LEFT(C{r},1))'
            ws[f"F{r}"] = f'=IF(OR(C{r}="",LEN(C{r})=1),"",RIGHT(C{r},1))'
        ws["B24"] = f"P-15: {datos['partidos'].get(15, '')}"
        ws["C24"] = None
        if HOJA_DESARROLLO in wb.sheetnames:
            wb[HOJA_DESARROLLO]["B19"] = f"P-15: {datos['partidos'].get(15, '')}"
        log.info("'%s' preparada para la jornada %d", HOJA_RESUMEN, datos["jornada"])
    # "Opción 0/1" dependen solo de C: se restauran por si se sobrescribieron a mano
    for r in range(10, 24):
        ws[f"E{r}"] = f'=IF(C{r}="","",LEFT(C{r},1))'
        ws[f"F{r}"] = f'=IF(OR(C{r}="",LEN(C{r})=1),"",RIGHT(C{r},1))'
    # Columnas de porcentajes junto al pronóstico
    titulos = ["% 1", "% X", "% 2", "Más apostado"]
    modelo = ws["G9"]
    for col, t in zip(("I", "J", "K", "L"), titulos):
        c = ws[f"{col}9"]
        c.value = t
        c.font, c.fill, c.alignment, c.border = (copy(modelo.font), copy(modelo.fill),
                                                copy(modelo.alignment), copy(modelo.border))
        ws.column_dimensions[col].width = 9 if col != "L" else 13
    if datos["pct"]:
        for n in range(1, 15):
            r = 9 + n
            p = datos["pct"][n - 1]
            for col, v in zip(("I", "J", "K"), p):
                ws[f"{col}{r}"] = v / 100
                ws[f"{col}{r}"].number_format = "0%"
                ws[f"{col}{r}"].alignment = Alignment(horizontal="center")
            ws[f"L{r}"] = max((p[0], "1"), (p[1], "X"), (p[2], "2"))[1]
            ws[f"L{r}"].font = Font(bold=True)
            ws[f"L{r}"].alignment = Alignment(horizontal="center")
    if datos["pleno"]:
        g = ["0", "1", "2", "M"]
        loc, vis = datos["pleno"]
        ws["I24"] = "L " + "/".join(map(str, loc))
        ws["J24"] = "V " + "/".join(map(str, vis))
        ws["L24"] = f"{g[loc.index(max(loc))]}-{g[vis.index(max(vis))]}"
    ws["I8"] = f"% del público a {dt.datetime.now():%d/%m %H:%M}"
    ws["I8"].font = Font(italic=True, size=9, color="FF595959")


# --------------------------------------------------------------------------
# Proceso principal
# --------------------------------------------------------------------------
def buscar_sorteo(sorteos: list[dict], bloque: dict, ws) -> dict | None:
    n = numero_jornada(bloque["jornada"])
    candidatos = [s for s in sorteos if str(s.get("jornada")) == str(n)]
    if bloque["fecha"]:
        candidatos.sort(key=lambda s: abs((a_fecha(s["fecha_sorteo"]) - bloque["fecha"]).days))
    for s in candidatos:
        if bloque["fecha"] and abs((a_fecha(s["fecha_sorteo"]) - bloque["fecha"]).days) > 10:
            continue
        r1 = bloque["filas"].get(1)
        p1 = next((p for p in s["partidos"] if p["posicion"] == 1), None)
        if r1 and p1 and not mismo_partido(ws[f"{C_PARTIDO}{r1}"].value or "", p1):
            continue
        return s
    return None


def procesar(wb, sorteos: list[dict], datos_abierta: dict | None, proximos: list[dict]) -> list[str]:
    ws = wb[HOJA_HIST]
    resumen: list[str] = []
    asegurar_cabecera_pct(ws)
    bloques = leer_bloques(ws)
    copiar_resumen_a_historial(wb, bloques)

    # 1) Resultados y balance
    for b in bloques:
        s = buscar_sorteo(sorteos, b, ws)
        if not s:
            continue
        if not s.get("escrutinio"):
            continue
        if any(ws[f"{C_REAL}{r}"].value in (None, "") for r in b["filas"].values()):
            if rellenar_resultados(ws, b, s):
                resumen.append(f"{b['jornada']}: resultados oficiales rellenados")
        textos = [ws[f"{C_MIO}{b['filas'][n]}"].value if n in b["filas"] else None for n in range(1, 15)]
        bal = calcular_balance(ws, b, s, textos)
        if bal:
            escribir_balance(wb, b, s, bal)
            resumen.append(
                f"{b['jornada']}: {bal['cubiertos']}/14 partidos cubiertos, mejor columna {bal['mejor']}, "
                f"premio {bal['premio']:.2f} €, coste {bal['coste']:.2f} €, beneficio {bal['beneficio']:+.2f} €")
        elif any(v not in (None, "") for v in textos):
            resumen.append(f"{b['jornada']}: faltan pronósticos en algún partido; no se calcula el beneficio")

    # 2) Jornada abierta
    if datos_abierta:
        etiqueta = f"J{datos_abierta['jornada']}"
        bloque = next((b for b in bloques if b["jornada"] == etiqueta), None)
        fecha = None
        for p in proximos:
            if str(p.get("jornada")) == str(datos_abierta["jornada"]):
                fecha = a_fecha(p.get("fecha"))
        if bloque is None:
            bloque = anadir_bloque(ws, bloques, datos_abierta, fecha)
            bloques.append(bloque)
            resumen.append(f"{etiqueta}: añadida al Historial para que rellenes tus signos")
        escribir_pct(ws, bloque, datos_abierta)
        actualizar_resumen(wb, datos_abierta)
        copiar_resumen_a_historial(wb, bloques)
        if datos_abierta["pct"]:
            resumen.append(f"{etiqueta}: % del público actualizados (cierre {datos_abierta.get('cierre')})")
    return resumen


def guardar(wb, ruta: Path) -> bool:
    copias = ruta.parent / "copias_seguridad"
    copias.mkdir(parents=True, exist_ok=True)
    if ruta.exists():
        shutil.copy2(ruta, copias / f"{ruta.stem}_{dt.datetime.now():%Y%m%d_%H%M%S}{ruta.suffix}")
        antiguas = sorted(copias.glob(f"{ruta.stem}_*{ruta.suffix}"))
        for f in antiguas[:-15]:
            try:
                f.unlink()
            except OSError:
                pass
    try:
        wb.save(ruta)
        return True
    except PermissionError:
        log.error("No se pudo guardar %s: ¿está abierto en Excel? Ciérralo y vuelve a ejecutar.", ruta)
        return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--excel", type=Path, default=EXCEL_POR_DEFECTO)
    ap.add_argument("--dias", type=int, default=45, help="días hacia atrás en los que buscar resultados")
    ap.add_argument("--sin-red", action="store_true", help="no descargar; usar los ficheros de prueba")
    ap.add_argument("--sorteos", type=Path, help="JSON de buscadorSorteos (pruebas)")
    ap.add_argument("--proximos", type=Path, help="JSON de proximosv3 (pruebas)")
    ap.add_argument("--fecha", type=Path, help="JSON de fechav3 de la jornada abierta (pruebas)")
    ap.add_argument("--estadisticas", type=Path, help="JSON de estadisticas (pruebas)")
    args = ap.parse_args(argv)

    LOG.parent.mkdir(parents=True, exist_ok=True)
    manejadores: list[logging.Handler] = [logging.FileHandler(LOG, encoding="utf-8")]
    if sys.stdout is not None:  # con pythonw.exe (tarea programada sin ventana) no hay consola
        manejadores.append(logging.StreamHandler(sys.stdout))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=manejadores)
    if not args.excel.exists():
        log.error("No existe el Excel %s", args.excel)
        return 1

    hoy = dt.date.today()
    sorteos, proximos, datos = [], [], None
    try:
        sorteos = (json.loads(args.sorteos.read_text(encoding="utf-8")) if args.sorteos
                   else [] if args.sin_red else descargar_sorteos(hoy - dt.timedelta(days=args.dias), hoy))
    except Exception as e:  # noqa: BLE001
        log.error("No se pudieron descargar los resultados: %s", e)
    try:
        proximos = (json.loads(args.proximos.read_text(encoding="utf-8")) if args.proximos
                    else [] if args.sin_red else descargar_proximos())
    except Exception as e:  # noqa: BLE001
        log.warning("No se pudo leer la próxima jornada: %s", e)
    try:
        if args.fecha:
            leer = lambda f: json.loads(f.read_text(encoding="utf-8")) if f else None  # noqa: E731
            abiertos = [p for p in proximos if p.get("estado") == "abierto"]
            datos = construir_jornada_abierta(abiertos[0], leer(args.fecha), leer(args.estadisticas)) if abiertos else None
        elif not args.sin_red:
            datos = descargar_jornada_abierta(proximos)
    except Exception as e:  # noqa: BLE001
        log.warning("No se pudo leer la jornada abierta: %s", e)
    log.info("Datos: %d sorteos celebrados, jornada abierta %s",
             len(sorteos), datos["jornada"] if datos else "no disponible")

    if not sorteos and not datos:
        log.error("No se ha descargado nada de SELAE: el Excel no se modifica.")
        return 3
    wb = openpyxl.load_workbook(args.excel)
    cambios = procesar(wb, sorteos, datos, proximos)
    for c in cambios:
        log.info(c)
    if not guardar(wb, args.excel):
        return 2
    (args.excel.parent / "ultimo_resumen_quiniela.txt").write_text(
        f"Actualizado {dt.datetime.now():%d/%m/%Y %H:%M}\n" + "\n".join(cambios) + "\n", encoding="utf-8")
    log.info("Excel guardado: %s", args.excel)
    return 0


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
