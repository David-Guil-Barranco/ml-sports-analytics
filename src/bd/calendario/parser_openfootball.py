"""Parser del formato de texto de openfootball (p. ej. espana/2026-27/1-liga.txt, CC0).

Es texto libre con maquetación irregular: nombres largos pegados al ' v ', partidos sin hora,
fechas con o sin año, cabeceras de jornada repetidas (los aplazados reaparecen bajo su jornada
original). Se parsea línea a línea por equipos y fechas; el número de jornada es el de la última
cabecera `▪ Matchday N` y el día de la semana de cada fecha se comprueba contra el calendario real.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass

MESES = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
DIAS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

RE_JORNADA = re.compile(r"^\s*[▪•*#-]*\s*(?:Matchday|Jornada)\s+(\d+)\b", re.I)
RE_FECHA = re.compile(r"^\s+(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$")
RE_PARTIDO = re.compile(
    r"^\s+(?:(\d{1,2}:\d{2})\s+)?(?P<local>\S.*?)\s+v\s+(?P<visit>\S.*?)"
    r"(?:\s+(?P<gl>\d+)-(?P<gv>\d+)(?:\s*\((?P<hl>\d+)-(?P<hv>\d+)\))?)?\s*$")


class ErrorParseo(ValueError):
    pass


@dataclass(frozen=True)
class PartidoTexto:
    jornada: int
    fecha: str                 # aaaa-mm-dd
    hora_local: str | None     # hh:mm (hora de España según la fuente)
    local: str
    visitante: str
    goles_local: int | None
    goles_visitante: int | None
    linea: int


def _fecha(dia: str, mes: str, num: str, anio: str | None, anio_inicio: int, n: int) -> dt.date:
    m = MESES[mes]
    a = int(anio) if anio else (anio_inicio if m >= 7 else anio_inicio + 1)
    try:
        f = dt.date(a, m, int(num))
    except ValueError as e:
        raise ErrorParseo(f"línea {n}: fecha imposible ({mes} {num} {a})") from e
    if DIAS[f.weekday()] != dia:
        raise ErrorParseo(f"línea {n}: {dia} {mes} {num} {a} no cae en {dia} (cae en {DIAS[f.weekday()]})")
    return f


def parsear(texto: str, anio_inicio: int = 2026) -> list[PartidoTexto]:
    """Devuelve los partidos del texto. Falla con ErrorParseo ante líneas no reconocidas."""
    jornada: int | None = None
    fecha: dt.date | None = None
    out: list[PartidoTexto] = []
    for n, bruta in enumerate(texto.splitlines(), 1):
        linea = bruta.rstrip()
        if not linea.strip() or linea.lstrip().startswith(("=", "#")) and not RE_JORNADA.match(linea):
            continue
        if (m := RE_JORNADA.match(linea)):
            jornada, fecha = int(m.group(1)), None
            continue
        if (m := RE_FECHA.match(linea)):
            fecha = _fecha(*m.groups(), anio_inicio, n)
            continue
        if (m := RE_PARTIDO.match(linea)):
            if jornada is None or fecha is None:
                raise ErrorParseo(f"línea {n}: partido sin cabecera de jornada o sin fecha: {linea.strip()!r}")
            gl, gv = m.group("gl"), m.group("gv")
            out.append(PartidoTexto(jornada, fecha.isoformat(), m.group(1),
                                    " ".join(m.group("local").split()), " ".join(m.group("visit").split()),
                                    int(gl) if gl is not None else None, int(gv) if gv is not None else None, n))
            continue
        raise ErrorParseo(f"línea {n}: no reconocida: {linea.strip()!r}")
    return out
