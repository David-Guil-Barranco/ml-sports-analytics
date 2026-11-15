"""Validación retrospectiva del simulador (protocolo, sección 6). Reanudable.

    python -m simulador.validar [--division SP1|SP2] [--sims 10000]   # calcula los cortes que falten
    python -m simulador.validar --informe                              # solo regenera docs/simulador/validacion_simulador.md

Cortes: tras las jornadas 10, 19 y 28 de cada temporada 2012/13-2025/26 y división. En cada corte solo se usa información
anterior (resultados con fecha <= fecha de corte; p de los pendientes con el estado del modelo a esa fecha).
p de los pendientes: v4_M2 solo para los partidos de la jornada siguiente al corte que tengan cuota media (Avg, apertura) en
la BD, con M2 ajustado solo con temporadas anteriores; v2 (reentrenado a la fecha de corte con src/laliga/v2/predecir_v2.py) en el resto.
No se hace búsqueda de hiperparámetros ni se ajusta nada a la vista de los resultados.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import datos, probabilidades as pr, verificar
from .config import DIR_VALIDACION, INFORME_VALIDACION, N_EQUIPOS, N_SIMS, RESUMEN_VALIDACION, SEMILLA, ZONAS
from .liga import Liga, rho_division

TEMPORADAS = [f"{y}-{(y + 1) % 100:02d}" for y in range(2012, 2026)]
CORTES = (10, 19, 28)
DIR_CORTES = DIR_VALIDACION / "cortes"
MIN_ENTRENAMIENTO_M2 = 1500
BINS = [0, 0.02, 0.05, 0.1, 0.2, 0.35, 0.5, 0.65, 0.8, 0.9, 0.95, 0.98, 1.0000001]


def _ruta(div, temp, J) -> Path:
    return DIR_CORTES / f"{div}_{temp}_J{J}.json"


def _semilla(div, temp, J) -> int:
    return SEMILLA + 1000 * (int(temp[:4]) - 2000) + 10 * J + (0 if div == "SP1" else 1)


def _cuotas_bd(con) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT p.id AS partido_id, p.competicion_id AS division, p.temporada, p.resultado, c.h, c.d, c.a FROM partidos p "
        "JOIN cuotas c ON c.partido_id = p.id AND c.casa = 'Avg' AND c.tipo = 'apertura'", con)


def _mercado(df) -> np.ndarray:
    inv = 1.0 / df[["h", "d", "a"]].to_numpy(float)
    return inv / inv.sum(1, keepdims=True)


def parametros_m2_previos(cuotas: pd.DataFrame, temp: str):
    """M2 ajustado solo con temporadas estrictamente anteriores (SP1 y SP2 juntas, como la producción)."""
    from candidatos_v4 import ajustar
    d = cuotas[cuotas.temporada < temp].dropna(subset=["h", "d", "a"])
    d = d[(d[["h", "d", "a"]] > 1).all(1)]
    if len(d) < MIN_ENTRENAMIENTO_M2:
        return None, len(d)
    y = d.resultado.map({"1": 0, "X": 1, "2": 2}).to_numpy(int)
    q = ajustar("M2", _mercado(d), y)
    return q, len(d)


def calcular_corte(con, hist, cuotas, div: str, temp: str, J: int, n_sims: int) -> dict:
    todo = pd.read_sql_query(
        "SELECT id, fecha, hora, local_id, visitante_id, goles_local AS gl, goles_visitante AS gv, jornada_aprox FROM partidos "
        "WHERE competicion_id=? AND temporada=? ORDER BY fecha, hora, local_id", con, params=[div, temp])
    n = N_EQUIPOS[div]
    equipos = sorted(set(todo.local_id) | set(todo.visitante_id))
    if len(equipos) != n:
        return {"division": div, "temporada": temp, "J": J, "omitido": f"{len(equipos)} equipos (se esperaban {n})"}
    fecha_corte = todo[todo.jornada_aprox <= J].fecha.max()
    jug = todo[todo.fecha <= fecha_corte]
    pend = todo[todo.fecha > fecha_corte].copy().reset_index(drop=True)
    corte = pd.Timestamp(fecha_corte) + pd.Timedelta(days=1)
    t_model = temp[2:]
    filas = pend.assign(division=div)[["division", "local_id", "visitante_id"]]
    pv2 = pr.p_v2(hist, filas, t_model, corte).reset_index(drop=True)
    p = pv2[["p1", "pX", "p2"]].to_numpy(float).copy()
    fuente = np.array(["v2"] * len(pend), dtype=object)
    q, n_ent = parametros_m2_previos(cuotas, temp)
    usos_v4 = 0
    if q is not None:
        from candidatos_v4 import predecir
        sig = pend.jornada_aprox.to_numpy() == J + 1
        cu = cuotas[cuotas.partido_id.isin(pend.id[sig])].set_index("partido_id")
        for i in np.where(sig)[0]:
            pid = int(pend.id[i])
            if pid in cu.index and (cu.loc[pid, ["h", "d", "a"]].astype(float) > 1).all():
                m = _mercado(cu.loc[[pid]])[0]
                p[i] = predecir("M2", m[None], parametros=q)[0]
                fuente[i] = "v4_mercado"
                usos_v4 += 1
    pend[["p1", "pX", "p2"]] = p
    pend["fuente"] = fuente
    liga = Liga(div, equipos, jug[["local_id", "visitante_id", "gl", "gv"]], pend, rho_division(div), None)
    seed = _semilla(div, temp, J)
    res = liga.simular(n_sims, seed)
    # --- verdad: clasificación final real con los desempates oficiales
    fin = verificar.tabla_final(todo[["local_id", "visitante_id", "gl", "gv"]], np.random.default_rng(1))
    pos_final = {fin["equipos"][e]: k + 1 for k, e in enumerate(fin["orden"])}
    # --- referencias deterministas
    act = liga.tabla_actual(np.random.default_rng(0))
    orden_act = {liga.equipos[e]: k for k, e in enumerate(act["orden"])}
    exp_pts = np.zeros(n)
    for r in pend.itertuples(index=False):
        exp_pts[liga.idx[r.local_id]] += 3 * r.p1 + r.pX
        exp_pts[liga.idx[r.visitante_id]] += 3 * r.p2 + r.pX
    refa = exp_pts + act["pts"]
    refb = np.where(act["pj"] > 0, act["pts"] / np.maximum(act["pj"], 1), 0.0) * (2 * (n - 1))
    orden_a = sorted(range(n), key=lambda e: (-refa[e], orden_act[liga.equipos[e]]))
    orden_b = sorted(range(n), key=lambda e: (-refb[e], orden_act[liga.equipos[e]]))
    rank_a = {e: k + 1 for k, e in enumerate(orden_a)}
    rank_b = {e: k + 1 for k, e in enumerate(orden_b)}
    P = res.posiciones()
    eq_out = []
    suelo = 0.5 / n_sims
    for i, e in enumerate(liga.equipos):
        pf = pos_final[e]
        zonas = {}
        for zid, _, d, h, _t in ZONAS[div]:
            zonas[zid] = {"p": float(res.prob_zona(d, h)[i]), "y": int(d <= pf <= h),
                          "ref_a": int(d <= rank_a[i] <= h), "ref_b": int(d <= rank_b[i] <= h)}
        eq_out.append({"equipo": e, "pos_final": int(pf), "pts_actual": int(act["pts"][i]), "pj": int(act["pj"][i]),
                       "logp_pos": float(-np.log(max(P[i, pf - 1], suelo))), "zonas": zonas,
                       "pts_esp_sim": float(res.pts[:, i].mean()), "pts_esp_ref": float(refa[i]),
                       "pts_final_real": int(fin["pts"][fin["equipos"].index(e)])})
    return {"division": div, "temporada": temp, "J": J, "fecha_corte": str(fecha_corte), "n_equipos": n, "jugados": int(len(jug)),
            "pendientes": int(len(pend)), "fuentes_p": {k: int(v) for k, v in pd.Series(fuente).value_counts().items()},
            "m2_entrenamiento_n": int(n_ent), "m2_usado": bool(q is not None), "n_sims": n_sims, "semilla": seed,
            "empates_azar": int(res.empates_azar), "error_lambda": float(liga.error_lambda), "equipos": eq_out}


def ejecutar(divisiones, n_sims: int) -> None:
    from . import config
    config.preparar_rutas()
    import evaluar_historico_sp1_sp2 as ev
    DIR_CORTES.mkdir(parents=True, exist_ok=True)
    con = datos.conectar()
    hist = ev.load_spain()
    cuotas = _cuotas_bd(con)
    for temp in TEMPORADAS:
        for div in divisiones:
            for J in CORTES:
                ruta = _ruta(div, temp, J)
                if ruta.exists():
                    continue
                t0 = time.time()
                out = calcular_corte(con, hist, cuotas, div, temp, J, n_sims)
                tmp = ruta.with_suffix(".tmp")
                tmp.write_text(json.dumps(out, ensure_ascii=False) + "\n", encoding="utf-8")
                tmp.replace(ruta)
                print(f"{div} {temp} J{J}: {time.time() - t0:.0f} s", flush=True)


# ------------------------------------------------------------------ análisis e informe
def cargar_cortes() -> list[dict]:
    out = []
    for f in sorted(DIR_CORTES.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if "omitido" not in d:
            out.append(d)
    return out


def tabla_brier(cortes) -> pd.DataFrame:
    filas = []
    for c in cortes:
        for e in c["equipos"]:
            for zid, z in e["zonas"].items():
                filas.append({"division": c["division"], "temporada": c["temporada"], "J": c["J"], "zona": zid, "p": z["p"], "y": z["y"],
                              "ref_a": z["ref_a"], "ref_b": z["ref_b"]})
    d = pd.DataFrame(filas)
    d["b_sim"] = (d.p - d.y) ** 2
    d["b_a"] = (d.ref_a - d.y) ** 2
    d["b_b"] = (d.ref_b - d.y) ** 2
    return d


def agregado_por_temporada(d: pd.DataFrame) -> pd.DataFrame:
    """Brier medio por equipo y zona -> media por zona -> media entre zonas/divisiones/cortes, por temporada."""
    a = d.groupby(["temporada", "division", "J", "zona"])[["b_sim", "b_a", "b_b"]].mean()
    a = a.groupby(["temporada", "division", "J"]).mean()
    return a.groupby("temporada").mean()


def bootstrap_media(x: np.ndarray, n=10000, seed=20261115) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    m = len(x)
    medias = x[rng.integers(0, m, (n, m))].mean(1)
    return float(np.percentile(medias, 2.5)), float(np.percentile(medias, 97.5))


def veredicto(agg: pd.DataFrame) -> dict:
    out = {}
    for ref, col in (("a_puntos_esperados", "b_a"), ("b_proyeccion_lineal", "b_b")):
        delta = (agg.b_sim - agg[col]).to_numpy()
        lo, hi = bootstrap_media(delta)
        mejora = int((delta < 0).sum())
        no_peor = int((delta <= 0).sum())
        if hi < 0:
            v = "cumple (IC95 % excluye 0)"
        elif no_peor >= 10:
            v = "cumple (mínimo: no peor en >= 10 temporadas)"
        else:
            v = "NO cumple"
        out[ref] = {"delta_medio": float(delta.mean()), "ic95": [lo, hi], "temporadas_mejor": mejora, "temporadas_no_peor": no_peor,
                    "temporadas": int(len(delta)), "veredicto": v}
    out["global_cumple"] = all(v["veredicto"].startswith("cumple") for k, v in out.items() if k != "global_cumple")
    return out


def fiabilidad(d: pd.DataFrame, n_boot=2000, seed=20261115) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    d = d.copy()
    d["bin"] = pd.cut(d.p, BINS, right=False, labels=False)
    temps = sorted(d.temporada.unique())
    por_t = {t: d[d.temporada == t] for t in temps}
    filas = []
    for b in range(len(BINS) - 1):
        sub = d[d.bin == b]
        if not len(sub):
            continue
        boots = []
        for _ in range(n_boot):
            cuenta = pd.Series(rng.choice(temps, len(temps)))
            ys = np.concatenate([por_t[t].loc[por_t[t].bin == b, "y"].to_numpy() for t in cuenta])
            if len(ys):
                boots.append(ys.mean())
        filas.append({"tramo": f"[{BINS[b]:.2f}, {min(BINS[b + 1], 1):.2f})", "n": int(len(sub)), "p_media": float(sub.p.mean()),
                      "frecuencia": float(sub.y.mean()), "ic_lo": float(np.percentile(boots, 2.5)), "ic_hi": float(np.percentile(boots, 97.5))})
    return pd.DataFrame(filas)


def informe() -> str:
    cortes = cargar_cortes()
    if not cortes:
        raise RuntimeError("No hay cortes calculados: ejecuta python -m simulador.validar")
    d = tabla_brier(cortes)
    agg = agregado_por_temporada(d)
    ver = veredicto(agg)
    esperados = 2 * len(TEMPORADAS) * len(CORTES)
    L = ["# Validación retrospectiva del simulador de ligas", "",
         "Generado por `python -m simulador.validar --informe`; no editar a mano. Protocolo: `docs/protocolo_simulador.md` (sección 6).", "",
         "## 1. Qué se ha hecho", "",
         f"- Temporadas {TEMPORADAS[0]} a {TEMPORADAS[-1]} ({len(TEMPORADAS)}), Primera y Segunda, cortes tras las jornadas {', '.join(map(str, CORTES))}: "
         f"{len(cortes)} cortes calculados de {esperados} previstos; simulaciones por corte: {sorted({c['n_sims'] for c in cortes})}.",
         "- Información usada en cada corte: resultados con fecha <= fecha de corte (la fecha del último partido con `jornada_aprox` <= J de la BD); "
         "partidos pendientes = los de esa temporada con fecha posterior (el calendario real, tomado de `partidos`).",
         "- p de cada pendiente: **v2 reentrenado a la fecha de corte** (`predecir_v2.predecir`: Elo, forma y Poisson/DC con el estado a esa fecha; los modelos "
         "se ajustan con las temporadas completas anteriores). **v4_M2 solo en la jornada siguiente al corte** y solo si el partido tiene cuota media (Avg, apertura) "
         "en la BD; M2 se ajusta con las temporadas anteriores (SP1+SP2). Si hay menos de "
         f"{MIN_ENTRENAMIENTO_M2} partidos previos con cuota, no se usa v4 (solo v2). No se han usado las predicciones walk-forward.",
         "- **Optimismo declarado:** los parámetros de Elo v2 (`params_elo_v2.json`), los hiperparámetros de XGBoost y el rho de Dixon-Coles "
         "(`rho_dc_v2.json`, estimado con 2025/26) se fijaron con el histórico completo, incluidos los años que aquí se validan: ligera ventaja de información. "
         "Las cuotas de Football-Data no traen hora de captura (limitación ya conocida del mercado histórico). "
         "El playoff de ascenso no se valida (no hay en la BD quién ganó cada playoff); solo la clasificación de liga.",
         "- Referencias (sin entrenar nada con ellas): (a) puntos actuales + puntos esperados con las mismas p (sin ruido) y (b) proyección lineal de los puntos "
         "por partido jugado. Ambas dan una clasificación única, es decir, probabilidades 0/1 por zona (su Brier es la tasa de error de clasificación).",
         "- Métrica principal: Brier de las probabilidades de zona (SP1: título, Europa 1-7, descenso 18-20; SP2: ascenso 1-2, playoff 3-6, descenso 19-22), "
         "promediado por equipo, luego entre zonas, cortes y divisiones; una cifra por temporada. IC95 % por bootstrap sobre las temporadas.", "",
         "## 2. Brier agregado y comparación con las referencias", "",
         "| Referencia | Δ Brier medio (simulador - referencia) | IC95 % | Temporadas con mejora | Temporadas no peor | Veredicto |", "|---|---|---|---|---|---|"]
    for k in ("a_puntos_esperados", "b_proyeccion_lineal"):
        v = ver[k]
        L.append(f"| {k} | {v['delta_medio']:+.4f} | [{v['ic95'][0]:+.4f}, {v['ic95'][1]:+.4f}] | {v['temporadas_mejor']}/{v['temporadas']} | "
                 f"{v['temporadas_no_peor']}/{v['temporadas']} | {v['veredicto']} |")
    L += ["", f"Brier medio del simulador {agg.b_sim.mean():.4f}; referencia (a) {agg.b_a.mean():.4f}; referencia (b) {agg.b_b.mean():.4f}.", "",
          f"**Conclusión según el criterio del protocolo: {'CUMPLE' if ver['global_cumple'] else 'NO CUMPLE'}** "
          "(supera a ambas referencias en Brier agregado: IC95 % del Δ excluye 0 o, como mínimo, no peor en al menos 10 de las 14 temporadas).", ""]
    if not ver["global_cumple"]:
        L += ["Como el criterio no se cumple, el simulador se publica igualmente con este aviso (el contrato JSON no tiene campo para avisos: va en "
              "`outputs/simulacion_meta.json`, en la hoja Ayuda del Excel y aquí).", ""]
    L += ["## 3. Detalle por división, zona y corte", "", "| División | Zona | Brier simulador | Brier (a) | Brier (b) | Brier ingenuo (frecuencia de zona) |", "|---|---|---|---|---|---|"]
    for (dv, z), g in d.groupby(["division", "zona"]):
        base = g.y.mean()
        L.append(f"| {dv} | {z} | {g.b_sim.mean():.4f} | {g.b_a.mean():.4f} | {g.b_b.mean():.4f} | {((base - g.y) ** 2).mean():.4f} |")
    L += ["", "| División | Corte (jornada) | Brier simulador | Brier (a) | Brier (b) |", "|---|---|---|---|---|"]
    for (dv, j), g in d.groupby(["division", "J"]):
        L.append(f"| {dv} | {j} | {g.b_sim.mean():.4f} | {g.b_a.mean():.4f} | {g.b_b.mean():.4f} |")
    L += ["", "### Brier agregado por temporada", "", "| Temporada | Simulador | (a) | (b) | Δ vs (a) | Δ vs (b) |", "|---|---|---|---|---|---|"]
    for t, r in agg.iterrows():
        L.append(f"| {t} | {r.b_sim:.4f} | {r.b_a:.4f} | {r.b_b:.4f} | {r.b_sim - r.b_a:+.4f} | {r.b_sim - r.b_b:+.4f} |")
    ll = pd.DataFrame([{"division": c["division"], "J": c["J"], "temporada": c["temporada"], "ll": np.mean([e["logp_pos"] for e in c["equipos"]]),
                        "unif": np.log(c["n_equipos"])} for c in cortes])
    L += ["", "## 4. Log loss de la posición final exacta", "",
          "Simulador frente a una distribución uniforme sobre los puestos (suelo de probabilidad = 0,5 / nº de simulaciones).", "",
          "| División | Corte | Log loss simulador | Log loss uniforme |", "|---|---|---|---|"]
    for (dv, j), g in ll.groupby(["division", "J"]):
        L.append(f"| {dv} | {j} | {g.ll.mean():.3f} | {g.unif.mean():.3f} |")
    fb = fiabilidad(d)
    L += ["", "## 5. Fiabilidad (todas las zonas, divisiones y cortes)", "",
          "Frecuencia observada por tramo de probabilidad prevista; IC95 % por bootstrap de temporadas.", "",
          "| Tramo de p | n | p media prevista | Frecuencia observada | IC95 % |", "|---|---|---|---|---|"]
    for r in fb.itertuples():
        L.append(f"| {r.tramo} | {r.n} | {r.p_media:.3f} | {r.frecuencia:.3f} | [{r.ic_lo:.3f}, {r.ic_hi:.3f}] |")
    pe = pd.DataFrame([{"division": c["division"], "J": c["J"], "err_sim": np.mean([abs(e["pts_esp_sim"] - e["pts_final_real"]) for e in c["equipos"]]),
                        "err_ref": np.mean([abs(e["pts_esp_ref"] - e["pts_final_real"]) for e in c["equipos"]])} for c in cortes])
    L += ["", "## 6. Puntos esperados al final frente a los reales (error absoluto medio por equipo)", "",
          "| División | Corte | Simulador (media de simulaciones) | Referencia (a) |", "|---|---|---|---|"]
    for (dv, j), g in pe.groupby(["division", "J"]):
        L.append(f"| {dv} | {j} | {g.err_sim.mean():.2f} | {g.err_ref.mean():.2f} |")
    fu = pd.DataFrame([{"division": c["division"], "v2": c["fuentes_p"].get("v2", 0), "v4": c["fuentes_p"].get("v4_mercado", 0), "m2": c["m2_usado"],
                        "azar": c["empates_azar"], "err": c["error_lambda"]} for c in cortes])
    L += ["", "## 7. Auditoría de entradas", "",
          f"- Partidos pendientes con p de v2: {int(fu.v2.sum())}; con p de v4_M2: {int(fu.v4.sum())}; cortes con M2 disponible: {int(fu.m2.sum())} de {len(fu)}.",
          f"- Empates residuales rotos al azar en las simulaciones (total de los cortes): {int(fu.azar.sum())}.",
          f"- Error máximo de calibración de las tasas Poisson respecto de p(1X2): {fu.err.max():.2e}.", ""]
    try:
        vd = verificar.comparar(datos.conectar())
        L += ["## 8. Desempates frente a clasificaciones reales", "",
              f"Detalle en `docs/simulador/verificacion_desempates.md`: {int((vd.n_distintos == 0).sum())} de {len(vd)} clasificaciones finales 2009/10-2025/26 "
              f"idénticas puesto a puesto (pts, GF, GC); las {int((vd.n_distintos > 0).sum())} restantes se listan allí con su causa.", ""]
    except Exception as e:  # noqa: BLE001
        L += ["## 8. Desempates", "", f"No se pudo recalcular el contraste ({type(e).__name__}); ver `docs/simulador/verificacion_desempates.md`.", ""]
    L += ["## 9. Playoff de ascenso de Segunda (reglas verificadas)", "",
          "Fuente: laliga.com, noticia «¿Quiénes juegan el play-off de ascenso?» (temporada 2025/26): participan del 3.º al 6.º; semifinales 3.º-6.º y 4.º-5.º; "
          "eliminatorias a ida y vuelta, la ida en el campo del peor clasificado de liga y la vuelta en el del mejor; final entre los ganadores con factor campo para "
          "el mejor clasificado; los goles fuera de casa no valen doble (eliminados en 2022) y no hay penaltis; si el global sigue empatado tras la prórroga de 30 minutos "
          "pasa el mejor clasificado de la liga regular. Segunda fuente (goal.com, eliminatoria Eibar-Oviedo): confirma prórroga de dos tiempos de 15' y que, si persiste el "
          "empate, pasa el mejor clasificado. **Desviación respecto del texto del protocolo** (que decía «eliminatoria única»): la fuente oficial dice ida y vuelta; se ha seguido la fuente. "
          "La prórroga se simula con las tasas de goles del partido de vuelta divididas entre 3 (30' de 90'). No hay validación retrospectiva del playoff.", ""]
    txt = "\n".join(L) + "\n"
    estado = (f"Validación retrospectiva: {'cumple' if ver['global_cumple'] else 'NO cumple'} el criterio del protocolo frente a las dos referencias "
              f"(Δ Brier vs (a) {ver['a_puntos_esperados']['delta_medio']:+.4f}, vs (b) {ver['b_proyeccion_lineal']['delta_medio']:+.4f}); ver docs/simulador/validacion_simulador.md.")
    RESUMEN_VALIDACION.parent.mkdir(parents=True, exist_ok=True)
    RESUMEN_VALIDACION.write_text(json.dumps({"veredicto": ver, "texto_estado": estado, "cortes": len(cortes), "previstos": esperados},
                                             ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return txt


def main(argv=None) -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--division", choices=("SP1", "SP2", "todas"), default="todas")
    ap.add_argument("--sims", type=int, default=N_SIMS)
    ap.add_argument("--informe", action="store_true", help="solo regenerar el informe con los cortes ya calculados")
    a = ap.parse_args(argv)
    if not a.informe:
        ejecutar(["SP1", "SP2"] if a.division == "todas" else [a.division], a.sims)
    else:
        INFORME_VALIDACION.parent.mkdir(parents=True, exist_ok=True)
        INFORME_VALIDACION.write_text(informe(), encoding="utf-8")
        print("Escrito", INFORME_VALIDACION)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
