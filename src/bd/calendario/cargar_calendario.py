"""Carga el calendario 2026/27 (caché de descargar_calendario.py) en la tabla `calendario` de data/bd/futbol.sqlite.

Uso: python src/bd/calendario/cargar_calendario.py [--bd RUTA] [--sin-informe]
No toca las tablas de la fase 1 (si se recrea la BD con src/bd/cargar.py hay que volver a lanzar esto).
Primera: openfootball (CC0). Segunda: TheSportsDB (dato comunitario, uso personal).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
import sys
import unicodedata
from pathlib import Path
from zoneinfo import ZoneInfo

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(AQUI))
import descargar_calendario  # noqa: E402
import parser_openfootball_calendario as pof  # noqa: E402

RUTA_BD = RAIZ / "data" / "bd" / "futbol.sqlite"
TEMPORADA = "2026-27"
MADRID = ZoneInfo("Europe/Madrid")

LIC_OF = "CC0 1.0 (dominio público), openfootball/espana"
LIC_TSDB = ("Dato comunitario de TheSportsDB (API gratuita con clave pública 123); "
            "sin licencia abierta explícita, solo uso personal/no comercial")
ESTADOS_JUGADO = {"FT", "AET", "PEN", "AWD", "WO", "MATCH FINISHED"}
ESTADOS_PROG = {"NS", "TBD", "", "NOT STARTED"}
ESTADOS_APLAZ = {"PST", "POSTPONED", "SUSP", "INT", "CANC", "ABD"}


class EquiposSinCasar(Exception):
    pass


def _sin_acentos(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def cargar_alias(ruta: Path = AQUI / "alias_calendario.json") -> dict[str, dict[str, str]]:
    return json.loads(ruta.read_text(encoding="utf-8"))


class Resolutor:
    """nombre de la fuente -> equipos.id; registra los que no casan."""

    def __init__(self, con: sqlite3.Connection, alias: dict[str, dict[str, str]]):
        self.ids = {r[0] for r in con.execute("SELECT id FROM equipos")}
        self.bd: dict[str, str] = {}
        for a, e in con.execute("SELECT alias, equipo_id FROM alias_equipo"):
            self.bd.setdefault(a, e)
            self.bd.setdefault(_sin_acentos(a), e)
        self.alias = alias
        self.sin_casar: dict[str, set[str]] = {}
        malos = [f"{f}:{n}->{v}" for f, d in alias.items() if not f.startswith("_")
                 for n, v in d.items() if v not in self.ids]
        if malos:
            raise EquiposSinCasar(f"alias_calendario.json apunta a claves que no existen en equipos: {malos}")

    def __call__(self, nombre: str, fuente: str) -> str | None:
        n = " ".join(nombre.split())
        eid = self.alias.get(fuente, {}).get(n) or self.bd.get(n) or self.bd.get(_sin_acentos(n))
        if eid is None or eid not in self.ids:
            self.sin_casar.setdefault(fuente, set()).add(n)
            return None
        return eid

    def comprobar(self) -> None:
        if self.sin_casar:
            det = "; ".join(f"{f}: {sorted(v)}" for f, v in sorted(self.sin_casar.items()))
            raise EquiposSinCasar(f"Equipos sin casar con la BD (añádelos a alias_calendario.json): {det}")


def _capturado(ruta: Path) -> str:
    return dt.datetime.fromtimestamp(ruta.stat().st_mtime, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _utc_desde_madrid(fecha: str, hora: str | None) -> str | None:
    if not hora:
        return None
    local = dt.datetime.fromisoformat(f"{fecha}T{hora}").replace(tzinfo=MADRID)
    return local.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def filas_primera(texto: str, res: Resolutor, capturado: str, url: str = descargar_calendario.URL_OF) -> list[dict]:
    filas = []
    for p in pof.parsear(texto):
        jugado = p.goles_local is not None
        filas.append(dict(
            competicion_id="SP1", temporada=TEMPORADA, jornada=p.jornada, fecha=p.fecha,
            hora_utc=_utc_desde_madrid(p.fecha, p.hora_local),
            local_id=res(p.local, "openfootball"), visitante_id=res(p.visitante, "openfootball"),
            estado="jugado" if jugado else "programado", estado_fuente="con marcador" if jugado else "sin marcador",
            resultado_fuente=f"{p.goles_local}-{p.goles_visitante}" if jugado else None,
            fuente="openfootball/espana (1-liga.txt)", licencia=LIC_OF, url=url, capturado_utc=capturado))
    return filas


def estado_tsdb(ev: dict) -> tuple[str, str]:
    raw = (ev.get("strStatus") or "").strip()
    if str(ev.get("strPostponed") or "").lower() == "yes":
        return "aplazado", raw or "postponed"
    u = raw.upper()
    if u in ESTADOS_JUGADO:
        return "jugado", raw
    if u in ESTADOS_PROG:
        return "programado", raw
    if u in ESTADOS_APLAZ:
        return "aplazado", raw
    return "otro", raw


def filas_segunda(directorio: Path, res: Resolutor) -> list[dict]:
    filas = []
    for ruta in sorted(directorio.glob("ronda_*.json")):
        r = int(ruta.stem.split("_")[1])
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        cap = _capturado(ruta)
        for ev in datos.get("events") or []:
            if ev.get("strSeason") != "2026-2027" or str(ev.get("idLeague")) != "4400":
                raise ValueError(f"{ruta.name}: evento de otra liga o temporada ({ev.get('strLeague')}, {ev.get('strSeason')})")
            if int(ev["intRound"]) != r:
                raise ValueError(f"{ruta.name}: evento de la ronda {ev['intRound']}")
            estado, raw = estado_tsdb(ev)
            h, a = ev.get("intHomeScore"), ev.get("intAwayScore")
            ts = ev.get("strTimestamp")
            filas.append(dict(
                competicion_id="SP2", temporada=TEMPORADA, jornada=r,
                fecha=ev.get("dateEventLocal") or ev.get("dateEvent"),
                hora_utc=(ts[:19] + "Z") if ts else None,
                local_id=res(ev["strHomeTeam"], "thesportsdb"), visitante_id=res(ev["strAwayTeam"], "thesportsdb"),
                estado=estado, estado_fuente=raw,
                resultado_fuente=f"{h}-{a}" if h not in (None, "") and a not in (None, "") else None,
                fuente="TheSportsDB eventsround", licencia=LIC_TSDB,
                url=descargar_calendario.URL_TSDB.format(r=r), capturado_utc=cap))
    return filas


def aplicar(con: sqlite3.Connection, filas: list[dict]) -> int:
    """Sustituye el calendario de la temporada por `filas` en una sola transacción."""
    con.executescript((AQUI / "esquema_calendario.sql").read_text(encoding="utf-8"))
    cols = ["competicion_id", "temporada", "jornada", "fecha", "hora_utc", "local_id", "visitante_id", "estado",
            "estado_fuente", "resultado_fuente", "fuente", "licencia", "url", "capturado_utc"]
    with con:
        con.execute("DELETE FROM calendario WHERE temporada = ?", (TEMPORADA,))
        con.executemany(f"INSERT INTO calendario ({','.join(cols)}) VALUES ({','.join(':' + c for c in cols)})", filas)
    return len(filas)


def construir(ruta_bd: Path = RUTA_BD, dir_of: Path = descargar_calendario.DIR_OF, dir_tsdb: Path = descargar_calendario.DIR_TSDB) -> int:
    con = sqlite3.connect(ruta_bd, timeout=60)
    try:
        res = Resolutor(con, cargar_alias())
        f_of = dir_of / "1-liga.txt"
        filas = filas_primera(f_of.read_text(encoding="utf-8"), res, _capturado(f_of))
        filas += filas_segunda(dir_tsdb, res)
        res.comprobar()
        return aplicar(con, filas)
    finally:
        con.close()


def partidos_pendientes(con: sqlite3.Connection, division: str) -> list[tuple]:
    """Filas pendientes (calendario sin resultado en `partidos`) de una división, listas para el simulador."""
    return con.execute("SELECT * FROM partidos_pendientes WHERE competicion_id = ?", (division,)).fetchall()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bd", type=Path, default=RUTA_BD)
    ap.add_argument("--sin-informe", action="store_true")
    a = ap.parse_args()
    n = construir(a.bd)
    print(f"calendario cargado: {n} partidos en {a.bd}")
    if not a.sin_informe:
        import informe_calendario
        print(informe_calendario.generar(a.bd))


if __name__ == "__main__":
    main()
