"""Descarga única (con caché) de Primera 1993/94-2007/08 y Segunda 1996/97-2007/08 de Football-Data.

Fuente: https://www.football-data.co.uk/ (datos de uso libre para fines no comerciales, según su web).
Uso: python src/bd/descargar_historico.py
"""
from __future__ import annotations

import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CACHE = RAIZ / "data" / "externos" / "football_data_historico"
URL = "https://www.football-data.co.uk/mmz4281/{codigo}/{div}.csv"
PAUSA_S = 2.0


def codigo(anio_inicio: int) -> str:
    return f"{anio_inicio % 100:02d}{(anio_inicio + 1) % 100:02d}"


def temporadas_a_descargar() -> list[tuple[str, int]]:
    """(división, año de inicio) de lo que no está en data/laliga."""
    lista = [("SP1", a) for a in range(1993, 2008)] + [("SP2", a) for a in range(1996, 2008)]
    return lista


def ruta_cache(div: str, anio: int) -> Path:
    return CACHE / f"{div}_{codigo(anio)}.csv"


def descargar() -> list[str]:
    CACHE.mkdir(parents=True, exist_ok=True)
    fallos = []
    for div, anio in temporadas_a_descargar():
        destino = ruta_cache(div, anio)
        if destino.exists() and destino.stat().st_size > 0:
            continue
        url = URL.format(codigo=codigo(anio), div=div)
        peticion = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (cliente de datos)"})
        try:
            with urllib.request.urlopen(peticion, timeout=30) as r:
                destino.write_bytes(r.read())
            print("descargado", url)
        except (urllib.error.URLError, TimeoutError) as e:
            fallos.append(f"{url}: {e}")
            print("FALLO", url, e)
        time.sleep(PAUSA_S)
    return fallos


if __name__ == "__main__":
    f = descargar()
    raise SystemExit(1 if f else 0)
