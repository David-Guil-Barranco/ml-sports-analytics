"""Una simulación guardada por jornada de la fase de liga (para ver en el Excel cómo estaba todo tras cada jornada y qué cambió).

    PYTHONPATH=src python -m champions.jornadas [--sims 10000] [--dir RUTA]

Cada foto es la situación al final del último día de la jornada N: solo los resultados y el Elo hasta ese día
(produccion.construir con hasta_fecha) y la p de los partidos que quedaban entonces. La jornada 0 es la víspera del primer partido.
Escribe data/champions/jornadas_2026_27/J{NN}.json y nunca sobrescribe. En el repositorio solo lo escribe la tarea diaria de
GitHub (`champions.jornadas`); en local se usa --dir para pruebas.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as C

DIR = C.DIR_DATOS / "jornadas_2026_27"
VERSION = 1


def ruta(directorio: Path, jornada: int) -> Path:
    return Path(directorio) / f"J{jornada:02d}.json"


def cortes_cerrados(wiki_df: pd.DataFrame, hoy: dt.date) -> list[tuple[int, str]]:
    """[(jornada, fecha_corte)] empezando por la 0 (víspera del primer partido) y parando en la primera jornada sin cerrar.

    Una jornada está cerrada si todos sus partidos con fecha hasta hoy tienen resultado y ya ha pasado su último día de juego;
    un partido aplazado a una fecha futura no la bloquea (cuenta cuando se juegue)."""
    if wiki_df.empty:
        return []
    out = [(0, (wiki_df.fecha.min().date() - dt.timedelta(days=1)).isoformat())]
    for n, g in wiki_df.groupby("jornada", sort=True):
        jugados = g[g.jugado.astype(bool)]
        faltan = g[~g.jugado.astype(bool) & (g.fecha <= pd.Timestamp(hoy))]
        if jugados.empty or len(faltan):
            break
        fin = jugados.fecha.max().date()
        if fin >= hoy:
            break
        out.append((int(n), fin.isoformat()))
    return out


def foto(prod: dict, res: dict, jornada: int, fecha_corte: str, n_sims: int, semilla: int, previa: str | None) -> dict:
    """Documento JSON de una simulación. `previa`: fecha de corte de la foto anterior (para listar los partidos nuevos)."""
    from . import salida as S
    doc = S.documento(prod, res)
    clasif = S.clasificacion_actual(prod)
    clubes = prod["torneo"].clubes
    equipos = []
    for i, e in enumerate(doc["equipos"]):
        k = clubes.index(e["clave"])
        equipos.append({"equipo": e["clave"], "puesto": int(e["puesto_actual"]), "pj": int(e["partidos_jugados"]), "puntos": int(e["puntos_actuales"]),
                        "gf": int(clasif.loc[k, "gf"]), "gc": int(clasif.loc[k, "gc"]), "puntos_esperados": round(float(e["puntos_esperados"]), 3),
                        "posiciones": [round(float(v), 6) for v in e["posiciones"]], "p_top8": e["p_top8"], "p_playoff": e["p_playoff"],
                        "p_eliminado_liga": e["p_eliminado_liga"]})
    equipos.sort(key=lambda d: d["puesto"])
    wd = prod["wiki_df"]
    nuevos = wd[wd.jugado.astype(bool) & (wd.fecha <= pd.Timestamp(fecha_corte))]
    if previa is not None:
        nuevos = nuevos[nuevos.fecha > pd.Timestamp(previa)]
    pend = wd[~wd.jugado.astype(bool)]            # mismo orden que torneo.p_pend
    return {"version": VERSION, "temporada": C.TEMPORADA_BD, "jornada": jornada, "fecha_corte": fecha_corte,
            "calculado": dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds"),
            "n_simulaciones": int(n_sims), "semilla": int(semilla), "jugados": int(prod["meta"]["jugados"]),
            "pendientes": int(prod["meta"]["pendientes"]), "ultimo_resultado": prod["meta"]["ultimo_resultado"],
            "huella_entradas": prod["meta"]["huella_entradas"], "equipos": equipos,
            "partidos_desde_la_anterior": [{"fecha": str(r.fecha.date()), "jornada": int(r.jornada), "local": r.local, "visitante": r.visitante,
                                            "gl": int(r.gl), "gv": int(r.gv)} for r in nuevos.sort_values(["fecha", "local"]).itertuples()],
            "partidos_pendientes": [{"jornada": int(r.jornada), "fecha": str(r.fecha.date()), "local": r.local, "visitante": r.visitante,
                                     "p": [round(float(x), 6) for x in p]} for r, p in zip(pend.itertuples(), prod["torneo"].p_pend)]}


def guardar_pendientes(n_sims: int = C.N_SIMS, directorio: Path = DIR, hoy: dt.date | None = None, log=print,
                       limite_segundos: float | None = None, sin_red: bool = True) -> list[Path]:
    """Calcula y guarda las jornadas cerradas que aún no tienen foto. Nunca sobrescribe."""
    from . import produccion as P
    hoy = hoy or dt.date.today()
    inicio = time.time()
    directorio = Path(directorio)
    actual = P.construir(sin_red=sin_red)
    nuevas, previa = [], None
    for jornada, corte in cortes_cerrados(actual["wiki_df"], hoy):
        r = ruta(directorio, jornada)
        if not r.exists():
            if limite_segundos is not None and time.time() - inicio > limite_segundos:
                log("Tiempo agotado: quedan jornadas por guardar (se guardarán en la próxima ejecución).")
                break
            t0 = time.time()
            prod = P.construir(sin_red=True, hasta_fecha=corte)
            semilla = C.SEMILLA + 100 * jornada
            res = P.simular(prod, n_sims, semilla)
            doc = foto(prod, res, jornada, corte, n_sims, semilla, previa)
            directorio.mkdir(parents=True, exist_ok=True)
            with open(r, "x", encoding="utf-8", newline="\n") as f:
                json.dump(doc, f, ensure_ascii=False, indent=1, allow_nan=False)
                f.write("\n")
            nuevas.append(r)
            log(f"Jornada {jornada} (hasta el {corte}): guardada en {r.name} ({time.time() - t0:.0f} s)")
        previa = corte
    return nuevas


def cargar(directorio: Path = DIR) -> dict:
    """{jornada: doc} de todas las fotos guardadas."""
    out = {}
    directorio = Path(directorio)
    if directorio.exists():
        for p in sorted(directorio.glob("J*.json")):
            doc = json.loads(p.read_text(encoding="utf-8"))
            out[int(doc["jornada"])] = doc
    return out


def main(argv=None) -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="champions.jornadas", description="Guarda una simulación por jornada cerrada (no sobrescribe).")
    ap.add_argument("--sims", type=int, default=C.N_SIMS)
    ap.add_argument("--dir", type=Path, default=DIR)
    ap.add_argument("--max-minutos", type=float, default=None)
    a = ap.parse_args(argv)
    try:
        nuevas = guardar_pendientes(a.sims, a.dir, limite_segundos=None if a.max_minutos is None else 60 * a.max_minutos)
        print(f"{len(nuevas)} jornadas nuevas guardadas en {a.dir}.")
        return 0
    except Exception as e:  # noqa: BLE001 - mensaje claro en el log
        print(f"Error al guardar las simulaciones por jornada de la Champions: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
