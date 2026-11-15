"""Salida JSON propia del simulador de la Champions: outputs/simulacion_champions.json (schema_version 1).

Contrato (documentado también en docs/champions/contrato_json.md; NO es el contrato del dashboard de las ligas):
  schema_version        entero, siempre 1
  generado              texto ISO 8601
  temporada             "2026/27"
  modelo                texto
  n_simulaciones, semilla, huella_entradas
  fase_liga             {jornadas_jugadas, jornadas_totales (8), partidos_jugados, partidos_pendientes, ultimo_resultado}
  validacion            {estado: "validado" | "no validado" | "no ejecutada", aviso_potencia, texto, equipos_temporada}
  avisos                lista de textos
  supuestos             lista de textos
  fuentes               lista de {nombre, licencia, url}
  rondas                lista de claves de ronda ["top8","playoff","eliminado_liga","eliminado_playoff","octavos","cuartos","semifinales","final","campeon"]
  suma_por_ronda        {ronda: suma de probabilidades de los 36 equipos} (top8 = 8, octavos = 16, campeon = 1...)
  equipos[36]           clave, equipo (nombre completo), equipo_wikipedia, pais, bote, espanol (bool), elo, sin_liga (bool), incertidumbre ("mayor"|"normal"),
                        partidos_europeos, puntos_actuales, partidos_jugados, puesto_actual, puntos_esperados, puesto_medio,
                        posiciones (36 probabilidades 0-1, posiciones[0] = acabar 1.º; suma 1 ± 0,001),
                        p_top8, p_playoff, p_eliminado_liga, p_eliminado_playoff, p_octavos, p_cuartos, p_semifinales, p_final, p_campeon
Las probabilidades son fracciones 0-1 (no porcentajes) y números JSON finitos.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as C
from . import datos as D

RONDAS = ["top8", "playoff", "eliminado_liga", "eliminado_playoff", "octavos", "cuartos", "semifinales", "final", "campeon"]
ESPANOLES = {"ESP"}
ATRIBUCION = {"nombre": "Wikipedia (en inglés): «2026–27 UEFA Champions League league phase»", "licencia": "CC BY-SA 4.0",
              "url": "https://en.wikipedia.org/wiki/2026%E2%80%9327_UEFA_Champions_League_league_phase"}
FUENTES = [ATRIBUCION,
           {"nombre": "Football-Data.co.uk (ligas nacionales de Inglaterra, Alemania, Italia, Francia, Portugal, Países Bajos, Bélgica, Escocia, Turquía y Grecia)",
            "licencia": "uso personal con atribución", "url": "https://www.football-data.co.uk"},
           {"nombre": "Resultados europeos 1992/93-2025/26 y ligas de España (BD local: footballcsv y openfootball, CC0; Football-Data)",
            "licencia": "CC0 / Football-Data", "url": "data/bd/futbol.sqlite"}]


def _num(x, nd=6) -> float:
    x = float(x)
    if not np.isfinite(x):
        raise ValueError("Valor no finito en la salida del simulador de la Champions.")
    return round(x, nd)


def clasificacion_actual(prod: dict) -> pd.DataFrame:
    """Puntos, partidos, goles y puesto actual con los resultados ya jugados (criterios 1-5; empate residual por Elo)."""
    t = prod["torneo"]
    n = t.n
    filas = {i: dict(pj=0, pts=0, gf=0, gc=0, gfa=0, w=0, wa=0) for i in range(n)}
    for h, a, gl, gv in t.jugados:
        for eq, gf, gc, loc in ((h, gl, gv, True), (a, gv, gl, False)):
            d = filas[int(eq)]
            d["pj"] += 1
            d["gf"] += int(gf)
            d["gc"] += int(gc)
            d["gfa"] += 0 if loc else int(gf)
            if gf > gc:
                d["pts"] += 3
                d["w"] += 1
                d["wa"] += 0 if loc else 1
            elif gf == gc:
                d["pts"] += 1
    df = pd.DataFrame(filas).T
    df["dg"] = df.gf - df.gc
    df["elo"] = t.elo
    df = df.sort_values(["pts", "dg", "gf", "gfa", "w", "wa", "elo"], ascending=False)
    df["puesto"] = range(1, n + 1)
    return df.sort_index()


def validacion_estado() -> dict:
    if C.RESUMEN_VALIDACION.exists():
        try:
            r = json.loads(C.RESUMEN_VALIDACION.read_text(encoding="utf-8"))
            return {"estado": "no validado" if r.get("no_validado") else "validado", "aviso_potencia": True,
                    "texto": r.get("texto_estado", ""), "equipos_temporada": r.get("n_equipos_temporada")}
        except ValueError:
            pass
    return {"estado": "no ejecutada", "aviso_potencia": True, "texto": "La validación retrospectiva no se ha ejecutado todavía (python -m champions.validar).",
            "equipos_temporada": None}


def supuestos(prod: dict) -> list[str]:
    m = prod["meta"]
    return [
        "Elo europeo propio (K = 16, margen de goles, ventaja de local 55) con ligas nacionales y Champions; un único parámetro ajustado (ancla entre ligas = "
        f"{m['ancla']}) con 2009/10-2022/23 y confirmado en 2023/24-2025/26.",
        "p(1X2) a partir de la diferencia de Elo, calibrada con partidos de Champions; goles con Poisson y corrección Dixon-Coles (rho congelado del proyecto).",
        "La p de cada partido es fija durante la simulación (sin rachas, lesiones ni actualización del Elo dentro de la simulación).",
        "Fase de liga: partidos jugados fijos y pendientes simulados. Desempates: diferencia de goles, goles a favor, goles a favor fuera, victorias, victorias fuera; "
        "el resto (rivales, disciplina, coeficiente) no es simulable y se resuelve al azar.",
        "Play-off y eliminatorias a doble partido: suma de goles, sin gol de visitante, prórroga con las tasas de la vuelta divididas entre 3, penaltis 52/48 para el club de mayor Elo. "
        "Final a partido único en campo neutral.",
        "Cuadro de octavos, cuartos y semifinales reconstruido de forma empírica con 2024/25 y 2025/26 (no se ha podido leer el Anexo B del reglamento); "
        "el emparejamiento dentro de cada bloque se sortea y la vuelta en casa de cuartos y semifinales también. No se modelan restricciones por asociación en los sorteos.",
        "Calendario y resultados de 2026/27 tomados de Wikipedia; la lista de 36 equipos es la de Wikipedia, provisional hasta la admisión final de UEFA.",
        "No hay cuotas de Champions (Football-Data no las da): los equipos españoles usan el mismo Elo europeo, sin v4.",
    ]


def avisos(prod: dict, res: dict) -> list[str]:
    m = prod["meta"]
    av = []
    sl = [e for e in m["equipos"] if e["sin_liga"]]
    if sl:
        av.append("Incertidumbre mayor en los clubes sin liga en Football-Data (" + ", ".join(D.nombre_club(e["clave"]) for e in sl) +
                  "): su Elo parte 60 puntos por debajo de la media de las ligas y solo se corrige con partidos europeos.")
    if m.get("ultimo_resultado"):
        dias = (pd.Timestamp.now().normalize() - pd.Timestamp(m["ultimo_resultado"])).days
        if dias > 14:
            av.append(f"El último resultado de la fase de liga es del {m['ultimo_resultado']} (hace {dias} días): actualiza la página de Wikipedia/cachés.")
    if m["wikipedia"].get("origen") == "caché":
        av.append(f"Calendario y resultados de la caché de Wikipedia del {m['wikipedia'].get('fecha_descarga')} (sin petición de red).")
    v = validacion_estado()
    if v["estado"] != "validado":
        av.append("Simulador " + v["estado"].upper() + ": " + v["texto"])
    av.append("Validación con solo dos temporadas (72 equipos-temporada): potencia estadística muy baja.")
    if m["error_max_calibracion_lambda"] > 1e-6:
        av.append(f"La calibración de las tasas Poisson no reproduce algún p(1X2) (error máx. {m['error_max_calibracion_lambda']:.2e}).")
    return av


def filas_equipos(prod: dict, res: dict) -> list[dict]:
    m = prod["meta"]
    cl = clasificacion_actual(prod)
    pos = res["posiciones"]
    puesto_medio = (pos * np.arange(1, 37)).sum(1)
    out = []
    for i, e in enumerate(m["equipos"]):
        d = {"clave": e["clave"], "equipo": D.nombre_club(e["clave"]), "equipo_wikipedia": e["nombre_wikipedia"], "pais": e["pais"], "bote": e["bote"],
             "espanol": e["pais"] in ESPANOLES, "elo": _num(e["elo"], 1), "sin_liga": bool(e["sin_liga"]),
             "incertidumbre": "mayor" if e["sin_liga"] else "normal", "partidos_europeos": int(e["partidos_europeos"]),
             "puntos_actuales": int(cl.pts[i]), "partidos_jugados": int(cl.pj[i]), "puesto_actual": int(cl.puesto[i]),
             "puntos_esperados": _num(res["puntos_esperados"][i], 3), "puesto_medio": _num(puesto_medio[i], 3),
             "posiciones": [_num(v, 6) for v in pos[i]],
             "p_top8": _num(pos[i, :8].sum()), "p_playoff": _num(pos[i, 8:24].sum()), "p_eliminado_liga": _num(pos[i, 24:].sum()),
             "p_eliminado_playoff": _num(res["elim_playoff"][i]), "p_octavos": _num(res["octavos"][i]), "p_cuartos": _num(res["cuartos"][i]),
             "p_semifinales": _num(res["semis"][i]), "p_final": _num(res["final"][i]), "p_campeon": _num(res["campeon"][i])}
        out.append(d)
    return out


def documento(prod: dict, res: dict, ahora: dt.datetime | None = None) -> dict:
    m = prod["meta"]
    eq = filas_equipos(prod, res)
    suma = {r: _num(sum(e["p_" + r] for e in eq), 4) for r in RONDAS}
    return {
        "schema_version": 1, "generado": (ahora or dt.datetime.now(dt.timezone.utc).astimezone()).isoformat(timespec="seconds"), "temporada": "2026/27",
        "modelo": "Elo europeo propio + Poisson/Dixon-Coles", "n_simulaciones": int(res["n_sims"]), "semilla": int(res["semilla"]), "huella_entradas": m["huella_entradas"],
        "fase_liga": {"jornadas_jugadas": int(m["jornadas_jugadas"]), "jornadas_totales": 8, "partidos_jugados": int(m["jugados"]),
                      "partidos_pendientes": int(m["pendientes"]), "ultimo_resultado": m["ultimo_resultado"]},
        "validacion": validacion_estado(), "avisos": avisos(prod, res), "supuestos": supuestos(prod), "fuentes": FUENTES,
        "empates_residuales": {"simulaciones_con_empate_sin_resolver": int(res["sims_con_empate"]),
                               "entre_8_y_9": int(res["empates_frontera_8_9"]), "entre_24_y_25": int(res["empates_frontera_24_25"])},
        "rondas": RONDAS, "suma_por_ronda": suma, "equipos": sorted(eq, key=lambda e: e["puesto_medio"])}


def validar_documento(doc: dict) -> list[str]:
    """Comprobaciones del contrato; devuelve lista de errores (vacía = correcto)."""
    err = []
    if doc.get("schema_version") != 1:
        err.append("schema_version distinto de 1")
    eq = doc.get("equipos", [])
    if len(eq) != 36:
        err.append(f"hay {len(eq)} equipos, no 36")
    esperadas = {"top8": 8, "playoff": 16, "eliminado_liga": 12, "octavos": 16, "cuartos": 8, "semifinales": 4, "final": 2, "campeon": 1}
    for r, v in esperadas.items():
        s = sum(e["p_" + r] for e in eq)
        if abs(s - v) > 0.02:
            err.append(f"la suma de p_{r} es {s:.4f}, no {v}")
    for e in eq:
        if len(e["posiciones"]) != 36 or abs(sum(e["posiciones"]) - 1) > 0.002:
            err.append(f"{e['clave']}: posiciones mal formadas")
        for k, v in e.items():
            if k.startswith("p_") and not (0 <= v <= 1):
                err.append(f"{e['clave']}: {k} fuera de [0, 1]")
    return err


def escribir_json(doc: dict, ruta: Path = C.JSON_SALIDA) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(tmp, ruta)
    return ruta
