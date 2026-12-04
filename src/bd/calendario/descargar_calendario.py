"""Descarga UNA vez el calendario 2026/27 y lo guarda en caché (no repite sin --refrescar).

- Segunda: TheSportsDB (clave pública 123), jornadas 1..42, pausa >= 8 s entre llamadas (Cloudflare corta tras ~7).
- Primera: openfootball/espana (CC0), un único TXT.
Uso: python src/bd/calendario/descargar_calendario.py [--refrescar] [--solo primera|segunda]
"""
from __future__ import annotations

import argparse
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
DIR_TSDB = RAIZ / "data" / "externos" / "calendario" / "thesportsdb"
DIR_OF = RAIZ / "data" / "externos" / "calendario" / "openfootball"
URL_TSDB = "https://www.thesportsdb.com/api/v1/json/123/eventsround.php?id=4400&r={r}&s=2026-2027"
URL_OF = "https://raw.githubusercontent.com/openfootball/espana/master/2026-27/1-liga.txt"
JORNADAS_SP2 = 42
PAUSA_S = 9


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (uso personal, proyecto sin fines comerciales)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def descargar_primera(refrescar: bool = False) -> Path:
    destino = DIR_OF / "1-liga.txt"
    if destino.exists() and not refrescar:
        return destino
    DIR_OF.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(_get(URL_OF))
    return destino


def descargar_segunda(refrescar: bool = False) -> list[Path]:
    DIR_TSDB.mkdir(parents=True, exist_ok=True)
    rutas = []
    for r in range(1, JORNADAS_SP2 + 1):
        destino = DIR_TSDB / f"ronda_{r:02d}.json"
        rutas.append(destino)
        if destino.exists() and destino.stat().st_size > 20 and not refrescar:
            continue
        for intento in range(3):
            try:
                destino.write_bytes(_get(URL_TSDB.format(r=r)))
                print(f"ronda {r}: ok", flush=True)
                break
            except Exception as e:  # noqa: BLE001
                print(f"ronda {r}: fallo {e}; reintento", flush=True)
                time.sleep(30)
        else:
            raise RuntimeError(f"No se pudo descargar la ronda {r}")
        time.sleep(PAUSA_S)
    return rutas


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refrescar", action="store_true")
    ap.add_argument("--solo", choices=["primera", "segunda"])
    a = ap.parse_args()
    if a.solo != "segunda":
        print(descargar_primera(a.refrescar))
    if a.solo != "primera":
        descargar_segunda(a.refrescar)


if __name__ == "__main__":
    main()
