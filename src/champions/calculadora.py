"""Calculadora de la fase de liga de la Champions: hoja del Excel y comparación de probabilidades con resultados supuestos.

Se lanza junto con la de las ligas (`python -m simulador.calculadora` o calculadora.cmd). No guarda nada como real.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import config as C

C.preparar_rutas()
from simulador import calculadora as SC  # noqa: E402

from . import datos as D  # noqa: E402

HOJA = "Calculadora"
EXCEL = C.EXCEL_SALIDA
ZONAS = [("Octavos directos (1º-8º)", 1, 8, "1B5E20"), ("Play-off (9º-24º)", 9, 24, "90A4AE"), ("Eliminado (25º-36º)", 25, 36, "C62828")]


def tabla_actual(wiki_df, clubes: list) -> list[dict]:
    """Fase de liga con lo jugado: puntos, diferencia de goles, goles a favor, goles fuera, victorias y victorias fuera."""
    t = {c: {"club": c, "pts": 0, "pj": 0, "gf": 0, "gc": 0, "gfa": 0, "w": 0, "wa": 0} for c in clubes}
    for r in wiki_df[wiki_df.jugado.astype(bool)].itertuples():
        for club, gf, gc, fuera in ((r.local, int(r.gl), int(r.gv), False), (r.visitante, int(r.gv), int(r.gl), True)):
            x = t[club]
            x["pj"] += 1
            x["gf"] += gf
            x["gc"] += gc
            x["gfa"] += gf if fuera else 0
            x["pts"] += 3 if gf > gc else int(gf == gc)
            x["w"] += int(gf > gc)
            x["wa"] += int(fuera and gf > gc)
    return sorted(t.values(), key=lambda x: (-x["pts"], -(x["gf"] - x["gc"]), -x["gf"], -x["gfa"], -x["w"], -x["wa"], D.nombre_club(x["club"])))


def hoja(wb, prod: dict) -> None:
    df = prod["wiki_df"]
    pen = df[~df.jugado.astype(bool)].sort_values(["jornada", "fecha"])
    partidos = [(int(r.jornada), r.fecha.date(), r.local, r.visitante, D.nombre_club(r.local), D.nombre_club(r.visitante)) for r in pen.itertuples()]
    tabla = [(D.nombre_club(x["club"]), x["pts"], x["pj"], x["gf"], x["gc"]) for x in tabla_actual(df, prod["torneo"].clubes)]
    SC.hoja_generica(wb, HOJA, "Calculadora de la fase de liga: ¿y si…?", partidos, tabla, ZONAS,
                     "Desempate aproximado: puntos, diferencia de goles y goles a favor.")


def leer(ruta: Path = EXCEL) -> list:
    return SC.leer_supuestos(ruta, {"CL": HOJA}).get("CL", [])


def comparar(supuestos: list, n_sims: int) -> dict:
    """Lo que necesita simulador.calculadora.escribir para la hoja «Champions»."""
    from . import produccion as P
    base = P.construir(sin_red=True)
    sup = P.construir(sin_red=True, supuestos=supuestos)
    rb, rs = P.simular(base, n_sims, C.SEMILLA), P.simular(sup, n_sims, C.SEMILLA)
    for local, visit, gl, gv in supuestos:
        print(f"Champions: {D.nombre_club(local)} {gl}-{gv} {D.nombre_club(visit)}")
    avisos = [f"{D.nombre_club(a)} - {D.nombre_club(b)} ya no está pendiente; no se aplica tu supuesto." for a, b in sup["ignorados"]]
    clubes = sup["torneo"].clubes
    antes = {x["club"]: k for k, x in enumerate(tabla_actual(base["wiki_df"], clubes), 1)}
    idx_b = {c: i for i, c in enumerate(base["torneo"].clubes)}
    idx_s = {c: i for i, c in enumerate(clubes)}
    filas = [(D.nombre_club(x["club"]), antes[x["club"]], x["pts"], x["pj"], x["gf"] - x["gc"], idx_b[x["club"]], idx_s[x["club"]])
             for x in tabla_actual(sup["wiki_df"], clubes)]

    def medida(etq, clave_b, clave_s=None, malo=False):
        return (etq, clave_b, clave_s, SC.PCT_OCULTA, '+0%;-0%;""', 0.01, malo)
    medidas = [("Puntos al final", rb["puntos_esperados"], rs["puntos_esperados"], "0", '+0.0;-0.0;""', 0.5, False),
               medida("Top 8", rb["posiciones"][:, :8].sum(1), rs["posiciones"][:, :8].sum(1)),
               medida("Pasa de fase (top 24)", rb["posiciones"][:, :24].sum(1), rs["posiciones"][:, :24].sum(1)),
               medida("Cuartos", rb["cuartos"], rs["cuartos"]), medida("Campeón", rb["campeon"], rs["campeon"])]
    return {"hoja": lambda wb: SC.hoja_resultado(wb, "Champions", "Champions: fase de liga con tus resultados", filas, medidas, ZONAS, bool(avisos)),
            "supuestos": [(D.nombre_club(a), f"{c} - {d}", D.nombre_club(b)) for a, b, c, d in supuestos], "avisos": avisos}
