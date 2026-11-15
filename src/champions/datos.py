"""Datos de entrada del simulador de la Champions: ligas nacionales (Football-Data), ligas españolas y Champions (BD) y alias de clubes.

Alias (src/champions/alias_clubes.json, revisable a mano):
- `wikipedia`: destino del enlace de Wikipedia -> clave de `champions_clubes` (p. ej. «Real Madrid CF» -> «Real Madrid|ESP»).
- `clubes_nuevos`: claves de clubes sin partidos europeos en la BD (p. ej. Como) con su nombre y país; se declaran explícitamente.
- `football_data`: por liga, nombre de Football-Data -> clave de `champions_clubes`. Un club de liga que no está aquí es un club
  que nunca ha jugado la Champions (clave `liga:Nombre`), no un error.
Si un club de la Champions 2026/27 no casa, `resolver_clubes` falla con la lista completa.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

import pandas as pd

from . import config as C
from .descarga import ruta_liga, temporadas_fd


class ErrorAlias(ValueError):
    """Algún club no casa con la BD o falta en el JSON de alias."""


def cargar_alias(ruta: Path = C.ALIAS_JSON) -> dict:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def conectar(ruta: Path | str = C.RUTA_BD) -> sqlite3.Connection:
    ruta = Path(ruta)
    if not ruta.exists():
        raise FileNotFoundError(f"No existe la BD {ruta}. Ejecuta src/bd/cargar.py y src/bd/champions/cargar_champions.py.")
    return sqlite3.connect(f"file:{ruta.as_posix()}?mode=ro", uri=True)


def claves_bd(con) -> dict:
    """clave -> (nombre, país) de champions_clubes."""
    return {k: (n, p) for k, n, p in con.execute("select clave, nombre, pais from champions_clubes")}


def resolver_clubes(equipos_wiki: list[dict], alias: dict, con) -> dict:
    """enlace de Wikipedia -> clave. Falla con la lista de los que no casan (sin alias, o con alias a una clave inexistente)."""
    bd = claves_bd(con)
    nuevos = alias.get("clubes_nuevos", {})
    mapa, mal = {}, []
    for e in equipos_wiki:
        k = alias.get("wikipedia", {}).get(e["enlace"])
        if k is None:
            mal.append(f"{e['enlace']} ({e['pais']}): sin alias en {C.ALIAS_JSON.name}")
        elif k not in bd and k not in nuevos:
            mal.append(f"{e['enlace']} ({e['pais']}): la clave «{k}» no está en champions_clubes ni en clubes_nuevos")
        else:
            mapa[e["enlace"]] = k
    if mal:
        raise ErrorAlias("Clubes de la Champions que no casan con la BD (corrige alias_clubes.json):\n  - " + "\n  - ".join(mal))
    if len(set(mapa.values())) != len(mapa):
        raise ErrorAlias("Dos clubes de Wikipedia apuntan a la misma clave en alias_clubes.json.")
    return mapa


def resolver_partidos_wiki(partidos: list[dict], mapa: dict) -> list[str]:
    """Comprueba que todos los enlaces de los partidos están en el mapa; devuelve la lista de los que faltan."""
    falta = set()
    for p in partidos:
        for rol in ("local", "visitante"):
            if p[rol]["enlace"] not in mapa:
                falta.add(p[rol]["enlace"])
    return sorted(falta)


# ------------------------------------------------------------------ ligas nacionales
def _leer_csv(ruta: Path) -> pd.DataFrame:
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(ruta, encoding=enc, usecols=lambda c: c in ("Div", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"),
                               on_bad_lines="skip")
        except UnicodeDecodeError:
            continue
    raise ValueError(f"No se puede leer {ruta}")


def ligas_nacionales(alias: dict) -> pd.DataFrame:
    """Partidos de las 10 ligas (2008/09-2026/27) con las claves de club. Columnas: fecha, temporada, liga, local, visitante, gl, gv."""
    filas = []
    for aazz in temporadas_fd():
        temporada = f"{2000 + int(aazz[:2])}-{aazz[2:]}"
        for liga in C.LIGAS:
            ruta = ruta_liga(aazz, liga)
            if not ruta.exists():
                continue
            df = _leer_csv(ruta).dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG", "Date"])
            df["fecha"] = pd.to_datetime(df.Date, dayfirst=True, format="mixed", errors="coerce")
            df = df.dropna(subset=["fecha"])
            mapa = alias.get("football_data", {}).get(liga, {})
            for r in df.itertuples(index=False):
                loc = mapa.get(str(r.HomeTeam).strip(), f"{liga}:{str(r.HomeTeam).strip()}")
                vis = mapa.get(str(r.AwayTeam).strip(), f"{liga}:{str(r.AwayTeam).strip()}")
                filas.append((r.fecha, temporada, liga, loc, vis, int(r.FTHG), int(r.FTAG)))
    return pd.DataFrame(filas, columns=["fecha", "temporada", "liga", "local", "visitante", "gl", "gv"])


def liga_espanola(con) -> pd.DataFrame:
    """Primera (SP1) 2008/09 en adelante desde la BD, con la clave de champions_clubes (`FD|ESP`)."""
    df = pd.read_sql("select fecha, temporada, local_id, visitante_id, goles_local gl, goles_visitante gv from partidos "
                     "where competicion_id='SP1' and temporada>='2008-09'", con)
    df["fecha"] = pd.to_datetime(df.fecha)
    df["liga"] = "SP1"
    df["local"] = df.local_id + "|ESP"
    df["visitante"] = df.visitante_id + "|ESP"
    return df[["fecha", "temporada", "liga", "local", "visitante", "gl", "gv"]]


def champions_bd(con, desde: str = "2008-09") -> pd.DataFrame:
    """Todos los partidos europeos de la BD desde `desde` (incluye previas), con campos de ronda para filtrar y validar."""
    df = pd.read_sql(
        "select temporada, clasificatoria, fase, ronda, jornada, ida_vuelta, fecha, local_id local, visitante_id visitante, "
        "goles_local gl, goles_visitante gv, prorroga_local, prorroga_visitante, penaltis_local, penaltis_visitante "
        "from champions_partidos where temporada>=? order by fecha, id", con, params=(desde,))
    df["fecha"] = pd.to_datetime(df.fecha)
    df["neutral"] = (df.ida_vuelta == "unico")
    return df


def wiki_a_dataframe(partidos: list[dict], mapa: dict) -> pd.DataFrame:
    """Los partidos de la fase de liga 2026/27 (Wikipedia) con claves de club."""
    df = pd.DataFrame([{"jornada": p["jornada"], "fecha": pd.Timestamp(p["fecha"]), "hora": p["hora"],
                        "local": mapa[p["local"]["enlace"]], "visitante": mapa[p["visitante"]["enlace"]],
                        "gl": p["goles_local"], "gv": p["goles_visitante"], "jugado": p["jugado"]} for p in partidos])
    return df


def normaliza(s: str) -> str:
    s = re.sub(r"[^a-z0-9 ]", "", s.lower())
    return re.sub(r"\s+", " ", s).strip()


# ------------------------------------------------------------------ nombres para mostrar
_NOMBRES: dict | None = None


def diccionario_nombres() -> dict:
    global _NOMBRES
    if _NOMBRES is None:
        _NOMBRES = json.loads(C.NOMBRES_JSON.read_text(encoding="utf-8"))["nombres"]
    return _NOMBRES


def nombre_club(clave: str, respaldo: dict | None = None) -> str:
    """Nombre completo con tildes (diccionario nombres_clubes.json); si falta, el nombre de la BD (respaldo clave -> (nombre, país)) o la clave."""
    d = diccionario_nombres()
    if clave in d:
        return d[clave]
    if respaldo and clave in respaldo:
        return respaldo[clave][0]
    return clave.split("|")[0]


def comprobar_nombres(claves: list[str]) -> None:
    """Falla con la lista completa si algún club de la Champions no tiene nombre para mostrar, o si dos clubes acabarían con el mismo nombre."""
    d = diccionario_nombres()
    faltan = [c for c in claves if c not in d]
    if faltan:
        raise ValueError("Faltan nombres para mostrar en el Excel de la Champions. Añade estas claves a src/champions/nombres_clubes.json "
                         f"(clave -> nombre completo con tildes): {', '.join(faltan)}.")
    vistos: dict = {}
    for c in claves:
        if d[c] in vistos:
            raise ValueError(f"Nombre repetido en nombres_clubes.json: «{d[c]}» para {vistos[d[c]]} y {c}.")
        vistos[d[c]] = c
