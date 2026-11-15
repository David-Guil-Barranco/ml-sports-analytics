"""Descargas de la Champions: Wikipedia (UNA petición por ejecución) y ligas nacionales de Football-Data (una vez).

- Wikipedia: API MediaWiki (action=parse, prop=wikitext) con User-Agent identificado; la respuesta se guarda en
  data/externos/champions_2026_27/ y, con sin_red=True, se usa esa caché sin tocar la red.
- Football-Data: https://www.football-data.co.uk/mmz4281/AAZZ/XX.csv (se sigue la redirección al dominio sin www),
  pausa entre peticiones, User-Agent genérico; las temporadas pasadas se descargan UNA vez (caché en
  data/externos/ligas_europa/); solo la temporada en curso se vuelve a pedir si se indica `actual=True`.
"""
from __future__ import annotations

import json
import os
import time
import urllib.parse
import urllib.request

from . import config as C


def _guardar(ruta, datos: bytes) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    tmp.write_bytes(datos)
    os.replace(tmp, ruta)


def descargar_wikipedia(sin_red: bool = False) -> tuple[str, dict]:
    """Devuelve (wikitexto, info). Con sin_red=True lee la caché (error claro si no existe)."""
    if sin_red:
        if not C.WIKI_JSON.exists():
            raise FileNotFoundError(f"Sin red y sin caché de Wikipedia ({C.WIKI_JSON}). Ejecuta una vez con red.")
        d = json.loads(C.WIKI_JSON.read_text(encoding="utf-8"))
        info = {"origen": "caché", "fecha_descarga": time.strftime("%Y-%m-%d %H:%M", time.localtime(C.WIKI_JSON.stat().st_mtime))}
        return d["parse"]["wikitext"], info
    q = urllib.parse.urlencode({"action": "parse", "page": C.WIKI_PAGINA, "prop": "wikitext|revid", "format": "json",
                                "formatversion": "2", "redirects": "1"})
    req = urllib.request.Request(C.WIKI_API + "?" + q, headers={"User-Agent": C.USER_AGENT_WIKI})
    with urllib.request.urlopen(req, timeout=60) as r:
        crudo = r.read()
    d = json.loads(crudo.decode("utf-8"))
    if "parse" not in d or "wikitext" not in d["parse"]:
        raise RuntimeError(f"Respuesta inesperada de la API de Wikipedia: {str(d)[:200]}")
    _guardar(C.WIKI_JSON, crudo)
    return d["parse"]["wikitext"], {"origen": "red", "fecha_descarga": time.strftime("%Y-%m-%d %H:%M"),
                                    "revid": d["parse"].get("revid")}


def temporadas_fd(hasta_inicio: int = 2026) -> list[str]:
    """Códigos AAZZ de 2008/09 a la temporada que empieza en `hasta_inicio`."""
    return [f"{y % 100:02d}{(y + 1) % 100:02d}" for y in range(C.PRIMERA_TEMPORADA_FD, hasta_inicio + 1)]


def ruta_liga(aazz: str, liga: str):
    return C.DIR_LIGAS / f"{liga}_{aazz}.csv"


def descargar_ligas(actual: bool = False, pausa: float = 1.0, progreso=print) -> dict:
    """Descarga lo que falte (y la temporada actual si actual=True). Devuelve {'nuevos': n, 'fallos': [..]}."""
    nuevos, fallos = 0, []
    ult = temporadas_fd()[-1]
    for aazz in temporadas_fd():
        for liga in C.LIGAS:
            ruta = ruta_liga(aazz, liga)
            if ruta.exists() and not (actual and aazz == ult):
                continue
            url = C.FD_URL.format(aazz=aazz, liga=liga)
            try:
                req = urllib.request.Request(url, headers={"User-Agent": C.USER_AGENT_FD})
                with urllib.request.urlopen(req, timeout=60) as r:
                    datos = r.read()
                if len(datos) < 200 or b"HomeTeam" not in datos[:3000]:
                    raise ValueError("el archivo no parece un CSV de Football-Data")
                _guardar(ruta, datos)
                nuevos += 1
                progreso(f"  descargado {liga} {aazz} ({len(datos)} bytes)")
            except Exception as e:  # noqa: BLE001 - se informa y se sigue
                fallos.append(f"{liga} {aazz}: {type(e).__name__}: {e}")
            time.sleep(pausa)
    return {"nuevos": nuevos, "fallos": fallos}


if __name__ == "__main__":
    import sys
    res = descargar_ligas(actual="--actual" in sys.argv)
    print(res["nuevos"], "nuevos;", len(res["fallos"]), "fallos")
    for f in res["fallos"]:
        print("  ", f)
