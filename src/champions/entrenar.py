"""Ajuste y evaluación del Elo europeo (protocolo, secciones 4 y 6): elige `ancla`, mide log loss de Champions frente a frecuencias base.

Selección 2009/10-2022/23 (se elige la `ancla` de la rejilla con menor log loss medio de Champions, en walk-forward por temporada);
confirmación 2023/24-2025/26 con ese valor sin tocarlo. La rejilla es fija y de un solo parámetro (config.ANCLA_REJILLA).
Se evalúan los partidos de la fase principal (grupos, fase de liga y eliminatorias); los de las previas entran en el Elo y en el ajuste de p.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import config as C
from . import datos as D
from . import elo as E
from . import modelo_partido as M


@dataclass
class Entrada:
    partidos: pd.DataFrame        # tabla única cronológica (elo.unir_partidos)
    champions: pd.DataFrame       # tabla de Champions (con `fila`)
    liga_de_club: dict
    alias: dict
    wiki_df: pd.DataFrame | None = None


def cargar_entrada(con, alias: dict, wiki_df: pd.DataFrame | None, hasta=None) -> Entrada:
    """`hasta`: fecha límite (inclusive) de todos los partidos, para reconstruir cómo estaba el Elo en una jornada pasada."""
    ligas = D.ligas_nacionales(alias)
    esp = D.liga_espanola(con)
    ch = D.champions_bd(con)
    if hasta is not None:
        hasta = pd.Timestamp(hasta)
        ligas, esp, ch = (x[x.fecha <= hasta] for x in (ligas, esp, ch))
    partidos, ch_tabla = E.unir_partidos(ligas, esp, ch, wiki_df)
    liga_de_club = {}
    for liga, g in pd.concat([ligas, esp]).groupby("liga"):
        pais = E.PAIS_DE_LIGA[liga]
        for c in set(g.local) | set(g.visitante):
            liga_de_club.setdefault(c, pais)
    return Entrada(partidos, ch_tabla, liga_de_club, alias, wiki_df)


def _resultado(df: pd.DataFrame) -> np.ndarray:
    return np.where(df.gl > df.gv, 0, np.where(df.gl == df.gv, 1, 2))


def tabla_evaluacion(ent: Entrada, est: E.Estado) -> pd.DataFrame:
    """Un renglón por partido europeo con Elo previo, diferencia d, resultado y marcas de temporada y fase."""
    pre = E.tabla_prepartido(est)
    ch = ent.champions.join(pre, how="inner")
    ch["d"] = (ch.elo_local - ch.elo_visitante) / 400.0
    ch["y"] = _resultado(ch)
    ch["principal"] = ch.fase.isin(["grupos", "liga", "eliminatoria"])
    return ch


def walk_forward(ch: pd.DataFrame, temporadas: list[str]) -> pd.DataFrame:
    """Predicción de cada partido principal de las temporadas dadas con un ajuste hecho solo con temporadas anteriores."""
    salida = []
    for s in temporadas:
        ajuste = ch[(ch.temporada < s) & (~ch.neutral)]
        theta = M.ajustar(ajuste.d.to_numpy(), ajuste.y.to_numpy())
        base = np.bincount(ajuste.y.to_numpy(), minlength=3) / max(len(ajuste), 1) if len(ajuste) else np.array([0.45, 0.25, 0.30])
        ev = ch[(ch.temporada == s) & ch.principal].copy()
        if ev.empty:
            continue
        p = M.predecir(theta, ev.d.to_numpy(), ev.neutral.to_numpy())
        ev[["p1", "pX", "p2"]] = p
        ev[["b1", "bX", "b2"]] = base
        salida.append(ev)
    return pd.concat(salida) if salida else pd.DataFrame()


def logloss(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    return -np.log(np.maximum(p[np.arange(len(y)), y], 1e-12))


def metricas(wf: pd.DataFrame, desde: str, hasta: str) -> dict:
    sel = wf[(wf.temporada >= desde) & (wf.temporada <= hasta)]
    if sel.empty:
        return {"n": 0}
    y = sel.y.to_numpy()
    ll_m = logloss(sel[["p1", "pX", "p2"]].to_numpy(), y)
    ll_b = logloss(sel[["b1", "bX", "b2"]].to_numpy(), y)
    por_temp = pd.DataFrame({"temporada": sel.temporada.to_numpy(), "dif": ll_m - ll_b}).groupby("temporada").dif.mean()
    return {"n": int(len(sel)), "logloss_elo": float(ll_m.mean()), "logloss_frecuencias": float(ll_b.mean()),
            "delta": float((ll_m - ll_b).mean()), "temporadas_mejor": int((por_temp < 0).sum()), "temporadas": int(len(por_temp)),
            "delta_por_temporada": {k: float(v) for k, v in por_temp.items()},
            "acierto_elo": float((sel[["p1", "pX", "p2"]].to_numpy().argmax(1) == y).mean()),
            "acierto_frecuencias": float((sel[["b1", "bX", "b2"]].to_numpy().argmax(1) == y).mean())}


def temporadas_entre(desde: str, hasta: str) -> list[str]:
    y0, y1 = int(desde[:4]), int(hasta[:4])
    return [f"{y}-{(y + 1) % 100:02d}" for y in range(y0, y1 + 1)]


def elegir_ancla(ent: Entrada, rejilla=C.ANCLA_REJILLA, progreso=print) -> dict:
    """Recorre la rejilla; devuelve {'ancla', 'rejilla': {ancla: métricas de selección}, 'seleccion', 'confirmacion'}."""
    res = {}
    todas = temporadas_entre(C.SELECCION[0], C.CONFIRMACION[1])
    for a in rejilla:
        t0 = time.time()
        est = E.construir(ent.partidos, a, liga_de_club=ent.liga_de_club)
        ch = tabla_evaluacion(ent, est)
        wf = walk_forward(ch, todas)
        res[a] = {"seleccion": metricas(wf, *C.SELECCION), "confirmacion": metricas(wf, *C.CONFIRMACION)}
        progreso(f"  ancla {a}: log loss selección {res[a]['seleccion']['logloss_elo']:.4f} "
                 f"(frecuencias {res[a]['seleccion']['logloss_frecuencias']:.4f}) [{time.time() - t0:.0f} s]")
    mejor = min(rejilla, key=lambda a: res[a]["seleccion"]["logloss_elo"])
    return {"ancla": mejor, "rejilla": {str(a): v for a, v in res.items()},
            "seleccion": res[mejor]["seleccion"], "confirmacion": res[mejor]["confirmacion"]}


def guardar_json(ruta, doc) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, ruta)


def cargar_ancla() -> float:
    """Ancla fijada en la selección (data/champions/elo_europeo_params.json). Falla si todavía no se ha ejecutado `python -m champions.entrenar`."""
    if not C.ELO_PARAMS_JSON.exists():
        raise FileNotFoundError(f"Falta {C.ELO_PARAMS_JSON}: ejecuta `python -m champions.entrenar` una vez.")
    return float(json.loads(C.ELO_PARAMS_JSON.read_text(encoding="utf-8"))["ancla"])


# ------------------------------------------------------------------ informe y ejecución
def _fmt(x, nd=4):
    return f"{x:.{nd}f}".replace(".", ",")


def informe_elo(r: dict, tabla: pd.DataFrame, avisos: list, n_sin_liga: int) -> str:
    L = ["# Elo europeo propio: ajuste del ancla y evaluación en la Champions", "",
         "Informe generado por `python -m champions.entrenar` (src/champions/entrenar.py). No editar a mano.", "",
         f"Rejilla del único parámetro (`ancla`, fija): {', '.join(str(a) for a in C.ANCLA_REJILLA)}. Selección {C.SELECCION[0]} a {C.SELECCION[1]}; "
         f"confirmación {C.CONFIRMACION[0]} a {C.CONFIRMACION[1]} con el valor elegido, sin tocarlo.", "",
         "Nota de proceso: la rejilla inicial llegaba a 0,4 y el óptimo de la selección estaba en el borde; se amplió una vez (0,7 y 1,0). "
         "Antes de ampliarla ya se había visto la métrica de confirmación del valor 0,4; la decisión de ampliar se tomó por el borde de la selección, no por la confirmación.", "",
         "## Log loss de los partidos de Champions (fase principal) con el Elo frente a frecuencias base, walk-forward", "",
         "| ancla | log loss Elo (selección) | log loss frecuencias (selección) | Δ |", "|---|---|---|---|"]
    for a, v in r["rejilla"].items():
        s = v["seleccion"]
        L.append(f"| {a} | {_fmt(s['logloss_elo'])} | {_fmt(s['logloss_frecuencias'])} | {_fmt(s['delta'])} |")
    L += ["", f"Ancla elegida con la selección: **{r['ancla']}**.", "",
          "| periodo | partidos | log loss Elo | log loss frecuencias | Δ | temporadas con mejora | acierto Elo | acierto frecuencias |", "|---|---|---|---|---|---|---|---|"]
    for nom, m in (("selección", r["seleccion"]), ("confirmación (ciega)", r["confirmacion"])):
        L.append(f"| {nom} | {m['n']} | {_fmt(m['logloss_elo'])} | {_fmt(m['logloss_frecuencias'])} | {_fmt(m['delta'])} | "
                 f"{m['temporadas_mejor']}/{m['temporadas']} | {_fmt(100 * m['acierto_elo'], 1)} % | {_fmt(100 * m['acierto_frecuencias'], 1)} % |")
    L += ["", "Δ negativo = el Elo mejora a las frecuencias. La p(1X2) se calibra para cada temporada solo con partidos europeos de temporadas anteriores (desde 2008/09).", ""]
    L += [f"## Clubes sin liga", "", f"Clubes en la tabla de Elo tratados como «sin liga» (solo se mueven con partidos europeos): {n_sin_liga}. "
          "Su Elo es más incierto: parten 60 puntos por debajo de la media de las ligas y no tienen partidos de liga que los corrijan.", ""]
    if avisos:
        L += ["## Avisos", ""] + [f"- {a}" for a in avisos] + [""]
    top = tabla.head(15)
    L += ["## Elo efectivo actual, 15 primeros clubes", "", "| club | Elo | liga | partidos europeos |", "|---|---|---|---|"]
    for t in top.itertuples():
        L.append(f"| {t.club} | {t.elo:.0f} | {t.liga} | {t.partidos_europeos} |")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    import sys
    from . import wikipedia as W
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    con = D.conectar()
    alias = D.cargar_alias()
    texto, _ = __import__("champions.descarga", fromlist=["x"]).descargar_wikipedia(sin_red=True)
    mapa = D.resolver_clubes(W.equipos(texto), alias, con)
    wiki_df = D.wiki_a_dataframe(W.partidos(texto), mapa)
    ent = cargar_entrada(con, alias, wiki_df)
    print("Elegir ancla (rejilla fija)...")
    r = elegir_ancla(ent)
    a = r["ancla"]
    est = E.construir(ent.partidos, a, liga_de_club=ent.liga_de_club)
    ch = tabla_evaluacion(ent, est)
    tabla = E.tabla_actual(est)
    avisos = []
    paises = set(C.LIGAS.values()) | {"ESP"}
    nombres_bd = D.claves_bd(con)
    sin = [c for c in tabla[tabla.sin_liga].club if c.split("|")[-1] in paises]
    if sin:
        avisos.append("Clubes de países con liga en Football-Data tratados como «sin liga» (falta alias o nunca jugaron la liga): " + ", ".join(sorted(sin)))
    C.DIR_DATOS.mkdir(parents=True, exist_ok=True)
    guardar_json(C.ELO_PARAMS_JSON, {"ancla": a, "rejilla": list(C.ANCLA_REJILLA), "seleccion": list(C.SELECCION), "confirmacion": list(C.CONFIRMACION),
                                      "elo": {"k": C.ELO_K, "hfa": C.ELO_HFA, "ofs_nuevo": C.ELO_OFS_NUEVO, "ofs_sin_liga": C.ELO_OFS_SIN_LIGA}})
    guardar_json(C.ELO_METRICAS_JSON, r)
    tabla.to_csv(C.ELO_ACTUAL_CSV, index=False, encoding="utf-8")
    cols = ["temporada", "fecha", "fase", "ronda", "local", "visitante", "gl", "gv", "elo_local", "elo_visitante"]
    ch[cols].round({"elo_local": 1, "elo_visitante": 1}).to_csv(C.ELO_PARTIDOS_CSV, index=False, encoding="utf-8")
    C.INFORME_ELO.parent.mkdir(parents=True, exist_ok=True)
    C.INFORME_ELO.write_text(informe_elo(r, tabla, avisos, int(tabla.sin_liga.sum())), encoding="utf-8")
    print(f"ancla = {a}; informe {C.INFORME_ELO}")
    for av in avisos:
        print("AVISO:", av)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
