"""Consultas útiles sobre la BD y exportación a Excel.

CLI (desde la raíz):
    python src/bd/consultas.py clasificacion --division SP1 --temporada 2025-26 [--jornada 10 | --fecha 2025-11-01] [--excel salida.xlsx]
    python src/bd/consultas.py sql "SELECT ..." [--excel salida.xlsx]

La jornada es aproximada (Football-Data no la da): un partido cuenta hasta la jornada J si
ambos equipos han jugado J partidos o menos en orden cronológico (ver `partidos.jornada_aprox`).
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
RUTA_BD = RAIZ / "data" / "bd" / "futbol.sqlite"


def conectar(ruta: Path = RUTA_BD) -> sqlite3.Connection:
    if not Path(ruta).exists():
        raise FileNotFoundError(f"No existe {ruta}; créala con `python src/bd/cargar.py`")
    return sqlite3.connect(f"file:{Path(ruta).as_posix()}?mode=ro", uri=True)


def clasificacion(con: sqlite3.Connection, division: str, temporada: str,
                  jornada: int | None = None, fecha_corte: str | None = None) -> pd.DataFrame:
    """Clasificación (3-1-0) de una división y temporada, con corte opcional por jornada o fecha (inclusive).

    Desempate: puntos, diferencia de goles, goles a favor (orden simple; no aplica los
    desempates oficiales de LaLiga por enfrentamientos directos).
    """
    where, params = "competicion_id = ? AND temporada = ?", [division, temporada]
    if jornada is not None:
        where += " AND jornada_aprox <= ?"
        params.append(int(jornada))
    if fecha_corte is not None:
        where += " AND fecha <= ?"
        params.append(fecha_corte)
    p = pd.read_sql_query(
        f"SELECT local_id, visitante_id, goles_local AS gl, goles_visitante AS gv FROM partidos WHERE {where}", con, params=params)
    if p.empty:
        return pd.DataFrame(columns=["puesto", "equipo", "PJ", "G", "E", "P", "GF", "GC", "DG", "Pts"])
    local = pd.DataFrame({"equipo": p.local_id, "GF": p.gl, "GC": p.gv})
    visit = pd.DataFrame({"equipo": p.visitante_id, "GF": p.gv, "GC": p.gl})
    t = pd.concat([local, visit], ignore_index=True)
    t["G"] = (t.GF > t.GC).astype(int)
    t["E"] = (t.GF == t.GC).astype(int)
    t["P"] = (t.GF < t.GC).astype(int)
    t["PJ"] = 1
    r = t.groupby("equipo", as_index=False)[["PJ", "G", "E", "P", "GF", "GC"]].sum()
    r["DG"] = r.GF - r.GC
    r["Pts"] = 3 * r.G + r.E
    r = r.sort_values(["Pts", "DG", "GF", "equipo"], ascending=[False, False, False, True]).reset_index(drop=True)
    r.insert(0, "puesto", range(1, len(r) + 1))
    return r


def ejecutar_sql(con: sqlite3.Connection, sql: str) -> pd.DataFrame:
    return pd.read_sql_query(sql, con)


def exportar_excel(df: pd.DataFrame, ruta: str | Path, hoja: str = "consulta") -> Path:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    hoja = hoja[:31]
    with pd.ExcelWriter(ruta, engine="openpyxl") as w:
        df.to_excel(w, sheet_name=hoja, index=False)
        ws = w.sheets[hoja]
        ws.freeze_panes = "A2"
        for col in ws.columns:
            ancho = max(len(str(c.value)) if c.value is not None else 0 for c in col)
            ws.column_dimensions[col[0].column_letter].width = min(max(ancho + 2, 6), 40)
    return ruta


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("clasificacion")
    c.add_argument("--division", required=True, choices=["SP1", "SP2"])
    c.add_argument("--temporada", required=True, help="p. ej. 2025-26")
    c.add_argument("--jornada", type=int)
    c.add_argument("--fecha", help="fecha de corte aaaa-mm-dd (inclusive)")
    c.add_argument("--excel")
    s = sub.add_parser("sql")
    s.add_argument("consulta")
    s.add_argument("--excel")
    args = ap.parse_args(argv)
    con = conectar()
    if args.cmd == "clasificacion":
        df = clasificacion(con, args.division, args.temporada, args.jornada, args.fecha)
        hoja = f"{args.division}_{args.temporada}"
    else:
        if not args.consulta.lstrip().lower().startswith(("select", "with")):
            print("Solo se permiten consultas SELECT/WITH.", file=sys.stderr)
            return 1
        df, hoja = ejecutar_sql(con, args.consulta), "consulta"
    print(df.to_string(index=False))
    if args.excel:
        print("Excel:", exportar_excel(df, args.excel, hoja))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
