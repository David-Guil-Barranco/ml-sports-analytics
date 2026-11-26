"""Instantáneas de las predicciones de la Champions: una por jornada de la fase de liga, para puntuarlas al final.

    PYTHONPATH=src python -m champions.instantaneas      (después de actualizar_todo.py; no descarga nada)

Escribe data/champions/predicciones_2026_27/jornada_N.json cuando la jornada N está completa. Un archivo existente
NUNCA se sobrescribe. Lo ejecuta la tarea diaria de GitHub Actions, que es la única que debe escribir ahí.
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys

import numpy as np
import pandas as pd

from . import config as C

DIR = C.DIR_DATOS / "predicciones_2026_27"
SIMS = 50_000
LOTES_PUNTOS, SIMS_LOTE = 20, 50_000     # 1.000.000 de fases de liga: los totales raros (18 puntos) necesitan muestra
MAX_PUNTOS = 24


def jornada_a_guardar(wiki_df: pd.DataFrame, hoy: dt.date) -> tuple[int | None, str]:
    """(N, "") si la jornada N está completa a fecha `hoy`; (None, motivo) si no.

    N es la última jornada con algún resultado. Está incompleta mientras falte un resultado de N (o anterior) con
    fecha hasta hoy; un partido aplazado a una fecha futura no la bloquea.
    """
    jugados = wiki_df[wiki_df.jugado]
    if jugados.empty:
        return None, "todavía no hay partidos jugados"
    n = int(jugados.jornada.max())
    faltan = wiki_df[~wiki_df.jugado & (wiki_df.jornada <= n) & (wiki_df.fecha <= pd.Timestamp(hoy))]
    if len(faltan):
        return None, f"jornada {n} incompleta: faltan {len(faltan)} resultados"
    return n, ""


def por_puntos(t, semilla: int = C.SEMILLA, lotes: int = LOTES_PUNTOS, lote: int = SIMS_LOTE) -> dict:
    """Para cada total de puntos al final de la liga: en cuántas simulaciones se da y en cuántas de ellas se acaba
    entre los 24 y los 8 primeros (por equipo y para cualquiera), y con cuántos puntos queda el 24.º y el 8.º.
    Se guardan recuentos: P(top 24 | puntos) = en_top24 / casos."""
    from . import torneo as TO
    rng = np.random.default_rng(semilla)
    n, m = t.n, MAX_PUNTOS + 1
    cnt = np.zeros((3, n, m), np.int64)                 # casos, en top 24, en top 8
    corte = {24: np.zeros(m, np.int64), 8: np.zeros(m, np.int64)}
    for _ in range(lotes):
        r = TO.simular_liga(t, lote, rng)
        orden, pts = r["orden"], r["puntos"].astype(int)
        puesto = np.empty_like(orden)
        np.put_along_axis(puesto, orden, np.broadcast_to(np.arange(n), orden.shape), axis=1)
        idx = (np.arange(n) * m + pts).ravel()
        for k, filtro in enumerate((slice(None), (puesto < 24).ravel(), (puesto < 8).ravel())):
            cnt[k] += np.bincount(idx[filtro], minlength=n * m).reshape(n, m)
        ordenados = np.take_along_axis(pts, orden, axis=1)
        for puestos, c in corte.items():
            c += np.bincount(ordenados[:, min(puestos, n) - 1], minlength=m)

    def filas(c):
        return [{"puntos": p, "casos": int(c[0, p]), "en_top24": int(c[1, p]), "en_top8": int(c[2, p])}
                for p in range(m) if c[0, p]]

    total = lotes * lote
    return {"n_simulaciones": total, "semilla": semilla, "global": filas(cnt.sum(axis=1)),
            "equipos": {clave: filas(cnt[:, i]) for i, clave in enumerate(t.clubes)},
            **{f"corte_{k}": {str(p): int(c[p]) / total for p in range(m) if c[p]} for k, c in corte.items()}}


def commit_actual() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=C.ROOT, capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def documento(prod: dict, res: dict, n: int) -> dict:
    """El JSON del simulador más la p(1X2) de cada partido pendiente y la diferencia de goles esperada."""
    from . import salida as S
    doc = S.documento(prod, res)
    clubes = prod["torneo"].clubes
    for e in doc["equipos"]:
        e["dg_esperada"] = round(float(res["dg_esperada"][clubes.index(e["clave"])]), 4)
    pendientes = prod["wiki_df"][~prod["wiki_df"].jugado]     # mismo orden que torneo.p_pend
    doc["partidos_pendientes"] = [
        {"jornada": int(r.jornada), "fecha": str(r.fecha.date()), "local": r.local, "visitante": r.visitante,
         "p": [round(float(x), 6) for x in p]}
        for r, p in zip(pendientes.itertuples(), prod["torneo"].p_pend)]
    doc["por_puntos"] = por_puntos(prod["torneo"])
    doc["instantanea"] = {"jornada": n, "commit": commit_actual()}
    return doc


def main() -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    try:
        from . import produccion as P
        prod = P.construir(sin_red=True)
        n, motivo = jornada_a_guardar(prod["wiki_df"], dt.date.today())
        if n is None:
            print(f"Sin instantánea: {motivo}.")
            return 0
        ruta = DIR / f"jornada_{n}.json"
        if ruta.exists():
            print(f"La jornada {n} ya estaba guardada: {ruta.name}.")
            return 0
        doc = documento(prod, P.simular(prod, SIMS, C.SEMILLA), n)
        DIR.mkdir(parents=True, exist_ok=True)
        with open(ruta, "x", encoding="utf-8", newline="\n") as f:
            json.dump(doc, f, ensure_ascii=False, indent=1, allow_nan=False)
            f.write("\n")
        print(f"Guardada la jornada {n}: {ruta}")
        return 0
    except Exception as e:  # noqa: BLE001 - mensaje claro en el log de la tarea
        print(f"Error al guardar las predicciones de la Champions: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
