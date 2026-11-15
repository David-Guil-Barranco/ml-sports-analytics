"""Candidatos de corrección del Elo europeo (desviación autorizada 15/11/2026; protocolo `docs/protocolo_elo_europeo_v2.md`).

Lista cerrada y criterios fijados antes de ejecutar (la huella del protocolo se guarda en los resultados).
Uso (desde la raíz, con PYTHONPATH=src):
    python -m champions.candidatos_elo seleccion      # 2009/10-2022/23; escribe data/champions/elo_candidatos/seleccion.json
    python -m champions.candidatos_elo confirmacion   # UNA vez, 2023/24-2025/26; se niega si ya existe confirmacion.json
    python -m champions.candidatos_elo informe        # sección para docs/champions/elo_europeo.md
"""
from __future__ import annotations

import hashlib
import json
import sys

import numpy as np
import pandas as pd

from . import config as C
from . import datos as D
from . import elo as E
from . import entrenar as T

DIR = C.DIR_DATOS / "elo_candidatos"
SELECCION_JSON = DIR / "seleccion.json"
CONFIRMACION_JSON = DIR / "confirmacion.json"
PROTOCOLO = C.ROOT / "docs/protocolo_elo_europeo_v2.md"
ANCLAS = (0.2, 0.4, 0.7)
ANCLA_PRODUCCION = 0.4
N_BOOT = 10000
SEMILLA_BOOT = 20261115

CANDIDATOS = {
    "E0": {},
    "R90": {"rho_interno": 0.9}, "R80": {"rho_interno": 0.8}, "R70": {"rho_interno": 0.7},
    "O90": {"rho_offset": 0.9}, "O70": {"rho_offset": 0.7},
    "K10": {"k": 10.0}, "M20": {"k": 20.0, "margen": False},
}
FAMILIAS = {"R": ("R90", "R80", "R70"), "O": ("O90", "O70"), "K": ("K10", "M20")}


def huella_protocolo() -> str:
    return hashlib.sha256(PROTOCOLO.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


def preparar_entrada() -> T.Entrada:
    from . import descarga as DS
    from . import wikipedia as W
    con = D.conectar()
    alias = D.cargar_alias()
    texto, _ = DS.descargar_wikipedia(sin_red=True)
    mapa = D.resolver_clubes(W.equipos(texto), alias, con)
    return T.cargar_entrada(con, alias, D.wiki_a_dataframe(W.partidos(texto), mapa))


def predicciones(ent: T.Entrada, kwargs: dict, ancla: float, temporadas: list[str]) -> pd.DataFrame:
    est = E.construir(ent.partidos, ancla, liga_de_club=ent.liga_de_club, **kwargs)
    return T.walk_forward(T.tabla_evaluacion(ent, est), temporadas)


def ece(p: np.ndarray, y: np.ndarray, grupos: int = 10) -> float:
    """Error de calibración esperado de las tres probabilidades agrupadas (grupos de igual tamaño por probabilidad)."""
    pp = p.ravel()
    ii = (y[:, None] == np.arange(3)[None, :]).ravel().astype(float)
    orden = np.argsort(pp, kind="stable")
    tot = 0.0
    for idx in np.array_split(orden, grupos):
        tot += len(idx) * abs(pp[idx].mean() - ii[idx].mean())
    return float(tot / len(pp))


def evaluar_seleccion() -> dict:
    ent = preparar_entrada()
    tem = T.temporadas_entre(*C.SELECCION)
    res: dict = {}

    def correr(cid: str, kw: dict) -> None:
        res[cid] = {"parametros": kw, "anclas": {}}
        for a in ANCLAS:
            wf = predicciones(ent, kw, a, tem)
            m = T.metricas(wf, *C.SELECCION)
            res[cid]["anclas"][str(a)] = {"logloss": m["logloss_elo"], "delta_vs_frecuencias": m["delta"], "n": m["n"],
                                          "temporadas_mejor_que_frecuencias": m["temporadas_mejor"]}
            print(f"  {cid} ancla {a}: {m['logloss_elo']:.4f}", flush=True)

    for cid, kw in CANDIDATOS.items():
        correr(cid, kw)
    mejor = {cid: min(v["anclas"], key=lambda a: v["anclas"][a]["logloss"]) for cid, v in res.items()}
    ref = res["E0"]["anclas"][mejor["E0"]]["logloss"]
    ganadores = {}
    for fam, ids in FAMILIAS.items():
        g = min(ids, key=lambda c: res[c]["anclas"][mejor[c]]["logloss"])
        if res[g]["anclas"][mejor[g]]["logloss"] < ref:
            ganadores[fam] = g
    if ganadores:
        kw = {}
        for g in ganadores.values():
            kw.update(CANDIDATOS[g])
        CANDIDATOS["COMB"] = kw
        correr("COMB", kw)
        mejor["COMB"] = min(res["COMB"]["anclas"], key=lambda a: res["COMB"]["anclas"][a]["logloss"])
    par = min(((c, mejor[c]) for c in res), key=lambda t: res[t[0]]["anclas"][t[1]]["logloss"])
    return {"huella_protocolo": huella_protocolo(), "periodo": list(C.SELECCION), "candidatos": res, "mejor_ancla": mejor,
            "referencia_e0_mejor_ancla": mejor["E0"], "ganadores_por_familia": ganadores,
            "elegido": {"candidato": par[0], "ancla": float(par[1]), "parametros": res[par[0]]["parametros"]}}


def _bootstrap(dif: np.ndarray, temp: np.ndarray, bloque: np.ndarray, rng) -> tuple[float, float]:
    """IC95 % de la media de `dif` con bootstrap de bloques (temporada, fecha), estratificado por temporada."""
    estratos = []
    for s in np.unique(temp):
        m = temp == s
        b = pd.DataFrame({"dif": dif[m], "b": bloque[m]}).groupby("b").dif.agg(["sum", "count"])
        estratos.append((b["sum"].to_numpy(), b["count"].to_numpy()))
    total = sum(c.sum() for _, c in estratos)
    medias = np.empty(N_BOOT)
    for i in range(N_BOOT):
        num = 0.0
        for s, c in estratos:
            k = rng.integers(0, len(s), len(s))
            num += s[k].sum()
        medias[i] = num / total
    return float(np.percentile(medias, 2.5)), float(np.percentile(medias, 97.5))


def evaluar_confirmacion() -> dict:
    if CONFIRMACION_JSON.exists():
        raise SystemExit(f"Ya existe {CONFIRMACION_JSON}: la confirmación ciega se ejecuta una sola vez.")
    sel = json.loads(SELECCION_JSON.read_text(encoding="utf-8"))
    if sel["huella_protocolo"] != huella_protocolo():
        raise SystemExit("El protocolo ha cambiado desde la selección.")
    el = sel["elegido"]
    ent = preparar_entrada()
    tem = T.temporadas_entre(*C.CONFIRMACION)
    base = predicciones(ent, {}, ANCLA_PRODUCCION, tem)
    out = {"huella_protocolo": sel["huella_protocolo"], "periodo": list(C.CONFIRMACION), "elegido": el, "referencia": {"candidato": "E0", "ancla": ANCLA_PRODUCCION}}
    if el["candidato"] == "E0" and abs(el["ancla"] - ANCLA_PRODUCCION) < 1e-12:
        out.update({"adopcion": "ninguna", "motivo": "El mejor par de la selección es el Elo vigente (E0, ancla 0,4): no hay nada que confirmar."})
        T.guardar_json(CONFIRMACION_JSON, out)
        return out
    cand = predicciones(ent, el["parametros"], el["ancla"], tem)
    cand = cand.loc[base.index]
    y = base.y.to_numpy()
    llb = T.logloss(base[["p1", "pX", "p2"]].to_numpy(), y)
    llc = T.logloss(cand[["p1", "pX", "p2"]].to_numpy(), y)
    dif = llc - llb
    rng = np.random.default_rng(SEMILLA_BOOT)
    bloque = (base.temporada + "|" + base.fecha.astype(str)).to_numpy()
    lo, hi = _bootstrap(dif, base.temporada.to_numpy(), bloque, rng)
    por_t = pd.DataFrame({"t": base.temporada.to_numpy(), "d": dif}).groupby("t").d.mean()
    e_b, e_c = ece(base[["p1", "pX", "p2"]].to_numpy(), y), ece(cand[["p1", "pX", "p2"]].to_numpy(), y)
    plena = dif.mean() < 0 and hi < 0 and int((por_t < 0).sum()) >= 2
    calib = (dif.mean() <= 0) and hi <= 0.003 and e_c < e_b
    out.update({"n": int(len(dif)), "logloss_referencia": float(llb.mean()), "logloss_candidato": float(llc.mean()),
                "delta_medio": float(dif.mean()), "ic95": [lo, hi], "delta_por_temporada": {k: float(v) for k, v in por_t.items()},
                "temporadas_mejor": int((por_t < 0).sum()), "ece_referencia": e_b, "ece_candidato": e_c,
                "adopcion": "plena" if plena else "calibracion" if calib else "ninguna"})
    T.guardar_json(CONFIRMACION_JSON, out)
    return out


def _f(x, nd=4):
    return f"{x:.{nd}f}".replace(".", ",")


def seccion_informe() -> str:
    """Sección del informe `elo_europeo.md` (generada; no editar a mano)."""
    if not SELECCION_JSON.exists():
        return ""
    s = json.loads(SELECCION_JSON.read_text(encoding="utf-8"))
    L = ["", "## Corrección del Elo europeo (desviación autorizada por David el 15/11/2026)", "",
         "Protocolo: `docs/protocolo_elo_europeo_v2.md` (fijado antes de ejecutar; huella `" + s["huella_protocolo"] + "`). Auditoría previa: `docs/champions/auditoria_elo.md`. "
         "Antes de decidir se vio la auditoría (top-25, desplazamientos, comparación con el rating de mercado, dispersión por temporada, fiabilidad) y la pista pública de probabilidades de campeón, que no se usó como objetivo ni en ningún criterio; "
         "no se había visto ningún resultado de los candidatos.", "",
         f"### Selección {s['periodo'][0]} a {s['periodo'][1]} (log loss medio de los partidos de Champions, walk-forward)", "",
         "| candidato | cambio | ancla 0,2 | ancla 0,4 | ancla 0,7 | mejor ancla |", "|---|---|---|---|---|---|"]
    for cid, v in s["candidatos"].items():
        cambio = ", ".join(f"{k} = {x}" for k, x in v["parametros"].items()) or "ninguno (Elo vigente)"
        L.append(f"| {cid} | {cambio} | " + " | ".join(_f(v["anclas"][str(a)]["logloss"]) for a in ANCLAS) + f" | {str(s['mejor_ancla'][cid]).replace('.', ',')} |")
    L += ["", f"Ganadores por familia (los que mejoran a E0 en la selección): {', '.join(f'{k}: {v}' for k, v in s['ganadores_por_familia'].items()) or 'ninguno'}.",
          f"Par elegido por la selección: **{s['elegido']['candidato']}** con ancla {str(s['elegido']['ancla']).replace('.', ',')}.", ""]
    if CONFIRMACION_JSON.exists():
        c = json.loads(CONFIRMACION_JSON.read_text(encoding="utf-8"))
        L += [f"### Confirmación ciega {c['periodo'][0]} a {c['periodo'][1]} (una sola ejecución)", ""]
        if "motivo" in c:
            L += [c["motivo"], ""]
        else:
            L += [f"Partidos: {c['n']}. Log loss del Elo vigente (E0, ancla 0,4): {_f(c['logloss_referencia'])}; del candidato: {_f(c['logloss_candidato'])}. "
                  f"Δ medio = {_f(c['delta_medio'])}; IC95 % (bootstrap emparejado de bloques temporada-fecha, {N_BOOT} remuestreos) [{_f(c['ic95'][0])}, {_f(c['ic95'][1])}]; "
                  f"mejora en {c['temporadas_mejor']}/{len(c['delta_por_temporada'])} temporadas ("
                  + ", ".join(f"{k}: {_f(v)}" for k, v in c["delta_por_temporada"].items()) + "). "
                  f"Error de calibración esperado (10 grupos): E0 {_f(c['ece_referencia'])}, candidato {_f(c['ece_candidato'])}. "
                  "Con solo 3 temporadas un IC95 % por temporada no tiene potencia; se usa el de bloques.", ""]
        L += [f"**Resultado según el criterio del protocolo: adopción «{c['adopcion']}».**", ""]
        if c["adopcion"] == "ninguna":
            L += ["Por tanto el modelo NO cambia: el Elo vigente (versión 1, ancla 0,4) sigue en producción y las probabilidades del simulador no varían. "
                  "El candidato elegido (K más baja) mejora a E0 en las tres temporadas de confirmación, pero el intervalo incluye 0 y la calibración no mejora; "
                  "no se cambia un modelo por una mejora que no se distingue del ruido.", ""]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    a = (argv if argv is not None else sys.argv[1:]) or ["seleccion"]
    DIR.mkdir(parents=True, exist_ok=True)
    if a[0] == "seleccion":
        r = evaluar_seleccion()
        T.guardar_json(SELECCION_JSON, r)
        print("elegido:", r["elegido"])
    elif a[0] == "confirmacion":
        r = evaluar_confirmacion()
        print({k: v for k, v in r.items() if k != "elegido"})
    elif a[0] == "informe":
        print(seccion_informe())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
