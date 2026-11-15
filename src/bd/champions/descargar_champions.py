"""Descarga UNA vez (con pausa y User-Agent genérico) las fuentes de la Champions a data/externos/champions/.

- footballcsv/europe-champions-league (CC0): AAAA-AA/champs.csv, 1992-93 a 2015-16 (hasta 2015-16 para validar el solape).
- openfootball/champions-league (CC0): AAAA-AA/cl.txt (y clq.txt si existe), 2011-12 a 2025-26.
Si el archivo ya está en caché no se vuelve a bajar.  Uso: python src/bd/champions/descargar_champions.py
"""
from __future__ import annotations

import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
CACHE = RAIZ / "data" / "externos" / "champions"
UA = "Mozilla/5.0 (compatible; investigacion-futbol/1.0)"
BASE_CSV = "https://raw.githubusercontent.com/footballcsv/europe-champions-league/master/{t}/champs.csv"
BASE_OF = "https://raw.githubusercontent.com/openfootball/champions-league/master/{t}/{f}.txt"


def temporada(anio: int) -> str:
    return f"{anio}-{(anio + 1) % 100:02d}"


def objetivos() -> list[tuple[str, Path]]:
    out = []
    for a in range(1992, 2016):
        out.append((BASE_CSV.format(t=temporada(a)), CACHE / "footballcsv" / f"{temporada(a)}_champs.csv"))
    for a in range(2011, 2026):
        out.append((BASE_OF.format(t=temporada(a), f="cl"), CACHE / "openfootball" / f"{temporada(a)}_cl.txt"))
        if a >= 2024:  # clasificatoria disponible
            out.append((BASE_OF.format(t=temporada(a), f="clq"), CACHE / "openfootball" / f"{temporada(a)}_clq.txt"))
    return out


def descargar(pausa: float = 0.6) -> list[str]:
    errores = []
    for url, destino in objetivos():
        if destino.exists() and destino.stat().st_size > 0:
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                destino.write_bytes(r.read())
            print("OK", url)
        except urllib.error.URLError as e:
            errores.append(f"{url}: {e}")
            print("ERROR", url, e)
        time.sleep(pausa)
    return errores


if __name__ == "__main__":
    err = descargar()
    sys.exit(1 if err else 0)
