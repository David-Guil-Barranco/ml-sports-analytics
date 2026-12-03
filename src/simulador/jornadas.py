"""Una simulación guardada por jornada (para ver en el Excel cómo estaba todo tras cada jornada y qué cambió).

    PYTHONPATH=src python -m simulador.jornadas [--sims 10000] [--dir RUTA] [--division SP1|SP2]

Cada foto es la situación al final del día en que termina la jornada N: solo los resultados con fecha <= ese día, las p
de los pendientes con el modelo v2 de entonces y solo las cuotas capturadas antes (produccion.construir con hasta_fecha).
Así se pueden reconstruir las jornadas ya jugadas con el mismo método que las nuevas. La jornada 0 es el inicio de la
temporada (sin ningún partido jugado).

Fin de una jornada: la fecha del último partido jugado de su bloque, donde el bloque son los partidos con fecha a no más
de VENTANA días de la mediana de la jornada (los aplazados quedan fuera y cuentan cuando se juegan). Una jornada está
cerrada cuando todos los partidos de su bloque tienen resultado y su último día ya ha pasado; un partido del bloque sin
resultado cuya fecha de calendario pasó hace más de MARGEN_APLAZADO días se da por aplazado.

Escribe data/simulador/jornadas_2026_27/{SP1,SP2}_JNN.json; nunca sobrescribe. En el repositorio solo lo escribe la tarea
diaria de GitHub (simulador --guardar-jornadas); en local se usa --dir para pruebas.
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

from . import datos, produccion
from .config import N_SIMS, ROOT, SEMILLA, TEMPORADA_BD

DIR = ROOT / "data/simulador/jornadas_2026_27"
VENTANA = 4          # días alrededor de la mediana de la jornada
MARGEN_APLAZADO = 3  # días
VERSION = 1


def ruta(directorio: Path, division: str, jornada: int) -> Path:
    return Path(directorio) / f"{division}_J{jornada:02d}.json"


def semilla(division: str, jornada: int) -> int:
    return SEMILLA + 100 * jornada + (0 if division == "SP1" else 1)


# ------------------------------------------------------------------ calendario de jornadas
def calendario_jornadas(cal: pd.DataFrame, jug: pd.DataFrame, hoy: dt.date) -> list[dict]:
    """cal: jornada, fecha, local_id, visitante_id (calendario completo). jug: fecha, local_id, visitante_id (jugados).

    Devuelve, por jornada en orden: {"jornada", "fecha_corte" (AAAA-MM-DD o None), "cerrada", "aplazados"}.
    """
    real = {(a, b): f for a, b, f in zip(jug.local_id, jug.visitante_id, jug.fecha)}
    c = cal.copy()
    c["fecha_real"] = [real.get((a, b)) for a, b in zip(c.local_id, c.visitante_id)]
    c["f"] = pd.to_datetime(c.fecha_real.fillna(c.fecha), errors="coerce")
    salida = []
    for n, g in c.groupby("jornada", sort=True):
        med = g.f.median()
        bloque = g[g.f <= med + pd.Timedelta(days=VENTANA)]
        # sin resultado y con la fecha del calendario pasada hace más de MARGEN_APLAZADO días: aplazado (el calendario de
        # la fuente no siempre se corrige); cuenta cuando se juegue
        aplazado = bloque.fecha_real.isna() & (bloque.f < pd.Timestamp(hoy) - pd.Timedelta(days=MARGEN_APLAZADO))
        bloque = bloque[~aplazado]
        jugados = bloque.fecha_real.notna()
        fin = str(max(bloque.fecha_real[jugados])) if jugados.any() else None
        cerrada = bool(jugados.all()) and fin is not None and dt.date.fromisoformat(fin) < hoy
        apl = g[~g.index.isin(bloque.index)]
        salida.append({"jornada": int(n), "fecha_corte": fin, "cerrada": cerrada,
                       "aplazados": [f"{a}-{b}" for a, b in zip(apl.local_id, apl.visitante_id)]})
    return salida


def cortes_cerrados(con, division: str, hoy: dt.date) -> list[tuple[int, str]]:
    """[(jornada, fecha_corte)] empezando por la 0 (víspera del primer partido) y parando en la primera jornada sin cerrar."""
    cal = datos.calendario_total(con, division, TEMPORADA_BD)
    jug = datos.jugados(con, division, TEMPORADA_BD)
    if cal.empty:
        return []
    primero = pd.to_datetime(pd.concat([cal.fecha, jug.fecha])).min().date()
    out = [(0, (primero - dt.timedelta(days=1)).isoformat())]
    for j in calendario_jornadas(cal, jug, hoy):
        if not j["cerrada"]:
            break
        out.append((j["jornada"], j["fecha_corte"]))
    return out


# ------------------------------------------------------------------ foto de una simulación
def foto(liga, res, division: str, jornada: int | None, fecha_corte: str | None, meta: dict, n_sims: int, seed: int,
         partidos: pd.DataFrame | None) -> dict:
    """Documento JSON de una simulación. `partidos`: los jugados desde la foto anterior (fecha, jornada, local, visitante, gl, gv)."""
    t = liga.tabla_actual(np.random.default_rng(0))
    puesto = {e: k + 1 for k, e in enumerate(t["orden"])}
    P = res.posiciones()
    pe = res.puntos_esperados()
    ppo = res.p_ascenso_playoff()
    equipos = []
    for i, e in enumerate(liga.equipos):
        fila = P[i] / P[i].sum()
        d = {"equipo": e, "puesto": int(puesto[i]), "pj": int(t["pj"][i]), "puntos": int(t["pts"][i]),
             "gf": int(t["gf"][i]), "gc": int(t["gc"][i]), "puntos_esperados": round(float(pe[i]), 3),
             "posiciones": [round(float(v), 6) for v in fila]}
        if ppo is not None:
            d["p_ascenso_playoff"] = round(float(ppo[i]), 6)
        equipos.append(d)
    equipos.sort(key=lambda d: d["puesto"])
    lista = []
    if partidos is not None and len(partidos):
        for r in partidos.sort_values(["fecha", "local_id"]).itertuples(index=False):
            lista.append({"fecha": str(r.fecha), "jornada": None if pd.isna(r.jornada) else int(r.jornada),
                          "local": r.local_id, "visitante": r.visitante_id, "gl": int(r.gl), "gv": int(r.gv)})
    return {"version": VERSION, "division": division, "temporada": TEMPORADA_BD, "jornada": jornada, "fecha_corte": fecha_corte,
            "calculado": dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds"),
            "n_simulaciones": int(n_sims), "semilla": int(seed), "modelo": "v4/v2",
            "fuentes_p": meta.get("fuentes_p", {}), "jugados": meta.get("jugados"), "pendientes": meta.get("pendientes"),
            "ultimo_resultado": meta.get("ultimo_resultado"), "huella_entradas": meta.get("huella_entradas"),
            "equipos": equipos, "partidos_desde_la_anterior": lista}


def partidos_entre(con, division: str, desde: str | None, hasta: str | None) -> pd.DataFrame:
    """Jugados con desde < fecha <= hasta (None = sin límite), con la jornada del calendario."""
    jug = datos.jugados(con, division, TEMPORADA_BD, hasta)
    if desde is not None:
        jug = jug[jug.fecha > desde]
    cal = datos.calendario_total(con, division, TEMPORADA_BD)
    jor = {(a, b): j for a, b, j in zip(cal.local_id, cal.visitante_id, cal.jornada)}
    return jug.assign(jornada=[jor.get((a, b)) for a, b in zip(jug.local_id, jug.visitante_id)])


def calcular(con, division: str, jornada: int, fecha_corte: str, fecha_anterior: str | None, n_sims: int) -> dict:
    liga, meta = produccion.construir(con, division, hasta_fecha=fecha_corte)
    seed = semilla(division, jornada)
    res = liga.simular(n_sims, seed)
    return foto(liga, res, division, jornada, fecha_corte, meta, n_sims, seed, partidos_entre(con, division, fecha_anterior, fecha_corte))


def guardar_pendientes(con, divisiones, n_sims: int = N_SIMS, directorio: Path = DIR, hoy: dt.date | None = None,
                       log=print, limite_segundos: float | None = None) -> list[Path]:
    """Calcula y guarda las jornadas cerradas que aún no tienen foto. Nunca sobrescribe. Con `limite_segundos` deja de empezar
    jornadas nuevas al pasar ese tiempo (las que falten se guardan en la siguiente ejecución)."""
    hoy = hoy or dt.date.today()
    inicio = time.time()
    directorio = Path(directorio)
    nuevas = []
    for d in divisiones:
        anterior = None
        for jornada, corte in cortes_cerrados(con, d, hoy):
            r = ruta(directorio, d, jornada)
            if not r.exists():
                if limite_segundos is not None and time.time() - inicio > limite_segundos:
                    log(f"Tiempo agotado: quedan jornadas de {d} por guardar (se guardarán en la próxima ejecución).")
                    return nuevas
                t0 = time.time()
                doc = calcular(con, d, jornada, corte, anterior, n_sims)
                directorio.mkdir(parents=True, exist_ok=True)
                with open(r, "x", encoding="utf-8", newline="\n") as f:
                    json.dump(doc, f, ensure_ascii=False, indent=1, allow_nan=False)
                    f.write("\n")
                nuevas.append(r)
                log(f"{d} jornada {jornada} (hasta el {corte}): guardada en {r.name} ({time.time() - t0:.0f} s)")
            anterior = corte
    return nuevas


def cargar(directorio: Path = DIR) -> dict:
    """{(division, jornada): doc} de todas las fotos guardadas."""
    out = {}
    directorio = Path(directorio)
    if directorio.exists():
        for p in sorted(directorio.glob("SP*_J*.json")):
            doc = json.loads(p.read_text(encoding="utf-8"))
            out[(doc["division"], int(doc["jornada"]))] = doc
    return out


def main(argv=None) -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="simulador.jornadas", description="Guarda una simulación por jornada cerrada (no sobrescribe).")
    ap.add_argument("--sims", type=int, default=N_SIMS)
    ap.add_argument("--dir", type=Path, default=DIR)
    ap.add_argument("--division", choices=("SP1", "SP2", "todas"), default="todas")
    ap.add_argument("--max-minutos", type=float, default=None)
    a = ap.parse_args(argv)
    try:
        con = datos.conectar()
        divs = ["SP1", "SP2"] if a.division == "todas" else [a.division]
        nuevas = guardar_pendientes(con, divs, a.sims, a.dir, limite_segundos=None if a.max_minutos is None else 60 * a.max_minutos)
        print(f"{len(nuevas)} jornadas nuevas guardadas en {a.dir}.")
        return 0
    except Exception as e:  # noqa: BLE001 - mensaje claro en el log
        print(f"Error al guardar las simulaciones por jornada: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
