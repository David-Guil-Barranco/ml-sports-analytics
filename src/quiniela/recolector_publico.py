"""Recolector de los porcentajes apostados por el público (LAE/SELAE) por signo y partido.

Fuente: API pública de SELAE (la misma que usa seguimiento_excel.py): endpoint `estadisticas?jornada=N&temporada=AAAA`, que
publica el "porcentaje estimado de apuestas" 1/X/2 de cada partido (y goles del Pleno al 15). NO se ha encontrado una fuente
descargable con histórico fiable: las webs de pronósticos (p. ej. apuestas-deportivas.es) publican tablas sueltas, con errores
y sin formato estable, y el archivo de premios de ApuestaQuiniela solo tiene resúmenes agregados por jornada.

Por tanto el histórico se construye CAPTURANDO cada jornada (append-only):
    data/quiniela/publico/porcentajes_publico.csv   (una fila por partido y captura)
    data/quiniela/publico/porcentajes_pleno15.csv   (goles del Pleno al 15)
`predecir_jornada.py` captura automáticamente cada vez que se ejecuta con la jornada abierta (solo añade si los % han
cambiado). Para tener un % lo más parecido al CIERRE, ejecutarlo también el día de cierre (viernes/sábado por la tarde).

Uso (en Windows con la .venv): python src/quiniela/recolector_publico.py            # captura la jornada abierta
                              python src/quiniela/recolector_publico.py --historico --desde 2024-08-01   # INTENTA bajar jornadas pasadas
`--historico` NO se ha podido probar desde el entorno del agente (sin acceso a SELAE): puede que la API devuelva los
porcentajes finales de jornadas pasadas o puede que no; revisar el resultado antes de usarlo en backtests.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/quiniela"))
DIR = ROOT / "data/quiniela/publico"
F_PUB, F_PLE = DIR / "porcentajes_publico.csv", DIR / "porcentajes_pleno15.csv"
C_PUB = ["capturado_utc", "fuente", "temporada", "jornada", "n", "local", "visitante", "pct1", "pctX", "pct2", "hash_captura"]
C_PLE = ["capturado_utc", "fuente", "temporada", "jornada", "local", "visitante", "loc0", "loc1", "loc2", "locM", "vis0", "vis1", "vis2", "visM", "hash_captura"]


def _append(path: Path, cols: list[str], filas: list[list]) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    nuevo = not path.exists()
    with open(path, "a", encoding="utf-8", newline="") as f:  # solo append
        if nuevo:
            f.write(",".join(cols) + "\n")
        pd.DataFrame(filas, columns=cols).to_csv(f, header=False, index=False)


def capturar(j: dict, temporada: str, fuente: str = "api_selae") -> bool:
    """Guarda los % de una jornada (dict de seguimiento_excel.construir_jornada_abierta). Devuelve True si añadió filas."""
    if not j.get("pct"):
        return False
    contenido = repr((j["jornada"], j["pct"], j.get("pleno")))
    h = hashlib.sha256(contenido.encode()).hexdigest()[:12]
    if F_PUB.exists():
        prev = pd.read_csv(F_PUB, dtype=str)
        if ((prev.jornada == str(j["jornada"])) & (prev.temporada == temporada) & (prev.hash_captura == h)).any():
            return False  # mismos % ya capturados
    ahora = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    filas = []
    for n in range(1, 15):
        loc, vis = [t.strip() for t in j["partidos"][n].split(" - ", 1)]
        filas.append([ahora, fuente, temporada, j["jornada"], n, loc, vis, *j["pct"][n - 1], h])
    _append(F_PUB, C_PUB, filas)
    if j.get("pleno") and j["partidos"].get(15):
        loc, vis = [t.strip() for t in j["partidos"][15].split(" - ", 1)]
        _append(F_PLE, C_PLE, [[ahora, fuente, temporada, j["jornada"], loc, vis, *j["pleno"][0], *j["pleno"][1], h]])
    return True


def historico(desde: dt.date, hasta: dt.date) -> int:
    import seguimiento_excel as se
    total = 0
    for s in se.descargar_sorteos(desde, hasta):
        try:
            temporada = str(s.get("temporada") or "")[:4]
            est = se._json(se.URL_ESTADISTICAS.format(jornada=s["jornada"], temporada=temporada))
            partidos = {int(p["posicion"]): f"{se._nombre(p['local'])} - {se._nombre(p['visitante'])}" for p in s.get("partidos", [])}
            j = se.construir_jornada_abierta({"jornada": s["jornada"]}, [{"jornada": s["jornada"], "temporada": s.get("temporada"),
                                              "partidos": [{"local": p["local"], "visitante": p["visitante"]} for p in s["partidos"]]}], est)
            if j and capturar(j, f"{int(temporada) % 100:02d}-{(int(temporada) + 1) % 100:02d}", fuente="api_historica_no_verificada"):
                total += 1
        except Exception as e:  # noqa: BLE001
            print(f"Jornada {s.get('jornada')}: {e}")
    return total


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--historico", action="store_true"); ap.add_argument("--desde", default="2024-08-01")
    ap.add_argument("--temporada", default="26-27")
    a = ap.parse_args()
    import seguimiento_excel as se
    if a.historico:
        print("Jornadas añadidas:", historico(dt.date.fromisoformat(a.desde), dt.date.today()))
    else:
        j = se.descargar_jornada_abierta(se.descargar_proximos())
        print("Capturada" if (j and capturar(j, a.temporada)) else "Nada nuevo que capturar")
