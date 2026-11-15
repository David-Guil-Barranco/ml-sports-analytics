"""Parser del formato football.txt de openfootball/champions-league (AAAA-AA/cl.txt y clq.txt).

Ejemplos de línea de partido:
    20:45  Manchester City (ENG)   v SSC Napoli (ITA)         1-1 (0-0)
           Atlético Madrid (ESP)   v PSV Eindhoven (NED)      8-7 pen. 0-0 a.e.t. (0-0)
           Bayern München (GER)    v Juventus (ITA)           4-2 a.e.t. (2-2, 0-2)
    Real Madrid (ESP) v Atlético Madrid (ESP) 5-3 pen. 1-1 a.e.t. (1-1, 1-0)
Convenciones (se contrastan con footballcsv en el solape 2011/12-2015/16):
  - Con prórroga, el primer marcador es el total tras la prórroga y la tupla es (90 minutos, descanso).
  - Con penaltis, el primer marcador son los penaltis y el siguiente (a.e.t.) el total tras la prórroga.
  - Con una sola cifra entre paréntesis y sin prórroga es el descanso.
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from comun import anio_inicio, partido_vacio

MESES = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
DIAS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

RE_FECHA = re.compile(r"^\s+(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$")
RE_PARTIDO = re.compile(
    r"^\s*(?:(\d{1,2}:\d{2})\s+)?(?P<l>.+?) \((?P<lp>[A-Z]{2,4})\)\s+v\s+(?P<v>.+?) \((?P<vp>[A-Z]{2,4})\)(?:\s+(?P<resto>\S.*))?$")
RE_RESTO = re.compile(
    r"^(?:(\d+)-(\d+)\s+pen\.\s+)?(\d+)-(\d+)(?:\s+(a\.e\.t\.))?(?:\s+\((\d+)-(\d+)(?:,\s*(\d+)-(\d+))?\))?$")

RONDAS = {
    "round of 16": "Octavos", "quarterfinals": "Cuartos", "semifinals": "Semifinales", "final": "Final",
    "1. round": "Previa 1", "2. round": "Previa 2", "3. round": "Previa 3", "round 1": "Previa 1",
    "round 2": "Previa 2", "round 3": "Previa 3", "play-offs": "Previa playoff", "playoffs": "Previa playoff",
}


def _fecha(dia: str, mes: str, d: int, anio: int | None, a0: int) -> date:
    if anio is not None:
        return date(anio, MESES[mes], d)
    for a in (a0, a0 + 1):  # el día de la semana distingue entre los dos años naturales de la temporada
        try:
            f = date(a, MESES[mes], d)
        except ValueError:
            continue
        if DIAS[f.weekday()] == dia:
            return f
    raise ValueError(f"fecha incoherente: {dia} {mes} {d} (temporada desde {a0})")


def _cabecera(txt: str, clasif: bool) -> dict:
    """Interpreta '▪ Group A', '▪ League, Matchday 3', '▪ Playoffs, Matchday 1', '▪ Finals, Round of 16'..."""
    h = {"fase": None, "ronda": None, "grupo": None, "jornada": None, "ida_vuelta": None}
    t = txt.strip()
    if clasif:
        h.update(fase="clasificatoria", ronda=RONDAS.get(t.lower(), t))
        return h
    m = re.match(r"(?:Group|Gruppe) ([A-Z])$", t)  # 'Group A' y, en 2020/21-2021/22, 'Gruppe G/H' (sic)
    if m:
        h.update(fase="grupos", ronda="Fase de grupos", grupo=m.group(1))
        return h
    m = re.match(r"Group, Matchday (\d+)$", t)  # 2023/24: agrupado por jornada, sin letra de grupo
    if m:
        h.update(fase="grupos", ronda="Fase de grupos", jornada=int(m.group(1)))
        return h
    m = re.match(r"League, Matchday (\d+)$", t)
    if m:
        h.update(fase="liga", ronda="Fase liga", jornada=int(m.group(1)))
        return h
    m = re.match(r"Playoffs, Matchday (\d+)$", t)
    if m:
        h.update(fase="eliminatoria", ronda="Playoff de acceso", jornada=int(m.group(1)),
                 ida_vuelta="ida" if m.group(1) == "1" else "vuelta")
        return h
    t2 = t.split(",")[-1].strip().lower() if t.startswith("Finals,") else t.lower()
    if t2 in RONDAS:
        h.update(fase="eliminatoria", ronda=RONDAS[t2])
        return h
    raise ValueError(f"cabecera no reconocida: {txt!r}")


def parsear(ruta: Path, temporada: str, clasificatoria: bool = False, url: str = "") -> tuple[list[dict], list[str]]:
    """Devuelve (partidos, avisos). Una línea con ' v ' que no se pueda interpretar es un aviso (nunca se descarta en silencio)."""
    a0 = anio_inicio(temporada)
    partidos: list[dict] = []
    avisos: list[str] = []
    cab = {"fase": None, "ronda": None, "grupo": None, "jornada": None, "ida_vuelta": None}
    fecha: date | None = None
    for n, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
        if linea.startswith("▪"):
            cab = _cabecera(linea[1:], clasificatoria)
            fecha = None
            continue
        if not linea.strip() or linea.startswith(("#", "=")):
            continue
        mf = RE_FECHA.match(linea)
        if mf and " v " not in linea:
            fecha = _fecha(mf.group(1), mf.group(2), int(mf.group(3)), int(mf.group(4)) if mf.group(4) else None, a0)
            continue
        if " v " not in linea:
            avisos.append(f"{ruta.name}:{n}: línea no reconocida: {linea.strip()[:80]}")
            continue
        mp = RE_PARTIDO.match(linea)
        if not mp or fecha is None or cab["fase"] is None:
            avisos.append(f"{ruta.name}:{n}: partido no interpretable: {linea.strip()[:80]}")
            continue
        resto = (mp.group("resto") or "").strip()
        p = partido_vacio(temporada=temporada, fase=cab["fase"], ronda=cab["ronda"], grupo=cab["grupo"],
                          jornada=cab["jornada"], ida_vuelta=cab["ida_vuelta"], clasificatoria=int(clasificatoria),
                          fecha=fecha.isoformat(), hora=mp.group(1), local_nombre=mp.group("l").strip(),
                          local_pais=mp.group("lp"), visit_nombre=mp.group("v").strip(), visit_pais=mp.group("vp"),
                          fuente="openfootball/champions-league", url=url, archivo=ruta.name, linea=n)
        if not resto:
            avisos.append(f"{ruta.name}:{n}: sin resultado ({p['local_nombre']} v {p['visit_nombre']}, {p['fecha']})")
            continue
        mr = RE_RESTO.match(resto)
        if not mr:
            avisos.append(f"{ruta.name}:{n}: resultado no interpretable: {resto!r}")
            continue
        pen_l, pen_v, a, b, aet, p1a, p1b, p2a, p2b = mr.groups()
        a, b = int(a), int(b)
        if pen_l is not None:
            p["pl"], p["pv"] = int(pen_l), int(pen_v)
        if aet:
            p["etl"], p["etv"] = a, b
            if p1a is not None:  # (90 min[, descanso])
                p["gl"], p["gv"] = int(p1a), int(p1b)
                if p2a is not None:
                    p["htl"], p["htv"] = int(p2a), int(p2b)
            else:
                avisos.append(f"{ruta.name}:{n}: prórroga sin marcador de 90 minutos; no se carga FT: {resto!r}")
        else:
            p["gl"], p["gv"] = a, b
            if p1a is not None:
                p["htl"], p["htv"] = int(p1a), int(p1b)
        partidos.append(p)
    return partidos, avisos
