"""Parser del wikitexto de «2026–27 UEFA Champions League league phase» (Wikipedia en inglés, CC BY-SA 4.0).

Extrae (1) los 36 equipos con su país y bombo de la sección «Teams and seeding» y (2) los 144 partidos de las plantillas
`{{#invoke:Football box|main ...}}` (o `{{Football box ...}}`): jornada (encabezado «Matchday N»), fecha (`{{Start date|Y|M|D}}`),
hora, equipos y marcador. Acepta guion normal, medio, largo, de cifra y el signo menos U+2212 en el marcador; un marcador vacío
es un partido pendiente. Cualquier otro texto en `score` es un error (no se adivina).
"""
from __future__ import annotations

import re

SEPARADORES = "-‐‑‒–—−"   # - ‐ ‑ ‒ – — −
RE_MARCADOR = re.compile(rf"^\s*(\d+)\s*[{re.escape(SEPARADORES)}]\s*(\d+)\s*$")
RE_EQUIPO_BOTE = re.compile(r"\{\{#invoke:flag\|fbaicon\|(\w{3})\}\}\s*\[\[([^\]]+)\]\]")
RE_CABECERA_BOTE = re.compile(r"^\|\+\s*Pot\s*(\d)", re.M)
RE_JORNADA = re.compile(r"^===\s*Matchday\s+(\d+)\s*===\s*$", re.M)
RE_INICIO_CAJA = re.compile(r"\{\{\s*(?:#invoke:\s*)?Football box(?:\s*\|\s*main)?\s*(?=\n|\|)", re.I)
RE_PARAM = re.compile(r"^\|\s*(\w+)\s*=[ \t]*(.*)$", re.M)
RE_FECHA = re.compile(r"\{\{\s*Start date\s*\|\s*(\d{4})\s*\|\s*(\d{1,2})\s*\|\s*(\d{1,2})", re.I)
RE_BANDERA = re.compile(r"\{\{\s*(?:#invoke:\s*flag\s*\|\s*)?fbaicon\s*\|\s*(\w{3})\s*\}\}", re.I)
RE_ENLACE = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")


class ErrorWikipedia(ValueError):
    """El wikitexto no tiene la forma esperada."""


def _equipo(texto: str) -> dict:
    """{'pais', 'enlace', 'nombre'} de un campo team1/team2: `[[Enlace|Nombre]] {{fbaicon|XXX}}` o con la bandera delante."""
    b = RE_BANDERA.search(texto)
    e = RE_ENLACE.search(texto)
    if not e:
        raise ErrorWikipedia(f"Equipo sin enlace en «{texto.strip()}».")
    return {"pais": b.group(1).upper() if b else None, "enlace": e.group(1).strip(), "nombre": (e.group(2) or e.group(1)).strip()}


def equipos(wikitexto: str) -> list[dict]:
    """Los equipos de la fase de liga, de las tablas de bombos: [{'bote', 'pais', 'enlace', 'nombre'}]."""
    ini = wikitexto.find("==Teams and seeding==")
    fin = wikitexto.find("==Draw==")
    if ini < 0 or fin < 0 or fin < ini:
        raise ErrorWikipedia("No se encuentra la sección «Teams and seeding».")
    seccion = wikitexto[ini:fin]
    marcas = [(m.start(), int(m.group(1))) for m in RE_CABECERA_BOTE.finditer(seccion)]
    salida = []
    for m in RE_EQUIPO_BOTE.finditer(seccion):
        bote = [b for pos, b in marcas if pos < m.start()]
        d = _equipo(m.group(0))
        salida.append({"bote": bote[-1] if bote else None, **d})
    return salida


def _parametros(caja: str) -> dict:
    return {k.lower(): v.strip() for k, v in RE_PARAM.findall(caja)}


def _cajas(wikitexto: str) -> list[tuple[int, str]]:
    """(posición, texto) de cada plantilla Football box: hasta el `}}` que ocupa una línea."""
    res = []
    for m in RE_INICIO_CAJA.finditer(wikitexto):
        fin = re.search(r"^\}\}\s*$", wikitexto[m.end():], re.M)
        if not fin:
            raise ErrorWikipedia("Plantilla Football box sin cierre.")
        res.append((m.start(), wikitexto[m.end():m.end() + fin.start()]))
    return res


def partidos(wikitexto: str) -> list[dict]:
    """Partidos de la fase de liga: {'jornada','fecha','hora','local','visitante','goles_local','goles_visitante','jugado'}.

    `local` y `visitante` son dicts de `_equipo`. Los goles son None si el partido no se ha jugado.
    """
    jornadas = [(m.start(), int(m.group(1))) for m in RE_JORNADA.finditer(wikitexto)]
    out = []
    for pos, caja in _cajas(wikitexto):
        previas = [j for p, j in jornadas if p < pos]
        if not previas:
            raise ErrorWikipedia("Partido fuera de un encabezado «Matchday N».")
        p = _parametros(caja)
        for campo in ("date", "team1", "team2", "score"):
            if campo not in p:
                raise ErrorWikipedia(f"A un partido le falta el campo «{campo}»: {caja[:120]!r}")
        f = RE_FECHA.search(p["date"])
        if not f:
            raise ErrorWikipedia(f"Fecha no reconocida: {p['date']!r}")
        hora = re.search(r"(\d{1,2}):(\d{2})", p.get("time", ""))
        marcador = p["score"].replace("&nbsp;", " ").strip()
        if marcador == "":
            gl = gv = None
        else:
            mm = RE_MARCADOR.match(marcador)
            if not mm:
                raise ErrorWikipedia(f"Marcador no reconocido: {p['score']!r} ({_equipo(p['team1'])['nombre']} - {_equipo(p['team2'])['nombre']}).")
            gl, gv = int(mm.group(1)), int(mm.group(2))
        out.append({"jornada": previas[-1], "fecha": f"{int(f.group(1)):04d}-{int(f.group(2)):02d}-{int(f.group(3)):02d}",
                    "hora": f"{int(hora.group(1)):02d}:{hora.group(2)}" if hora else None,
                    "local": _equipo(p["team1"]), "visitante": _equipo(p["team2"]),
                    "goles_local": gl, "goles_visitante": gv, "jugado": gl is not None})
    return out


def validar(eqs: list[dict], pts: list[dict]) -> list[str]:
    """Comprobaciones de coherencia: 36 equipos, 144 partidos, 8 por equipo (4 y 4), sin repetidos. Devuelve avisos (vacío = bien)."""
    av = []
    if len(eqs) != 36:
        av.append(f"Se esperaban 36 equipos y hay {len(eqs)}.")
    if len(pts) != 144:
        av.append(f"Se esperaban 144 partidos y hay {len(pts)}.")
    enl = {e["enlace"] for e in eqs}
    cont: dict = {}
    for p in pts:
        for rol in ("local", "visitante"):
            e = p[rol]["enlace"]
            if e not in enl:
                av.append(f"El equipo «{e}» de un partido no está en la lista de 36.")
            cont.setdefault(e, {"local": 0, "visitante": 0})[rol] += 1
    for e, c in cont.items():
        if c["local"] != 4 or c["visitante"] != 4:
            av.append(f"{e}: {c['local']} partidos de local y {c['visitante']} de visitante (deberían ser 4 y 4).")
    pares = [(p["local"]["enlace"], p["visitante"]["enlace"]) for p in pts]
    if len(set(pares)) != len(pares):
        av.append("Hay partidos repetidos (mismo local y visitante).")
    return av
