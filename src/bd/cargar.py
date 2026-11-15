"""Crea (desde cero) la base de datos SQLite de Primera y Segunda con datos de Football-Data.

Uso desde la raíz:
    python src/bd/cargar.py [--sin-informe] [--descargar]

- Fuentes: CSV locales de data/laliga (2008/09-2026/27) y caché de descargas
  (1993/94-2007/08) en data/externos/football_data_historico (ver descargar_historico.py).
- Idempotente: borra la base y la recrea; dos ejecuciones dan el mismo resultado.
"""
from __future__ import annotations

import argparse
import csv
import io
import sqlite3
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import equipos as eq  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
RUTA_BD = RAIZ / "data" / "bd" / "futbol.sqlite"
ESQUEMA = Path(__file__).with_name("esquema.sql")
DIR_LOCAL = RAIZ / "data" / "laliga"
DIR_CACHE = RAIZ / "data" / "externos" / "football_data_historico"

FUENTE = "Football-Data.co.uk"
LICENCIA = ("Sin licencia explícita; datos de libre descarga para uso no comercial, "
            "citando la fuente (https://www.football-data.co.uk/data.php)")
URL = "https://www.football-data.co.uk/mmz4281/{codigo}/{div}.csv"

COMPETICIONES = [("SP1", "Primera División", 1), ("SP2", "Segunda División", 2)]
PRIMER_ANIO = {"SP1": 1993, "SP2": 1996}
ULTIMO_ANIO = 2026

CASAS = ["B365", "BW", "IW", "LB", "PS", "PP", "WH", "VC", "GB", "SB", "SJ", "BS", "BFD", "BV", "SK",
         "BFE", "Max", "Avg", "BbMx", "BbAv"]
CASA_NORMAL = {"BbMx": "Max", "BbAv": "Avg"}
STATS = {  # columna fuente -> columna BD
    "HS": "tiros_local", "AS": "tiros_visitante", "HST": "tiros_puerta_local", "AST": "tiros_puerta_visitante",
    "HF": "faltas_local", "AF": "faltas_visitante", "HC": "corners_local", "AC": "corners_visitante",
    "HY": "amarillas_local", "AY": "amarillas_visitante", "HR": "rojas_local", "AR": "rojas_visitante",
    "HxG": "xg_local", "AxG": "xg_visitante",
}
STATS_REALES = {"xg_local", "xg_visitante"}


def codigo_fd(anio: int) -> str:
    return f"{anio % 100:02d}{(anio + 1) % 100:02d}"


def temporada_txt(anio: int) -> str:
    return f"{anio}-{(anio + 1) % 100:02d}"


def ruta_fuente(div: str, anio: int) -> Path | None:
    cod = codigo_fd(anio)
    if anio == 2026:
        candidatos = [DIR_LOCAL / f"{div}_26-27_football-data.csv"]
    elif anio >= 2008:
        candidatos = [DIR_LOCAL / f"{div}_{cod}.csv", DIR_LOCAL / f"{div}_{cod[:2]}-{cod[2:]}.csv"]
    else:
        candidatos = [DIR_CACHE / f"{div}_{cod}.csv"]
    return next((c for c in candidatos if c.exists()), None)


def leer_csv(ruta: Path) -> list[dict]:
    """Lee un CSV de Football-Data tolerando codificación y filas con más/menos campos que la cabecera."""
    crudo = ruta.read_bytes()
    try:
        texto = crudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = crudo.decode("latin-1")
    filas = list(csv.reader(io.StringIO(texto)))
    if not filas:
        return []
    cab = [c.strip() for c in filas[0]]
    salida = []
    for n, fila in enumerate(filas[1:], start=2):
        if not any(c.strip() for c in fila):
            continue  # fila vacía: se ignora sin más
        fila = (fila + [""] * len(cab))[: len(cab)]  # rellena o recorta (columnas extra al final)
        d = dict(zip(cab, (c.strip() for c in fila)))
        d["_linea"] = n
        salida.append(d)
    return salida


def parsear_fecha(txt: str, anio: int) -> str | None:
    partes = txt.split("/")
    if len(partes) != 3:
        return None
    try:
        d, m, y = (int(p) for p in partes)
    except ValueError:
        return None
    if y < 100:  # año de 2 cifras: se resuelve con la temporada (jul-dic = año de inicio)
        y = anio if m >= 7 else anio + 1
    try:
        return date(y, m, d).isoformat()
    except ValueError:
        return None


def entero(txt: str) -> int | None:
    try:
        return int(float(txt))
    except (TypeError, ValueError):
        return None


def decimal(txt: str) -> float | None:
    try:
        v = float(txt)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def cuotas_de_fila(fila: dict) -> list[tuple]:
    vistos, salida = set(), []
    for tipo, infijo in (("apertura", ""), ("cierre", "C")):
        for casa in CASAS:
            if infijo and casa.startswith("Bb"):
                continue
            norm = CASA_NORMAL.get(casa, casa)
            if (norm, tipo) in vistos:
                continue
            h, d, a = (decimal(fila.get(f"{casa}{infijo}{s}", "")) for s in "HDA")
            if None in (h, d, a) or min(h, d, a) <= 1.0:
                continue
            vistos.add((norm, tipo))
            salida.append((norm, tipo, h, d, a))
    return salida


def filas_temporada(div: str, anio: int, incidencias: list) -> list[dict]:
    ruta = ruta_fuente(div, anio)
    if ruta is None:
        incidencias.append((f"{div}_{codigo_fd(anio)}", None, "archivo fuente no encontrado"))
        return []
    rel = ruta.relative_to(RAIZ).as_posix()
    salida, vistos = [], {}
    for f in leer_csv(ruta):
        local, visit = f.get("HomeTeam", ""), f.get("AwayTeam", "")
        fecha = parsear_fecha(f.get("Date", ""), anio)
        gl, gv = entero(f.get("FTHG", "")), entero(f.get("FTAG", ""))
        if not local or not visit or fecha is None:
            incidencias.append((rel, f["_linea"], "fila sin equipos o con fecha ilegible"))
            continue
        if gl is None or gv is None:
            incidencias.append((rel, f["_linea"], f"partido sin resultado ({fecha} {local}-{visit})"))
            continue
        ftr = {"H": "1", "D": "X", "A": "2"}.get(f.get("FTR", ""))
        if ftr is None:
            ftr = "1" if gl > gv else ("X" if gl == gv else "2")
            incidencias.append((rel, f["_linea"], f"FTR ausente; derivado de los goles ({fecha} {local}-{visit})"))
        local_id, visit_id = eq.clave_equipo(local), eq.clave_equipo(visit)
        clave = (fecha, local_id, visit_id)
        if clave in vistos:
            incidencias.append((rel, f["_linea"], f"duplicado de la línea {vistos[clave]} ({fecha} {local}-{visit}); no se carga"))
            continue
        vistos[clave] = f["_linea"]
        hora = f.get("Time", "")[:5] or None
        salida.append({
            "div": div, "anio": anio, "fecha": fecha, "hora": hora, "local_raw": local, "visit_raw": visit,
            "local_id": local_id, "visit_id": visit_id, "gl": gl, "gv": gv,
            "htl": entero(f.get("HTHG", "")), "htv": entero(f.get("HTAG", "")), "ftr": ftr,
            "archivo": rel, "url": URL.format(codigo=codigo_fd(anio), div=div), "crudo": f,
        })
    return salida


def asignar_jornada(filas: list[dict]) -> None:
    """jornada_aprox = máx(nº de partido del local, nº de partido del visitante) en orden cronológico."""
    contador: dict[str, int] = {}
    for r in sorted(filas, key=lambda r: (r["fecha"], r["hora"] or "", r["local_id"])):
        contador[r["local_id"]] = contador.get(r["local_id"], 0) + 1
        contador[r["visit_id"]] = contador.get(r["visit_id"], 0) + 1
        r["jornada"] = max(contador[r["local_id"]], contador[r["visit_id"]])


def crear_bd(ruta: Path = RUTA_BD) -> dict:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    for sufijo in ("", "-wal", "-shm", "-journal"):
        p = Path(str(ruta) + sufijo)
        if p.exists():
            p.unlink()
    con = sqlite3.connect(ruta)
    con.executescript(ESQUEMA.read_text(encoding="utf-8"))
    con.executemany("INSERT INTO competiciones VALUES (?,?,?)", COMPETICIONES)
    incidencias: list[tuple] = []
    aliases: set[tuple] = set()
    ids_equipo: set[str] = set()
    for div, _, _ in COMPETICIONES:
        for anio in range(PRIMER_ANIO[div], ULTIMO_ANIO + 1):
            filas = filas_temporada(div, anio, incidencias)
            asignar_jornada(filas)
            for r in filas:
                for raw, eid in ((r["local_raw"], r["local_id"]), (r["visit_raw"], r["visit_id"])):
                    ids_equipo.add(eid)
                    aliases.add((raw, "football-data", eid))
            con.executemany("INSERT OR IGNORE INTO equipos VALUES (?,?)", [(e, e) for e in sorted(ids_equipo)])
            for r in sorted(filas, key=lambda r: (r["fecha"], r["hora"] or "", r["local_id"])):
                cur = con.execute(
                    "INSERT INTO partidos (competicion_id,temporada,jornada_aprox,fecha,hora,local_id,visitante_id,"
                    "goles_local,goles_visitante,goles_ht_local,goles_ht_visitante,resultado,fuente,licencia,url,archivo_origen)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (div, temporada_txt(anio), r["jornada"], r["fecha"], r["hora"], r["local_id"], r["visit_id"],
                     r["gl"], r["gv"], r["htl"], r["htv"], r["ftr"], FUENTE, LICENCIA, r["url"], r["archivo"]))
                pid = cur.lastrowid
                con.executemany("INSERT INTO cuotas VALUES (?,?,?,?,?,?)",
                                [(pid, *c) for c in cuotas_de_fila(r["crudo"])])
                vals = {col: (decimal(r["crudo"].get(src, "")) if col in STATS_REALES else entero(r["crudo"].get(src, "")))
                        for src, col in STATS.items()}
                if any(v is not None for v in vals.values()):
                    cols = list(vals)
                    con.execute(f"INSERT INTO estadisticas_partido (partido_id,{','.join(cols)}) VALUES (?{',?' * len(cols)})",
                                [pid, *(vals[c] for c in cols)])
    for e in sorted(ids_equipo):
        aliases.add((e, "football-data", e))
        aliases.add((eq.clave_normalizada_modelo(e), "modelo_team_key", e))
    con.executemany("INSERT OR IGNORE INTO alias_equipo VALUES (?,?,?)", sorted(aliases))
    con.executemany("INSERT INTO incidencias_carga VALUES (?,?,?)", incidencias)
    con.commit()
    resumen = {
        "partidos": con.execute("SELECT COUNT(*) FROM partidos").fetchone()[0],
        "equipos": con.execute("SELECT COUNT(*) FROM equipos").fetchone()[0],
        "incidencias": len(incidencias),
    }
    con.close()
    return resumen


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sin-informe", action="store_true", help="no regenerar docs/bd/cobertura_bd.md")
    ap.add_argument("--descargar", action="store_true", help="descargar antes lo que falte de 1993-2008 (una vez, con caché)")
    args = ap.parse_args()
    if args.descargar:
        import descargar_historico
        descargar_historico.descargar()
    res = crear_bd()
    print(f"BD creada: {RUTA_BD} -> {res}")
    if not args.sin_informe:
        import informe
        informe.generar()
        print("Informe: docs/bd/cobertura_bd.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
