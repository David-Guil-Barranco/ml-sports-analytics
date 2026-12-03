"""Datos del Excel por jornada: lista de situaciones (hoy y tras cada jornada guardada) y cambios entre una y la anterior.

Solo cálculo sobre las fotos de simulador/jornadas.py (y la de hoy); el formato está en excel.py.
"""
from __future__ import annotations

import datetime as dt

import numpy as np

UMBRAL_PP = 0.03      # cambio mínimo de probabilidad para aparecer en «Cambios» (3 puntos porcentuales)
UMBRAL_PUNTOS = 1.0   # cambio mínimo de puntos esperados
TOP = 5               # equipos que suben y que bajan por bloque
TOP_DESTACADOS = 3

# Zonas del Excel (id, etiqueta, desde, hasta, tipo). Primera separa la Champions (1º-4º) del resto de Europa (5º-7º);
# el JSON del dashboard sigue con las zonas de config.ZONAS. "ascenso_playoff" y "ascenso_total" no son rangos de puestos.
ZONAS_EXCEL = {
    "SP1": [("titulo", "Título", 1, 1, "bueno"), ("champions", "Champions (1º-4º)", 1, 4, "bueno"),
            ("europa_resto", "Europa League / Conference (5º-7º)", 5, 7, "bueno"), ("descenso", "Descenso (18º-20º)", 18, 20, "malo")],
    "SP2": [("ascenso", "Ascenso directo (1º-2º)", 1, 2, "bueno"), ("playoff", "Playoff (3º-6º)", 3, 6, "neutro"),
            ("ascenso_playoff", "Ascenso vía playoff", None, None, "bueno"),
            ("ascenso_total", "Ascenso total (directo + playoff)", None, None, "bueno"), ("descenso", "Descenso (19º-22º)", 19, 22, "malo")],
}
ZONAS_CAMBIOS = {"SP1": ["titulo", "champions", "europa_resto", "descenso"], "SP2": ["ascenso", "playoff", "ascenso_total", "descenso"]}


def _fmt_fecha(iso: str | None) -> str:
    return dt.date.fromisoformat(iso[:10]).strftime("%d/%m/%Y") if iso else "?"


def prob_zona(eq: dict, zona: tuple) -> float:
    zid, _, a, b, _ = zona
    pos = eq["posiciones"]
    if zid == "ascenso_playoff":
        return float(eq.get("p_ascenso_playoff", 0.0))
    if zid == "ascenso_total":
        return float(sum(pos[0:2]) + eq.get("p_ascenso_playoff", 0.0))
    return float(sum(pos[a - 1:b]))


def puesto_medio(eq: dict) -> float:
    return float(np.dot(eq["posiciones"], np.arange(1, len(eq["posiciones"]) + 1)))


def vistas(cod: str, fotos: dict, hoy: dict | None, fecha_hoy: dt.date) -> list[dict]:
    """Situaciones de una división, de la más reciente a la más antigua: [{"etiqueta", "descripcion", "doc", "jornada"}].

    fotos: {jornada: doc} guardadas; hoy: doc de la simulación de hoy (o None).
    """
    out = []
    if hoy is not None:
        out.append({"etiqueta": f"Hoy ({fecha_hoy:%d/%m/%Y})", "jornada": None, "doc": hoy,
                    "descripcion": f"Simulación de hoy: resultados hasta el {_fmt_fecha(hoy.get('ultimo_resultado'))}."})
    for j in sorted(fotos, reverse=True):
        d = fotos[j]
        if j == 0:
            etq, desc = "Inicio de temporada", "Antes del primer partido de la temporada."
        else:
            etq = f"Tras la jornada {j} ({_fmt_fecha(d['fecha_corte'])})"
            desc = f"Situación al final del {_fmt_fecha(d['fecha_corte'])}, último día de la jornada {j}."
        fuentes = ", ".join(f"{k} {v}" for k, v in (d.get("fuentes_p") or {}).items()) or "ninguno pendiente"
        n = f"{d.get('n_simulaciones', 0):,}".replace(",", ".")
        desc += (f" Calculada el {_fmt_fecha(d.get('calculado'))} con los resultados y las cuotas disponibles hasta esa fecha"
                 f" ({n} simulaciones; p de los partidos pendientes: {fuentes}).")
        out.append({"etiqueta": etq, "jornada": j, "doc": d, "descripcion": desc})
    return out


def _resultados(equipo: str, partidos: list[dict], nombre) -> str:
    textos = []
    for p in partidos:
        if equipo not in (p["local"], p["visitante"]):
            continue
        casa = p["local"] == equipo
        gp, gc = (p["gl"], p["gv"]) if casa else (p["gv"], p["gl"])
        rival = nombre(p["visitante"] if casa else p["local"])
        res = "Victoria" if gp > gc else ("Derrota" if gp < gc else "Empate")
        textos.append(f"{res} {gp}-{gc} ante {rival} ({'casa' if casa else 'fuera'})")
    return "; ".join(textos) or "Sin partido"


def _fmt_pct(x: float) -> str:
    return f"{100 * x:.1f} %".replace(".", ",")


def cambios(antes: dict, despues: dict, cod: str, nombre=str, umbral: float = UMBRAL_PP, umbral_pts: float = UMBRAL_PUNTOS,
            top: int = TOP) -> dict:
    """Cambios de `antes` a `despues` (dos fotos de la misma división).

    Devuelve {"bloques": [{"titulo", "unidad", "subidas": [...], "bajadas": [...]}], "destacados": [...]}; cada fila es un dict
    con equipo, antes, despues, cambio (en pp o puntos), puesto_antes, puesto_despues, puntos_antes, puntos_despues, resultados.
    """
    a = {e["equipo"]: e for e in antes["equipos"]}
    d = {e["equipo"]: e for e in despues["equipos"]}
    comunes = [e for e in d if e in a]
    partidos = despues.get("partidos_desde_la_anterior") or []
    zonas = {z[0]: z for z in ZONAS_EXCEL[cod]}

    def fila(e, va, vd, cambio, txt_a, txt_d):
        return {"equipo": nombre(e), "antes": txt_a, "despues": txt_d, "cambio": round(cambio, 1), "valor": vd,
                "puesto_antes": a[e]["puesto"], "puesto_despues": d[e]["puesto"], "puntos_antes": a[e]["puntos"],
                "puntos_despues": d[e]["puntos"], "resultados": _resultados(e, partidos, nombre)}

    bloques, todos = [], []
    for zid in ZONAS_CAMBIOS[cod]:
        z = zonas[zid]
        filas = []
        for e in comunes:
            va, vd = prob_zona(a[e], z), prob_zona(d[e], z)
            if abs(vd - va) >= umbral - 1e-12:
                filas.append(fila(e, va, vd, 100 * (vd - va), _fmt_pct(va), _fmt_pct(vd)))
        sub = sorted([f for f in filas if f["cambio"] > 0], key=lambda f: -f["cambio"])
        baj = sorted([f for f in filas if f["cambio"] < 0], key=lambda f: f["cambio"])
        bloques.append({"titulo": z[1], "unidad": "pp", "subidas": sub[:top], "bajadas": baj[:top]})
        todos += [dict(f, zona=z[1]) for f in filas]
    filas = []
    for e in comunes:
        va, vd = a[e]["puntos_esperados"], d[e]["puntos_esperados"]
        if abs(vd - va) >= umbral_pts - 1e-12:
            filas.append(fila(e, va, vd, vd - va, f"{va:.1f}".replace(".", ","), f"{vd:.1f}".replace(".", ",")))
    bloques.append({"titulo": "Puntos esperados al final", "unidad": "puntos",
                    "subidas": sorted([f for f in filas if f["cambio"] > 0], key=lambda f: -f["cambio"])[:top],
                    "bajadas": sorted([f for f in filas if f["cambio"] < 0], key=lambda f: f["cambio"])[:top]})
    destacados, vistos = [], set()
    for f in sorted(todos, key=lambda f: -abs(f["cambio"])):      # un solo cambio por equipo (el mayor)
        if f["equipo"] not in vistos and len(destacados) < TOP_DESTACADOS:
            destacados.append(f)
            vistos.add(f["equipo"])
    return {"bloques": bloques, "destacados": destacados}


def pares_cambios(cod: str, lista: list[dict]) -> list[dict]:
    """De las vistas de una división (más reciente primero), los pares consecutivos a comparar:
    [{"etiqueta_corta", "descripcion", "antes", "despues"}], más reciente primero. «Hoy» solo si hay partidos nuevos."""
    out = []
    for k in range(len(lista) - 1):
        nuevo, viejo = lista[k], lista[k + 1]
        if nuevo["jornada"] is None:
            if (nuevo["doc"].get("jugados") or 0) <= (viejo["doc"].get("jugados") or 0):
                continue
            corta = f"desde la jornada {viejo['jornada']} hasta hoy" if viejo["jornada"] else "desde el inicio hasta hoy"
            desc = f"Compara la situación tras la jornada {viejo['jornada']} con la de hoy." if viejo["jornada"] else \
                "Compara el inicio de temporada con hoy."
        else:
            corta = f"jornada {nuevo['jornada']}"
            desc = (f"Compara la situación antes de la jornada {nuevo['jornada']} "
                    f"({viejo['etiqueta'][0].lower() + viejo['etiqueta'][1:]}) con la de después "
                    f"({_fmt_fecha(nuevo['doc']['fecha_corte'])}).")
        out.append({"etiqueta_corta": corta, "descripcion": desc, "antes": viejo["doc"], "despues": nuevo["doc"]})
    return out
