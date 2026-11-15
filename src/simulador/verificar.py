"""Contraste de los desempates con las clasificaciones finales reales 2009/10-2025/26 (Primera y Segunda).

La BD no guarda clasificaciones oficiales, solo partidos. La verdad de referencia es el orden de las tablas de la Wikipedia
inglesa ("La Liga" y "Segunda División" de cada temporada, wikitexto en data/externos/wikipedia_clasificaciones/, CC BY-SA 4.0,
descarga manual de una vez, solo para este contraste). Se compara sin nombres: la secuencia (puntos, goles a favor, goles en
contra) por puesto de la tabla de la Wikipedia contra la que da el simulador desde `partidos`.

    python -m simulador.verificar            # escribe docs/simulador/verificacion_desempates.md
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import datos, desempates as dsp
from .config import ROOT

DIR_WIKI = ROOT / "data/externos/wikipedia_clasificaciones"
INFORME = ROOT / "docs/simulador/verificacion_desempates.md"
TEMPORADAS = [f"{y}-{(y + 1) % 100:02d}" for y in range(2009, 2026)]


def parsear_wiki(texto: str, n_esperado: int) -> list[dict]:
    """Primera tabla `Sports table` con n_esperado equipos: [{'codigo', 'pts_sin_ajuste', 'ajuste', 'gf', 'gc'}] en el orden de la tabla."""
    cod = r"[^\s|=,}<]+"
    for bloque in re.split(r"\{\{#invoke:\s*[Ss]ports table\s*\|\s*main", texto)[1:]:
        fin = bloque.find("</onlyinclude>")
        b = bloque[:fin] if fin > 0 else bloque
        m = re.search(r"\|\s*team_order\s*=\s*([^|\n]+)", b)
        if m:
            orden = [c.strip() for c in m.group(1).split(",") if c.strip()]
        else:
            orden = [c for _, c in sorted((int(i), c) for i, c in re.findall(rf"\|\s*team(\d+)\s*=\s*({cod})", b))]
        if len(orden) != n_esperado or f"win_{orden[0]}=" not in b.replace(" ", ""):
            continue
        out = []
        for c in orden:
            def g(campo, defecto=None):
                m2 = re.search(rf"\|\s*{campo}_{re.escape(c)}\s*=\s*(-?\d+)", b)
                return int(m2.group(1)) if m2 else defecto
            w, d, gf, gc = g("win"), g("draw"), g("gf"), g("ga")
            if None in (w, d, gf, gc):
                break
            out.append({"codigo": c, "pts_sin_ajuste": 3 * w + d, "ajuste": g("adjust_points", 0) or 0, "gf": gf, "gc": gc})
        if len(out) == n_esperado:
            return out
    raise ValueError("No se encontró una tabla de clasificación legible.")


def leer_wiki(temp: str, div: str) -> str:
    """Wikitexto de la página y, si la tabla está en una plantilla aparte, el de la plantilla."""
    f = DIR_WIKI / f"{temp}_{div}.wiki"
    t = f.read_text(encoding="utf-8")
    pl = DIR_WIKI / f"{temp}_{div}_plantilla.wiki"
    return t + ("\n" + pl.read_text(encoding="utf-8") if pl.exists() else "")


def tabla_final(jug: pd.DataFrame, rng, recursivo: bool = False) -> dict:
    equipos = sorted(set(jug.local_id) | set(jug.visitante_id))
    idx = {e: i for i, e in enumerate(equipos)}
    H = jug.local_id.map(idx).to_numpy(int)
    A = jug.visitante_id.map(idx).to_numpy(int)
    gl, gv = jug.gl.to_numpy(int), jug.gv.to_numpy(int)
    pts, gf, gc = dsp.tabla_de_partidos(len(equipos), H, A, gl, gv)
    mid = dsp.matriz_partidos(len(equipos), H, A)
    orden, azar = dsp.ordenar_una(pts, gf, gc, gl, gv, mid, rng, recursivo)
    simple = sorted(range(len(equipos)), key=lambda t: (-pts[t], -(gf[t] - gc[t]), -gf[t], equipos[t]))
    return {"equipos": equipos, "orden": orden, "azar": azar, "pts": pts, "gf": gf, "gc": gc, "simple": simple}


def comparar(con, recursivo: bool = False, semilla: int = 1) -> pd.DataFrame:
    filas = []
    for div, n in (("SP1", 20), ("SP2", 22)):
        for temp in TEMPORADAS:
            jug = datos.jugados(con, div, temp)
            if jug.empty:
                continue
            wiki = parsear_wiki(leer_wiki(temp, div), n)
            t = tabla_final(jug, np.random.default_rng(semilla), recursivo)
            mio = [(int(t["pts"][e]), int(t["gf"][e]), int(t["gc"][e])) for e in t["orden"]]
            ref = [(w["pts_sin_ajuste"], w["gf"], w["gc"]) for w in wiki]
            ajustes = {w["codigo"]: w["ajuste"] for w in wiki if w["ajuste"]}
            dif = [k + 1 for k in range(n) if mio[k] != ref[k]]
            mismas = sorted(mio) == sorted(ref)
            simple_t = [(int(t["pts"][e]), int(t["gf"][e]), int(t["gc"][e])) for e in t["simple"]]
            filas.append({"division": div, "temporada": temp, "equipos": len(t["equipos"]), "partidos": len(jug),
                          "mismas_tablas_pts_gf_gc": mismas, "puestos_distintos": dif, "n_distintos": len(dif),
                          "ajustes_de_puntos_wiki": ajustes, "empates_al_azar": t["azar"],
                          "distintos_si_solo_pts_dg_gf": sum(1 for k in range(n) if simple_t[k] != ref[k]),
                          "tabla_simulador": mio, "tabla_wiki": ref})
    return pd.DataFrame(filas)


def informe(con) -> str:
    base = comparar(con, False)
    rec = comparar(con, True)
    L = ["# Contraste de los desempates con las clasificaciones finales reales (generado por `python -m simulador.verificar`)", "",
         "No edites este archivo a mano.", "",
         "**Verdad de referencia:** orden de las tablas finales de la Wikipedia inglesa (`La Liga` y `Segunda División` de cada temporada, "
         "wikitexto cacheado en `data/externos/wikipedia_clasificaciones/`, licencia CC BY-SA 4.0). La BD local no guarda clasificaciones oficiales. "
         "Se compara la secuencia (puntos, goles a favor, goles en contra) por puesto, sin nombres de equipo; los puntos son 3·G+E de la tabla "
         "(sin sanciones de puntos) para que coincidan con los resultados de `partidos`.", "",
         f"- Temporadas-división comparadas: {len(base)}. Resultados de partidos usados: los de `partidos` (BD).",
         f"- Desempate del protocolo (mini-liga una sola vez, luego DG y GF generales): **{int((base.n_distintos == 0).sum())} de {len(base)}** "
         f"clasificaciones idénticas puesto a puesto.",
         f"- Variante recursiva (repetir la mini-liga entre los que sigan empatados; no es el protocolo): {int((rec.n_distintos == 0).sum())} de {len(rec)}.",
         f"- Si solo se usara puntos, diferencia de goles y goles a favor generales (sin enfrentamiento directo): "
         f"{int((base.distintos_si_solo_pts_dg_gf == 0).sum())} de {len(base)}.",
         f"- Tablas de la Wikipedia cuyo conjunto (pts, GF, GC) no coincide con el de la BD: {int((~base.mismas_tablas_pts_gf_gc).sum())}.",
         f"- Discrepancias de orden con el MISMO conjunto de (pts, GF, GC) en BD y Wikipedia (atribuibles a los desempates): "
         f"{int(((base.n_distintos > 0) & base.mismas_tablas_pts_gf_gc).sum())}; con conjunto distinto (la diferencia está en los datos de "
         f"partidos de la BD frente a la Wikipedia, no en el orden): {int((~base.mismas_tablas_pts_gf_gc).sum())}.",
         f"- Empates residuales rotos al azar (todas las temporadas): {int(base.empates_al_azar.sum())}.", "",
         "## Discrepancias (protocolo)", ""]
    malas = base[(base.n_distintos > 0) | (~base.mismas_tablas_pts_gf_gc)]
    if malas.empty:
        L.append("Ninguna.")
    for r in malas.itertuples():
        L.append(f"### {r.division} {r.temporada}")
        L.append(f"- Puestos con (pts, GF, GC) distintos: {r.puestos_distintos or 'ninguno'}; mismas tablas como conjunto: {r.mismas_tablas_pts_gf_gc}; "
                 f"ajustes de puntos en la Wikipedia: {r.ajustes_de_puntos_wiki or 'ninguno'}; empates al azar: {r.empates_al_azar}.")
        for k in r.puestos_distintos[:6]:
            L.append(f"  - puesto {k}: simulador {r.tabla_simulador[k - 1]} vs Wikipedia {r.tabla_wiki[k - 1]}")
    L += ["", "## Resumen por temporada", "", "| División | Temporada | Idéntica | Puestos distintos | Ajustes de puntos (Wikipedia) | Empates al azar | Distintos sin enfrentamiento directo |",
          "|---|---|---|---|---|---|---|"]
    for r in base.itertuples():
        L.append(f"| {r.division} | {r.temporada} | {'sí' if r.n_distintos == 0 else 'NO'} | {r.n_distintos} | {r.ajustes_de_puntos_wiki or ''} | "
                 f"{r.empates_al_azar} | {r.distintos_si_solo_pts_dg_gf} |")
    return "\n".join(L) + "\n"


def main() -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    con = datos.conectar()
    txt = informe(con)
    INFORME.parent.mkdir(parents=True, exist_ok=True)
    INFORME.write_text(txt, encoding="utf-8")
    print(txt[:1800])
    print("Escrito", INFORME)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
