"""Salida JSON para el dashboard (contrato de AGENTS.md, schema_version 1) y archivo lateral de metadatos."""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import numpy as np

from .config import JSON_SALIDA, META_SALIDA, NOMBRES, ZONAS


def _num(x, nd=6) -> float:
    x = float(x)
    if not np.isfinite(x):
        raise ValueError("Valor no finito en la salida del simulador.")
    return round(x, nd)


def division_json(liga, res) -> dict:
    t = liga.tabla_actual(np.random.default_rng(0))
    puesto = {e: k + 1 for k, e in enumerate(t["orden"])}
    P = res.posiciones()
    pe = res.puntos_esperados()
    equipos = []
    for i, e in enumerate(liga.equipos):
        fila = P[i] / P[i].sum()
        equipos.append({"equipo": e, "posiciones": [_num(v, 6) for v in fila],
                        "puntos_actuales": int(t["pts"][i]), "puntos_esperados": _num(pe[i], 3), "puesto_actual": int(puesto[i])})
    equipos.sort(key=lambda d: d["puesto_actual"])
    return {"codigo": liga.division, "nombre": NOMBRES[liga.division],
            "zonas": [{"id": z[0], "etiqueta": z[1], "desde": z[2], "hasta": z[3], "tipo": z[4]} for z in ZONAS[liga.division]],
            "equipos": equipos}


def jornadas(liga) -> tuple[int, int]:
    t = liga.tabla_actual()
    return int(t["pj"].min()), 2 * (liga.n - 1)


def escribir_json(divs: dict, n_sims: int, ruta: Path = JSON_SALIDA, modelo: str = "v4/v2") -> dict:
    """divs: {codigo: (liga, resultado)}. Conserva las divisiones ya presentes en el archivo que no se han simulado ahora."""
    previo = {}
    if ruta.exists():
        try:
            for d in json.loads(ruta.read_text(encoding="utf-8")).get("divisiones", []):
                previo[d["codigo"]] = d
        except (ValueError, KeyError):
            previo = {}
    for cod, (liga, res) in divs.items():
        previo[cod] = division_json(liga, res)
    ordenadas = [previo[c] for c in ("SP1", "SP2") if c in previo]
    jug = [jornadas(l)[0] for l, _ in divs.values()]
    tot = [jornadas(l)[1] for l, _ in divs.values()]
    doc = {"schema_version": 1, "generado": dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds"),
           "temporada": "2026/27", "modelo": modelo, "n_simulaciones": int(n_sims),
           "jornadas_jugadas": int(min(jug)), "jornadas_totales": int(max(tot)), "divisiones": ordenadas}
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(tmp, ruta)
    return doc


def escribir_meta(metas: dict, semilla: int, n_sims: int, extra: dict, ruta: Path = META_SALIDA) -> None:
    previo = {}
    if ruta.exists():
        try:
            previo = json.loads(ruta.read_text(encoding="utf-8")).get("divisiones", {})
        except ValueError:
            previo = {}
    previo.update(metas)
    doc = {"generado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "semilla": semilla,
           "n_simulaciones": n_sims, **extra, "divisiones": previo}
    tmp = ruta.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, ruta)
