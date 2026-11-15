"""Validación retrospectiva del simulador de la Champions (protocolo, sección 6).

Temporadas con el formato nuevo: 2024/25 y 2025/26 (solo hay dos). Cortes:
  C1-C3: tras las jornadas 2, 4 y 6 de la fase de liga; C4: acabada la fase de liga, con el play-off sorteado; C5: play-off jugado y octavos sorteados;
  C6: cuartos sorteados; C7: semifinales sorteadas; C8: final sorteada.
En cada corte solo se usa información anterior: Elo hasta esa fecha, ajuste de p(1X2) con temporadas anteriores, resultados jugados hasta el corte y,
en C4-C8, los cruces ya sorteados (públicos en ese momento). El cuadro de cuartos y semifinales se asume sorteado al conocerse los octavos solo en el sentido de que
C5 deja ese cuadro aleatorio; los resultados de C6 en adelante usan los cruces reales.
Métricas: Brier de «top 8», «octavos» y «campeón», probabilidad asignada al campeón real (log loss) y fiabilidad agregada.
Referencias: (a) Elo sin simulación (clasificador 0/1 con los puntos esperados y el Elo), (b) uniforme dentro de la ronda.
Regla de publicación: «no validado» solo si el Brier de «top 8» agregado (C1-C3) es peor que AMBAS referencias. No se ajusta nada tras ver los resultados.
Sin ajustar nada tras los resultados; con dos temporadas (72 equipos-temporada) la potencia es muy baja y se avisa en el informe.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

from . import config as C
from . import cuadro as CU
from . import datos as D
from . import elo as E
from . import entrenar as T
from . import modelo_partido as M
from . import produccion as P
from . import torneo as TO

TEMPORADAS = ("2024-25", "2025-26")
CORTES = [("C1", "tras la jornada 2"), ("C2", "tras la jornada 4"), ("C3", "tras la jornada 6"),
          ("C4", "fase de liga acabada, play-off sorteado"), ("C5", "play-off jugado, octavos sorteados"),
          ("C6", "cuartos sorteados"), ("C7", "semifinales sorteadas"), ("C8", "final sorteada")]
N_SIMS_VALIDACION = 10000
BINS = (0.0, 0.05, 0.2, 0.4, 0.6, 0.8, 0.95, 1.0001)
FRONTERA_PO = {9: 24, 10: 23, 11: 22, 12: 21, 13: 20, 14: 19, 15: 18, 16: 17}


def _ganador_final(fila) -> str:
    if pd.notna(fila.penaltis_local):
        return fila.local if fila.penaltis_local > fila.penaltis_visitante else fila.visitante
    gl, gv = (fila.prorroga_local, fila.prorroga_visitante) if pd.notna(fila.prorroga_local) else (fila.gl, fila.gv)
    return fila.local if gl > gv else fila.visitante


def datos_temporada(con, ent: T.Entrada, temporada: str) -> dict:
    """Resultados reales de la temporada: clasificación, cruces y campeón (solo para construir cortes y verdades)."""
    ch = ent.champions[(ent.champions.temporada == temporada) & (ent.champions.fase != "clasificatoria")].copy()
    liga = ch[ch.fase == "liga"]
    clubes = sorted(set(liga.local) | set(liga.visitante))
    tabla = CU.clasificacion(con, temporada)
    orden = list(tabla.index)
    elim = ch[ch.fase == "eliminatoria"]

    def vuelta(ronda):
        return elim[(elim.ronda == ronda) & (elim.ida_vuelta == "vuelta")]

    def ida(ronda):
        return elim[(elim.ronda == ronda) & (elim.ida_vuelta == "ida")]

    po = {r.local: r.visitante for r in vuelta("Playoff de acceso").itertuples()}      # cabeza -> no cabeza
    octavos = {r.local: r.visitante for r in vuelta("Octavos").itertuples()}            # cabeza de serie -> rival
    cuartos = [(r.local, r.visitante) for r in vuelta("Cuartos").itertuples()]
    semis = [(r.local, r.visitante) for r in vuelta("Semifinales").itertuples()]
    final = elim[elim.ronda == "Final"].iloc[0]
    campeon = _ganador_final(final)
    fechas = {"liga_fin": liga.fecha.max(), "po_ini": ida("Playoff de acceso").fecha.min(), "oct_ini": ida("Octavos").fecha.min(),
              "cua_ini": ida("Cuartos").fecha.min(), "sem_ini": ida("Semifinales").fecha.min(), "fin": final.fecha}
    return {"temporada": temporada, "clubes": clubes, "liga": liga, "orden": orden, "tabla": tabla, "po": po, "octavos": octavos,
            "cuartos": cuartos, "semis": semis, "final": (final.local, final.visitante), "campeon": campeon, "fechas": fechas,
            "top8": set(orden[:8]), "po_equipos": set(orden[8:24]), "en_octavos": set(octavos) | set(octavos.values())}


def _fecha_corte(dt: dict, k: int) -> pd.Timestamp:
    liga = dt["liga"]
    if k < 3:
        mds = sorted(liga.jornada.unique())
        m = [2, 4, 6][k]
        return liga[liga.jornada == m].fecha.max() + pd.Timedelta(days=1)
    f = dt["fechas"]
    return {3: f["po_ini"], 4: f["oct_ini"], 5: f["cua_ini"], 6: f["sem_ini"], 7: f["fin"]}[k]


def construir_corte(con, ent: T.Entrada, ancla: float, dt: dict, k: int, n_sims: int, semilla: int) -> dict:
    """Simula el corte k (0..7) y devuelve probabilidades y datos para evaluar."""
    s = dt["temporada"]
    corte = _fecha_corte(dt, k)
    est = E.construir(ent.partidos, ancla, hasta=corte, liga_de_club=ent.liga_de_club)
    theta = dt["theta"]
    clubes = dt["clubes"]
    idx = {c: i for i, c in enumerate(clubes)}
    elo = np.array([P.elo_club(est, c)[0] for c in clubes])
    liga = dt["liga"]
    if k < 3:
        md = [2, 4, 6][k]
        jug = liga[liga.jornada <= md]
        pen = liga[liga.jornada > md]
    else:
        jug, pen = liga, liga.iloc[0:0]
    jugados = np.array([[idx[r.local], idx[r.visitante], int(r.gl), int(r.gv)] for r in jug.itertuples()]).reshape(-1, 4)
    pendientes = np.array([[idx[r.local], idx[r.visitante]] for r in pen.itertuples()]).reshape(-1, 2)
    t = TO.preparar(clubes, elo, theta, jugados, pendientes)
    orden_fija, fijos = None, None
    if k >= 3:
        orden_fija = np.array([idx[c] for c in dt["orden"]])
    if k == 3:
        fijos = {"po": {idx[a]: idx[b] for a, b in dt["po"].items()}}
    elif k == 4:
        # rival de cada puesto 1-8 en octavos (los cabezas de serie son quienes juegan la vuelta en casa)
        fijos = {"r16": {dt["orden"].index(a): idx[b] for a, b in dt["octavos"].items()}}
        fijos["r16"] = {p: v for p, v in fijos["r16"].items()}
    elif k == 5:
        fijos = {"qf": [(idx[a], idx[b]) for a, b in dt["cuartos"]]}
        qf_de = {}
        for j, (a, b) in enumerate(dt["cuartos"]):
            qf_de[a] = qf_de[b] = j
        fijos["sf"] = [(qf_de[a], qf_de[b]) for a, b in dt["semis"]]
    elif k == 6:
        fijos = {"sf_equipos": [(idx[a], idx[b]) for a, b in dt["semis"]]}
    elif k == 7:
        fijos = {"final": (idx[dt["final"][0]], idx[dt["final"][1]])}
    res = TO.simular(t, n_sims, semilla, orden_fija=orden_fija, fijos=fijos)
    # --- referencia (a): Elo sin simulación
    if k < 3:
        exp_pts = np.zeros(len(clubes))
        base = np.zeros(len(clubes))
        for r in t.jugados:
            h, a, gl, gv = r
            base[h] += 3 * (gl > gv) + (gl == gv)
            base[a] += 3 * (gv > gl) + (gl == gv)
        exp_pts = base.copy()
        for (h, a), p in zip(t.pendientes, t.p_pend):
            exp_pts[h] += 3 * p[0] + p[1]
            exp_pts[a] += 3 * p[2] + p[1]
        orden_ref = list(np.lexsort((-elo, -exp_pts)))
    else:
        orden_ref = list(orden_fija)
    top8_ref = set(orden_ref[:8])
    oct_ref = set(orden_ref[:8])
    for p, q in FRONTERA_PO.items():
        a, b = orden_ref[p - 1], orden_ref[q - 1]
        oct_ref.add(a if elo[a] >= elo[b] else b)
    if k == 3:     # play-off sorteado: se usan los cruces reales
        oct_ref = set(orden_ref[:8])
        for a, b in dt["po"].items():
            ia, ib = idx[a], idx[b]
            oct_ref.add(ia if elo[ia] >= elo[ib] else ib)
    vivos = alive(dt, k, clubes)
    campeon_ref = max(vivos, key=lambda c: elo[idx[c]])
    return {"temporada": s, "corte": CORTES[k][0], "descripcion": CORTES[k][1], "fecha_corte": str(corte.date()), "clubes": clubes,
            "res": res, "top8_ref": {clubes[i] for i in top8_ref}, "oct_ref": {clubes[i] for i in oct_ref}, "campeon_ref": campeon_ref,
            "vivos": vivos, "elo": elo, "error_lambda": t.error_lambda}


def alive(dt: dict, k: int, clubes: list) -> list:
    """Equipos aún con opciones de ser campeón en el corte k."""
    if k < 3:
        return list(clubes)
    if k == 3:
        return list(dt["orden"][:24])
    if k == 4:
        return sorted(dt["en_octavos"])
    if k == 5:
        return sorted({e for p in dt["cuartos"] for e in p})
    if k == 6:
        return sorted({e for p in dt["semis"] for e in p})
    return list(dt["final"])


def evaluar_corte(dt: dict, c: dict) -> list[dict]:
    """Filas de resultados por (evento, equipo) de un corte: probabilidad del simulador, referencias y verdad."""
    clubes, res = c["clubes"], c["res"]
    k = [x[0] for x in CORTES].index(c["corte"])
    filas = []
    ev_top8 = dict(zip(clubes, res["posiciones"][:, :8].sum(1)))
    ev_oct = dict(zip(clubes, res["octavos"]))
    ev_cam = dict(zip(clubes, res["campeon"]))
    if k < 3:
        for e in clubes:
            filas.append({"temporada": c["temporada"], "corte": c["corte"], "evento": "top8", "club": e, "p": ev_top8[e],
                          "ref_elo": float(e in c["top8_ref"]), "ref_unif": 8 / 36, "real": float(e in dt["top8"])})
            filas.append({"temporada": c["temporada"], "corte": c["corte"], "evento": "octavos", "club": e, "p": ev_oct[e],
                          "ref_elo": float(e in c["oct_ref"]), "ref_unif": 16 / 36, "real": float(e in dt["en_octavos"])})
    elif k == 3:
        for e in dt["orden"][8:24]:
            filas.append({"temporada": c["temporada"], "corte": c["corte"], "evento": "octavos_po", "club": e, "p": ev_oct[e],
                          "ref_elo": float(e in c["oct_ref"]), "ref_unif": 0.5, "real": float(e in dt["en_octavos"])})
    vivos = c["vivos"]
    for e in vivos:
        filas.append({"temporada": c["temporada"], "corte": c["corte"], "evento": "campeon", "club": e, "p": ev_cam[e],
                      "ref_elo": float(e == c["campeon_ref"]), "ref_unif": 1 / len(vivos), "real": float(e == dt["campeon"])})
    return filas


def brier(df: pd.DataFrame, col: str) -> float:
    return float(((df[col] - df.real) ** 2).mean()) if len(df) else float("nan")


def bootstrap_dif(df: pd.DataFrame, col: str, n: int = 4000, semilla: int = 7) -> tuple[float, float]:
    """IC95 % bootstrap por equipo-temporada de Brier(simulador) - Brier(referencia)."""
    d = df.assign(dif=(df.p - df.real) ** 2 - (df[col] - df.real) ** 2).groupby(["temporada", "club"]).dif.mean().to_numpy()
    if len(d) < 2:
        return float("nan"), float("nan")
    rng = np.random.default_rng(semilla)
    m = np.array([rng.choice(d, len(d)).mean() for _ in range(n)])
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def fiabilidad(df: pd.DataFrame) -> pd.DataFrame:
    b = pd.cut(df.p, bins=list(BINS), right=False)
    g = df.groupby(b, observed=True).agg(n=("p", "size"), p_media=("p", "mean"), frecuencia=("real", "mean"))
    return g.reset_index().rename(columns={"p": "tramo"})


def fmt(x, nd=4):
    return "n/d" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{nd}f}".replace(".", ",")


def ejecutar(n_sims: int = N_SIMS_VALIDACION, progreso=print) -> dict:
    con = D.conectar()
    alias = D.cargar_alias()
    ent = T.cargar_entrada(con, alias, None)
    ancla = T.cargar_ancla()
    filas = []
    cortes_info = []
    dts = {s: datos_temporada(con, ent, s) for s in TEMPORADAS}
    for s in TEMPORADAS:   # ajuste de p(1X2) solo con temporadas anteriores (Elo previo al partido, sin fuga)
        est_previo = E.construir(ent.partidos, ancla, hasta=pd.Timestamp(f"{s[:4]}-07-01"), liga_de_club=ent.liga_de_club)
        dts[s]["theta"] = P.theta_para(T.tabla_evaluacion(ent, est_previo), antes_de=s)
    for s in TEMPORADAS:
        for k in range(len(CORTES)):
            c = construir_corte(con, ent, ancla, dts[s], k, n_sims, C.SEMILLA + 100 * TEMPORADAS.index(s) + k)
            filas += evaluar_corte(dts[s], c)
            cortes_info.append({"temporada": s, "corte": c["corte"], "fecha_corte": c["fecha_corte"], "descripcion": c["descripcion"],
                                "empates_residuales_frontera_8_9": c["res"]["empates_frontera_8_9"],
                                "empates_residuales_frontera_24_25": c["res"]["empates_frontera_24_25"],
                                "sims_con_empate": c["res"]["sims_con_empate"], "error_lambda": c["error_lambda"]})
            progreso(f"  {s} {c['corte']} ({c['fecha_corte']}) simulado")
    df = pd.DataFrame(filas)
    C.DIR_VALIDACION.mkdir(parents=True, exist_ok=True)
    df.to_csv(C.DIR_VALIDACION / "predicciones_validacion.csv", index=False, encoding="utf-8")
    campeones = {s: dts[s]["campeon"] for s in TEMPORADAS}
    return {"df": df, "cortes": cortes_info, "ancla": ancla, "n_sims": n_sims, "campeones": campeones, "temporadas": TEMPORADAS,
            "n_equipos_temporada": 36 * len(TEMPORADAS)}


def resumen(r: dict) -> dict:
    df = r["df"]
    inic = df[df.corte.isin(["C1", "C2", "C3"])]
    out = {"n_equipos_temporada": r["n_equipos_temporada"], "n_sims": r["n_sims"], "ancla": r["ancla"], "eventos": {}}
    for ev in ("top8", "octavos"):
        d = inic[inic.evento == ev]
        out["eventos"][ev] = {"brier_sim": brier(d, "p"), "brier_ref_elo": brier(d, "ref_elo"), "brier_ref_unif": brier(d, "ref_unif"),
                              "ic_vs_elo": bootstrap_dif(d, "ref_elo"), "ic_vs_unif": bootstrap_dif(d, "ref_unif"), "n": int(len(d))}
    d = df[df.evento == "campeon"]
    out["eventos"]["campeon"] = {"brier_sim": brier(d, "p"), "brier_ref_elo": brier(d, "ref_elo"), "brier_ref_unif": brier(d, "ref_unif"), "n": int(len(d))}
    t8 = out["eventos"]["top8"]
    peor_ambas = t8["brier_sim"] > t8["brier_ref_elo"] and t8["brier_sim"] > t8["brier_ref_unif"]
    out["no_validado"] = bool(peor_ambas)
    out["veredicto"] = "no validado" if peor_ambas else "publicable (no es peor que ambas referencias en el Brier de top 8)"
    return out


def informe(r: dict, rs: dict) -> str:
    df = r["df"]
    L = ["# Validación retrospectiva del simulador de la Champions", "",
         "Informe generado por `python -m champions.validar` (src/champions/validar.py). Todas las cifras salen de código; no editar a mano. "
         "Protocolo: `docs/protocolo_champions.md`, sección 6.", "",
         "## Aviso de potencia", "",
         f"Solo hay dos temporadas con el formato de 36 equipos ({', '.join(r['temporadas'])}): {r['n_equipos_temporada']} equipos-temporada y {len(r['temporadas'])} campeones. "
         "Con tan pocos datos la validación tiene muy poca potencia estadística: no puede detectar diferencias pequeñas ni demostrar calibración. "
         "Los intervalos de abajo (bootstrap por equipo-temporada) son orientativos y suponen independencia entre cortes de un mismo equipo-temporada, que no se cumple del todo.", "",
         "## Qué se ha hecho", "",
         "Cada corte usa solo información anterior: Elo europeo hasta esa fecha, ajuste de p(1X2) con temporadas anteriores, resultados jugados hasta el corte y, "
         "desde el corte C4, los cruces ya sorteados (reales). Las simulaciones son " + f"{r['n_sims']:,}".replace(",", ".") + " por corte. "
         f"Ancla del Elo fijada antes de esta validación: {r['ancla']}. "
         "Referencias: (a) Elo sin simulación (clasificador 0/1 con puntos esperados y Elo), (b) probabilidad uniforme dentro de la ronda. "
         "No se ha ajustado nada tras ver los resultados.", "",
         "Cortes: " + "; ".join(f"{k} = {d}" for k, d in CORTES) + ".", "",
         "## Resultado agregado (cortes C1-C3, ambas temporadas)", "",
         "| evento | n | Brier simulador | Brier Elo sin simulación | Brier uniforme | IC95 % (sim - Elo) | IC95 % (sim - uniforme) |", "|---|---|---|---|---|---|---|"]
    for ev, nom in (("top8", "top 8 (octavos directos)"), ("octavos", "clasificado a octavos")):
        e = rs["eventos"][ev]
        L.append(f"| {nom} | {e['n']} | {fmt(e['brier_sim'])} | {fmt(e['brier_ref_elo'])} | {fmt(e['brier_ref_unif'])} | "
                 f"[{fmt(e['ic_vs_elo'][0])}, {fmt(e['ic_vs_elo'][1])}] | [{fmt(e['ic_vs_unif'][0])}, {fmt(e['ic_vs_unif'][1])}] |")
    e = rs["eventos"]["campeon"]
    L += ["", f"Campeón (todos los cortes, equipos vivos): Brier simulador {fmt(e['brier_sim'])}, Elo sin simulación {fmt(e['brier_ref_elo'])}, uniforme {fmt(e['brier_ref_unif'])} (n = {e['n']}).", "",
          f"**Veredicto según la regla del protocolo: {rs['veredicto']}.**", "",
          "La referencia (a) es un clasificador 0/1 y por eso su Brier es muy sensible a cada acierto; la comparación con ella exagera la ventaja de un modelo probabilístico "
          "(mismo caveat que en el simulador de las ligas).", ""]
    # por temporada y corte
    L += ["## Por temporada y corte", "",
          "| temporada | corte | evento | n | Brier sim | Brier Elo | Brier unif |", "|---|---|---|---|---|---|---|"]
    for (s, c, ev), g in df.groupby(["temporada", "corte", "evento"], sort=False):
        L.append(f"| {s} | {c} | {ev} | {len(g)} | {fmt(brier(g, 'p'))} | {fmt(brier(g, 'ref_elo'))} | {fmt(brier(g, 'ref_unif'))} |")
    # campeón real
    L += ["", "## Probabilidad asignada al campeón real (log loss)", "",
          "| temporada | campeón | corte | p simulador | -ln p simulador | p uniforme (vivos) | -ln p uniforme |", "|---|---|---|---|---|---|---|"]
    piso = 0.5 / r["n_sims"]
    for s in r["temporadas"]:
        camp = r["campeones"][s]
        for c, _ in CORTES:
            g = df[(df.temporada == s) & (df.corte == c) & (df.evento == "campeon")]
            if g.empty:
                continue
            fila = g[g.club == camp]
            p = float(fila.p.iloc[0]) if len(fila) else float("nan")
            pu = 1 / len(g)
            L.append(f"| {s} | {D.nombre_club(camp)} | {c} | {fmt(p)} | {fmt(-np.log(max(p, piso)), 3)} | {fmt(pu)} | {fmt(-np.log(pu), 3)} |")
    L += ["", f"Si la probabilidad simulada del campeón fuera 0 se usa el suelo {fmt(piso, 6)} (la mitad de 1/n_sims).", ""]
    # fiabilidad
    L += ["## Fiabilidad agregada (top 8 y octavos, C1-C3)", "", "| tramo de p | n | p media | frecuencia observada |", "|---|---|---|---|"]
    ini = df[df.corte.isin(["C1", "C2", "C3"]) & df.evento.isin(["top8", "octavos"])]
    fi = fiabilidad(ini)
    for x in fi.itertuples():
        L.append(f"| {x.tramo} | {x.n} | {fmt(x.p_media, 3)} | {fmt(x.frecuencia, 3)} |")
    L += ["", "## Empates residuales de la fase de liga (criterios no simulables)", "",
          "| temporada | corte | simulaciones con algún empate sin resolver | empate entre 8.º y 9.º | empate entre 24.º y 25.º |", "|---|---|---|---|---|"]
    for ci in r["cortes"][:3] + r["cortes"][8:11]:
        L.append(f"| {ci['temporada']} | {ci['corte']} | {ci['sims_con_empate']} | {ci['empates_residuales_frontera_8_9']} | {ci['empates_residuales_frontera_24_25']} |")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    r = ejecutar()
    rs = resumen(r)
    rs["texto_estado"] = (f"Validación retrospectiva (2024/25 y 2025/26, {r['n_equipos_temporada']} equipos-temporada, potencia muy baja): {rs['veredicto']}. "
                          f"Brier de top 8 en C1-C3: simulador {fmt(rs['eventos']['top8']['brier_sim'])}, Elo sin simulación {fmt(rs['eventos']['top8']['brier_ref_elo'])}, "
                          f"uniforme {fmt(rs['eventos']['top8']['brier_ref_unif'])}.")
    C.DIR_VALIDACION.mkdir(parents=True, exist_ok=True)
    tmp = C.RESUMEN_VALIDACION.with_suffix(".tmp")
    tmp.write_text(json.dumps(rs, ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf-8")
    os.replace(tmp, C.RESUMEN_VALIDACION)
    C.INFORME_VALIDACION.parent.mkdir(parents=True, exist_ok=True)
    C.INFORME_VALIDACION.write_text(informe(r, rs), encoding="utf-8")
    print(rs["texto_estado"])
    print("Informe:", C.INFORME_VALIDACION)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
