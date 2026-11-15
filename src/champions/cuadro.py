"""Cuadro de eliminatorias reconstruido de forma empírica a partir de 2024/25 y 2025/26 (protocolo, sección 2, decisión 1).

El Anexo B del reglamento no se ha podido leer. Con los resultados de `champions_partidos` (BD) se reconstruye, para cada una de las dos
temporadas con el formato nuevo, la clasificación final de la fase de liga (criterios 1-5), los cruces del play-off, de octavos, cuartos y
semifinales, y se comprueban las reglas de bloques que usa el simulador (torneo.py). Se genera `docs/champions/cuadro_champions.md`.

Lo que se comprueba (todo calculado, nada escrito a mano):
  1. Play-off: grupos de cabezas {9,10}, {11,12}, {13,14}, {15,16} contra {23,24}, {21,22}, {19,20}, {17,18}.
  2. Octavos: el puesto 1-2 juega contra un ganador del grupo 15-18, 3-4 del grupo 13/14-19/20, 5-6 del grupo 11/12-21/22, 7-8 del grupo 9/10-23/24.
  3. Cuartos: bloque A = puestos {1,2} x {7,8}; bloque B = {3,4} x {5,6}.
  4. Semifinales: cada una enfrenta a un ganador del bloque A con uno del bloque B.
Con solo dos temporadas la certeza es limitada: la regla de bloques se cumple en ambas, pero el emparejamiento concreto dentro de cada
bloque cambia de una temporada a otra, por eso se modela como sorteo uniforme.
"""
from __future__ import annotations

import os

import pandas as pd

from . import config as C

TEMPORADAS = ("2024-25", "2025-26")


def clasificacion(con, temporada: str, hasta: str | None = None) -> pd.DataFrame:
    """Tabla de la fase de liga con los criterios 1-5 (puntos, DG, GF, GF fuera, victorias, victorias fuera). Columna `empatado`: sin resolver."""
    q = "select local_id l, visitante_id v, goles_local gl, goles_visitante gv from champions_partidos where temporada=? and fase='liga'"
    par = [temporada]
    if hasta:
        q += " and fecha < ?"
        par.append(hasta)
    df = pd.read_sql(q, con, params=par)
    filas: dict = {}
    for r in df.itertuples(index=False):
        for eq, gf, gc, local in ((r.l, r.gl, r.gv, True), (r.v, r.gv, r.gl, False)):
            d = filas.setdefault(eq, dict(pj=0, pts=0, gf=0, gc=0, gfa=0, w=0, wa=0))
            d["pj"] += 1
            d["gf"] += gf
            d["gc"] += gc
            d["gfa"] += 0 if local else gf
            if gf > gc:
                d["pts"] += 3
                d["w"] += 1
                d["wa"] += 0 if local else 1
            elif gf == gc:
                d["pts"] += 1
    t = pd.DataFrame(filas).T
    t["dg"] = t.gf - t.gc
    t = t.sort_values(["pts", "dg", "gf", "gfa", "w", "wa"], ascending=False)
    t["empatado"] = t.duplicated(["pts", "dg", "gf", "gfa", "w", "wa"], keep=False)
    t["puesto"] = range(1, len(t) + 1)
    return t


def reconstruir(con, temporada: str) -> dict:
    t = clasificacion(con, temporada)
    pos = t.puesto.to_dict()
    par = pd.read_sql("select ronda, ida_vuelta iv, local_id l, visitante_id v from champions_partidos "
                      "where temporada=? and fase='eliminatoria' order by fecha, id", con, params=(temporada,))

    def cruces(ronda):
        x = par[(par.ronda == ronda) & (par.iv == "vuelta")]
        return [(r.l, r.v) for r in x.itertuples()]   # (local de la vuelta, otro)

    po = [(pos[a], pos[b], a, b) for a, b in cruces("Playoff de acceso")]
    grupo_po = {}
    for pa, pb, a, b in po:
        cabeza, otro = (a, b) if pa <= 16 else (b, a)
        pc, pu = pos[cabeza], pos[otro]
        g = {9: 0, 10: 0, 11: 1, 12: 1, 13: 2, 14: 2, 15: 3, 16: 3}[pc]
        grupo_po[cabeza] = (g, pc, pu, otro)
    po_ok = all({0: {23, 24}, 1: {21, 22}, 2: {19, 20}, 3: {17, 18}}[g] >= {pu} for g, pc, pu, o in grupo_po.values())
    r16 = []
    for a, b in cruces("Octavos"):
        seed, rival = (a, b) if pos[a] <= 8 else (b, a)
        g_rival = [g for c, (g, pc, pu, o) in grupo_po.items() if rival in (c, o)]
        r16.append({"seed": seed, "puesto": pos[seed], "rival": rival, "grupo_po": g_rival[0] if g_rival else None})
    banda_ok = all(r["grupo_po"] == {0: 3, 1: 3, 2: 2, 3: 2, 4: 1, 5: 1, 6: 0, 7: 0}[(r["puesto"] - 1)] for r in r16)
    tie_de = {}
    for r in r16:
        tie_de[r["seed"]] = r["puesto"]
        tie_de[r["rival"]] = r["puesto"]
    qf = []
    for a, b in cruces("Cuartos"):
        qf.append((tie_de[a], tie_de[b]))
    bloque = lambda s: "A" if s in (1, 2, 7, 8) else "B"
    qf_ok = all(bloque(a) == bloque(b) and ((a <= 2) != (b <= 2) if bloque(a) == "A" else (a <= 4) != (b <= 4)) for a, b in qf)
    qf_de = {}
    qf_equipos = cruces("Cuartos")
    for k, (a, b) in enumerate(qf_equipos):
        qf_de[a] = k
        qf_de[b] = k
    sf = [(qf_de[a], qf_de[b]) for a, b in cruces("Semifinales")]
    bloque_qf = [bloque(qf[k][0]) for k in range(len(qf))]
    sf_ok = all(bloque_qf[i] != bloque_qf[j] for i, j in sf)
    # qué equipo juega la vuelta de cuartos/semifinales en casa: ¿el de mejor puesto de la fase de liga?
    mejor_en_casa = []
    for ronda in ("Cuartos", "Semifinales"):
        for a, b in cruces(ronda):
            mejor_en_casa.append(pos[a] < pos[b])
    return {"temporada": temporada, "empates_sin_resolver": int(t.empatado.sum()), "po": sorted((v[1], v[2]) for v in grupo_po.values()),
            "po_ok": bool(po_ok), "r16": sorted((r["puesto"], r["grupo_po"]) for r in r16), "r16_ok": bool(banda_ok),
            "qf": sorted(tuple(sorted(x)) for x in qf), "qf_ok": bool(qf_ok), "sf_bloques": sorted(tuple(sorted((bloque_qf[i], bloque_qf[j]))) for i, j in sf),
            "sf_ok": bool(sf_ok), "mejor_clasificado_juega_vuelta_en_casa": int(sum(mejor_en_casa)), "vueltas_cuartos_semis": len(mejor_en_casa)}


def informe(con) -> str:
    res = [reconstruir(con, t) for t in TEMPORADAS]
    L = ["# Cuadro de eliminatorias de la Champions reconstruido desde 2024/25 y 2025/26",
         "", "Informe generado por `python -m champions.cuadro` (src/champions/cuadro.py) con los resultados de `champions_partidos` de la BD. No editar a mano.",
         "", "El Anexo B del reglamento UEFA no se ha podido leer; este es el cuadro que se deduce de las dos temporadas disputadas con el formato nuevo.", ""]
    for r in res:
        L += [f"## {r['temporada']}", "",
              f"- Empates sin resolver con los criterios 1-5 en la clasificación final: {r['empates_sin_resolver']}.",
              f"- Play-off, pares (puesto del cabeza, puesto del no cabeza): {r['po']}. Grupos 9/10-23/24, 11/12-21/22, 13/14-19/20, 15/16-17/18: {'se cumplen' if r['po_ok'] else 'NO se cumplen'}.",
              f"- Octavos, (puesto del cabeza de serie, grupo de play-off del rival; 3 = 15-18, 2 = 13/14-19/20, 1 = 11/12-21/22, 0 = 9/10-23/24): {r['r16']}. Regla de bandas: {'se cumple' if r['r16_ok'] else 'NO se cumple'}.",
              f"- Cuartos, pares de puestos de octavos que se encuentran: {r['qf']}. Bloques {{1,2}}x{{7,8}} y {{3,4}}x{{5,6}}: {'se cumplen' if r['qf_ok'] else 'NO se cumplen'}.",
              f"- Semifinales, bloques de los cuartos que se enfrentan: {r['sf_bloques']}. Un cruce A contra uno B: {'se cumple' if r['sf_ok'] else 'NO se cumple'}.",
              f"- En cuartos y semifinales, el mejor clasificado de la fase de liga juega la vuelta en casa en {r['mejor_clasificado_juega_vuelta_en_casa']} de {r['vueltas_cuartos_semis']} eliminatorias.", ""]
    ok = all(r["po_ok"] and r["r16_ok"] and r["qf_ok"] and r["sf_ok"] for r in res)
    iguales = res[0]["qf"] == res[1]["qf"]
    L += ["## Conclusión (calculada)", "",
          f"- Reglas de bloques (play-off, bandas de octavos, bloques de cuartos y cruce A-B en semifinales) coherentes en las dos temporadas: **{'sí' if ok else 'NO'}**.",
          f"- El emparejamiento concreto de cuartos {'es idéntico' if iguales else 'es distinto'} en las dos temporadas; por eso el simulador lo trata como sorteo uniforme dentro de cada bloque."
          if ok else "- Como las reglas de bloques no son unívocas, el simulador debería usar la regla simple del protocolo (cruces por parejas de posición).",
          "- Certeza: media. Son solo dos temporadas y no se ha podido contrastar con el reglamento. Con las cifras de arriba no hay una regla clara para quién juega la vuelta en casa en cuartos y semifinales; el simulador la sortea.",
          "- Restricciones por asociación en los sorteos (equipos de un mismo país) no están modeladas.", ""]
    return "\n".join(L)


def escribir(con, ruta=C.ROOT / "docs/champions/cuadro_champions.md") -> str:
    txt = informe(con)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp")
    tmp.write_text(txt, encoding="utf-8")
    os.replace(tmp, ruta)
    return txt


if __name__ == "__main__":
    from . import datos
    print(escribir(datos.conectar()))
