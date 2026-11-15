"""Utilidades comunes de la carga de la Champions: normalización de nombres y estructura de partido."""
from __future__ import annotations

import re
import unicodedata

# palabras genéricas que se quitan SOLO al principio o al final del nombre al normalizar
GENERICAS = {"fc", "cf", "ac", "as", "sc", "fk", "sk", "afc", "ssc", "us", "ud", "cd", "sv", "bk", "if", "ik",
             "club", "calcio", "futbol", "football", "pfc", "fbk", "nk", "hnk", "kf", "gnk", "rc", "ca", "sd"}


def sin_acentos(txt: str) -> str:
    base = (txt.replace("ß", "ss").replace("ø", "o").replace("Ø", "O").replace("ł", "l").replace("Ł", "L")
            .replace("đ", "d").replace("ı", "i").replace("æ", "ae").replace("Æ", "AE").replace("œ", "oe")
            .replace("ð", "d").replace("þ", "th"))
    return "".join(c for c in unicodedata.normalize("NFKD", base) if not unicodedata.combining(c))


def normalizar(nombre: str) -> str:
    """Minúsculas, sin acentos ni puntuación, sin palabras genéricas (FC, CF, AC...) en los extremos."""
    t = sin_acentos(nombre).lower().replace("&", " and ")
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    toks = t.split()
    while len(toks) > 1 and toks[0] in GENERICAS:
        toks.pop(0)
    while len(toks) > 1 and toks[-1] in GENERICAS:
        toks.pop()
    return " ".join(toks)


def temporada_txt(anio: int) -> str:
    return f"{anio}-{(anio + 1) % 100:02d}"


def anio_inicio(temp: str) -> int:
    return int(temp[:4])


CAMPOS = ("temporada", "fase", "ronda", "grupo", "jornada", "ida_vuelta", "clasificatoria", "fecha", "hora",
          "local_nombre", "local_pais", "visit_nombre", "visit_pais", "gl", "gv", "htl", "htv", "etl", "etv", "pl", "pv",
          "fuente", "url", "archivo", "linea", "comentarios")


def partido_vacio(**kw) -> dict:
    p = {c: None for c in CAMPOS}
    p["clasificatoria"] = 0
    p.update(kw)
    return p
