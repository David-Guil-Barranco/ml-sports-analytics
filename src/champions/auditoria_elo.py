"""Auditoría del Elo europeo (15/11/2026): compara el Elo con un rating de mercado por club y revisa sus posibles inflaciones.

Genera `docs/champions/auditoria_elo.md` (no editar a mano). `python -m champions.auditoria_elo` (desde la raíz, PYTHONPATH=src).
Rating de mercado: por liga, mínimos cuadrados de 400·log10(E/(1-E)) = r_local - r_visitante + h, con E = pH + pD/2 de las cuotas `Avg`
(o B365 si no hay `Avg`) sin margen (normalización proporcional). Solo da fuerza relativa DENTRO de cada liga (no hay cuotas entre ligas).
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from . import candidatos_elo as CA
from . import config as C
from . import elo as E
from . import entrenar as T
from . import modelo_partido as M

TEMPORADAS_MERCADO_ACTUAL = ("2025-26", "2026-27")
SALIDA = C.ROOT / "docs/champions/auditoria_elo.md"
DESTACADOS = ["arsenal|ENG", "manchester city|ENG", "liverpool|ENG", "bayern munchen|GER", "borussia dortmund|GER", "paris saint germain|FRA",
              "Barcelona|ESP", "Real Madrid|ESP", "Ath Madrid|ESP", "inter|ITA", "sl benfica|POR", "sporting cp|POR"]


def cargar_cuotas(alias: dict, temporadas: list[str]) -> pd.DataFrame:
    out = []
    for t in temporadas:
        a = t[2:4] + t[5:7]
        for liga in list(C.LIGAS) + ["SP1"]:
            if liga == "SP1":
                cand = [C.ROOT / f"data/laliga/SP1_{a}.csv", C.ROOT / f"data/laliga/SP1_{t[2:4]}-{t[5:7]}.csv"]
                if t == "2026-27":
                    cand = [C.ROOT / "data/laliga/SP1_26-27_football-data.csv"]
            else:
                cand = [C.DIR_LIGAS / f"{liga}_{a}.csv"]
            r = next((c for c in cand if c.exists()), None)
            if r is None:
                continue
            df = None
            for enc in ("utf-8-sig", "latin-1"):
                try:
                    df = pd.read_csv(r, encoding=enc, on_bad_lines="skip")
                    break
                except UnicodeDecodeError:
                    continue
            cols = next((c for c in (["AvgH", "AvgD", "AvgA"], ["B365H", "B365D", "B365A"]) if all(x in df for x in c)), None)
            if cols is None:
                continue
            df = df.dropna(subset=["HomeTeam", "AwayTeam", "Date"] + cols)
            q = 1 / df[cols].to_numpy(float)
            q = q / q.sum(1, keepdims=True)
            mapa = alias.get("football_data", {}).get(liga, {}) if liga != "SP1" else {}

            def k(n, liga=liga, mapa=mapa):
                n = str(n).strip()
                return n + "|ESP" if liga == "SP1" else mapa.get(n, f"{liga}:{n}")

            out.append(pd.DataFrame({"fecha": pd.to_datetime(df.Date, dayfirst=True, format="mixed", errors="coerce"), "temporada": t, "liga": liga,
                                     "local": [k(x) for x in df.HomeTeam], "visitante": [k(x) for x in df.AwayTeam], "pH": q[:, 0], "pD": q[:, 1], "pA": q[:, 2]}))
    return pd.concat(out, ignore_index=True).dropna(subset=["fecha"])


def rating_mercado(o: pd.DataFrame) -> dict:
    res = {}
    for liga, g in o.groupby("liga"):
        cl = sorted(set(g.local) | set(g.visitante))
        ix = {c: i for i, c in enumerate(cl)}
        e = g.pH + 0.5 * g.pD
        y = 400 * np.log10(e / (1 - e))
        X = np.zeros((len(g), len(cl) + 1))
        for j, (l, v) in enumerate(zip(g.local, g.visitante)):
            X[j, ix[l]], X[j, ix[v]] = 1, -1
        X[:, -1] = 1
        b = np.linalg.lstsq(np.vstack([X, np.r_[np.ones(len(cl)), 0] * 100]), np.r_[y.to_numpy(), 0], rcond=None)[0]
        for c in cl:
            res[(liga, c)] = b[ix[c]]
    return res


def _f(x, nd=0):
    return f"{x:.{nd}f}".replace(".", ",")


def _tabla(cab, filas):
    return ["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)] + ["| " + " | ".join(str(x) for x in f) + " |" for f in filas]


def generar() -> str:
    ent = CA.preparar_entrada()
    alias = ent.alias
    ancla = T.cargar_ancla()
    est = E.construir(ent.partidos, ancla, liga_de_club=ent.liga_de_club)
    tab = E.tabla_actual(est)
    activos = tab[[(est.ultima_temp.get(c, -1) >= 2025) or est.liga[c] == E.OTRA for c in tab.club]].copy()
    pais_a_fd = {v: k for k, v in E.PAIS_DE_LIGA.items()}
    rm = rating_mercado(cargar_cuotas(alias, list(TEMPORADAS_MERCADO_ACTUAL)))
    activos["mkt"] = [rm.get((pais_a_fd.get(l), c), np.nan) for c, l in zip(activos.club, activos.liga)]
    activos["elo_c"] = activos.elo_interno - activos.groupby("liga").elo_interno.transform("mean")
    con_m = activos.dropna(subset=["mkt"]).copy()
    pend = np.polyfit(con_m.elo_c, con_m.mkt, 1)[0]
    con_m["res"] = con_m.mkt - pend * con_m.elo_c
    L = ["# Auditoría del Elo europeo", "",
         "Generado por `python -m champions.auditoria_elo` (src/champions/auditoria_elo.py). No editar a mano. Elo auditado: versión 1, ancla " + str(ancla).replace(".", ",") + ".", "",
         "El «rating de mercado» sale de las cuotas `Avg` sin margen de " + " y ".join(TEMPORADAS_MERCADO_ACTUAL) + " de cada liga, ajustado por liga; solo mide fuerza relativa dentro de la liga "
         "(no hay cuotas entre ligas). Se compara con el Elo interno (relativo a la media de la liga).", "",
         "## 1. Top 25 del Elo actual (clubes activos)", ""]
    top = activos.head(25)
    L += _tabla(["#", "club", "liga", "Elo efectivo", "Elo interno − media liga", "desplazamiento de liga", "partidos europeos", "rating mercado", "mercado ÷ pendiente (escala Elo)"],
                [(i + 1, r.club.split("|")[0], r.liga, _f(r.elo), _f(r.elo_c), _f(est.desplazamiento[r.liga]), r.partidos_europeos,
                  "-" if np.isnan(r.mkt) else _f(r.mkt), "-" if np.isnan(r.mkt) else _f(r.mkt / pend)) for i, r in enumerate(top.itertuples())])
    L += ["", "Desplazamientos de liga (suman al Elo interno): " + ", ".join(f"{k} {_f(v)}" for k, v in sorted(est.desplazamiento.items(), key=lambda t: -t[1])) + ".", ""]
    # (a) ancla entre ligas
    L += ["## 2. (a) Ancla entre ligas: ¿Inglaterra y Alemania sobrevaloradas?", ""]
    medias = activos[activos.liga != E.OTRA].groupby("liga").agg(media_interna=("elo_interno", "mean"), media_efectiva=("elo", "mean"), clubes=("club", "count"))
    ch = T.tabla_evaluacion(ent, est)
    wf = T.walk_forward(ch, T.temporadas_entre("2018-19", "2025-26")).copy()
    wf["exp_local"] = wf.p1 + 0.5 * wf.pX
    wf["real_local"] = np.where(wf.y == 0, 1.0, np.where(wf.y == 1, 0.5, 0.0))
    ligas_c = {c: est.liga.get(c) for c in set(wf.local) | set(wf.visitante)}
    filas = []
    for liga in sorted(set(v for v in ligas_c.values() if v)):
        a = wf[wf.local.map(ligas_c) == liga]
        b = wf[wf.visitante.map(ligas_c) == liga]
        exp = np.r_[a.exp_local, 1 - b.exp_local]
        rea = np.r_[a.real_local, 1 - b.real_local]
        if len(exp) >= 30:
            filas.append((liga, len(exp), _f(100 * exp.mean(), 1) + " %", _f(100 * rea.mean(), 1) + " %", _f(100 * (rea.mean() - exp.mean()), 1) + " pp"))
    L += ["Rendimiento en la Champions 2018/19-2025/26 de los clubes de cada liga frente a lo que esperaba el Elo (walk-forward; puntos esperados y reales por partido, victoria 1, empate 0,5). "
          "Un valor real por debajo del esperado indicaría liga sobrevalorada.", ""]
    L += _tabla(["liga", "partidos de clubes", "esperado", "real", "real − esperado"], filas) + [""]
    L += _tabla(["liga", "clubes activos", "media Elo interno", "media Elo efectivo"],
                [(l, int(r.clubes), _f(r.media_interna), _f(r.media_efectiva)) for l, r in medias.sort_values("media_efectiva", ascending=False).iterrows()]) + [""]
    # (b)(d) dispersión y mercado
    L += ["## 3. Elo frente a mercado dentro de cada liga", ""]
    filas = []
    for liga, g in con_m.groupby("liga"):
        filas.append((liga, len(g), _f(g[["mkt", "elo_c"]].corr().iloc[0, 1], 3), _f(g.mkt.std()), _f(g.elo_c.std()), _f(np.polyfit(g.elo_c, g.mkt, 1)[0], 2)))
    L += _tabla(["liga", "clubes", "correlación", "desv. típica mercado", "desv. típica Elo", "pendiente mercado/Elo"], filas)
    L += ["", f"Global: {len(con_m)} clubes, correlación {_f(con_m[['mkt', 'elo_c']].corr().iloc[0, 1], 3)}, pendiente {_f(pend, 2)}. "
          "La pendiente < 1 es sobre todo escala (el multiplicador de margen estira el Elo y el ajuste de p lo compensa), no un error de orden; lo relevante son los residuos y la deriva.", ""]
    L += ["Clubes destacados (Elo × pendiente = Elo interno − media de la liga, llevado a la escala del mercado):", ""]
    dest = con_m[con_m.club.isin(DESTACADOS)]
    L += _tabla(["club", "mercado", "Elo × pendiente", "residuo (mercado − Elo × pendiente)"], [(r.club.split("|")[0], _f(r.mkt), _f(pend * r.elo_c), _f(r.res)) for r in dest.itertuples()])
    L += ["", "Mayores residuos absolutos (el Elo sobrevalora si el residuo es negativo):", ""]
    gr = con_m.reindex(con_m.res.abs().sort_values(ascending=False).index).head(10)
    L += _tabla(["club", "liga", "mercado", "Elo × pendiente", "residuo"], [(r.club.split("|")[0].split(":")[-1], r.liga, _f(r.mkt), _f(pend * r.elo_c), _f(r.res)) for r in gr.itertuples()]) + [""]
    # (d) deriva de dispersión
    L += ["## 4. (b)(c)(d) Dispersión del Elo interno al empezar cada temporada frente al mercado de esa temporada", ""]
    filas = []
    for y in range(2013, 2026):
        t = f"{y}-{(y + 1) % 100:02d}"
        rmy = rating_mercado(cargar_cuotas(alias, [t]))
        e0 = E.construir(ent.partidos, ancla, hasta=pd.Timestamp(f"{y}-07-15"), liga_de_club=ent.liga_de_club)
        rows = [(l, c, r, e0.interno[c]) for (l, c), r in rmy.items() if c in e0.interno and e0.ultima_temp.get(c, 0) >= y - 1]
        d = pd.DataFrame(rows, columns=["liga", "club", "mkt", "interno"])
        d["elo_c"] = d.interno - d.groupby("liga").interno.transform("mean")
        filas.append((t, len(d), _f(d.mkt.std()), _f(d.elo_c.std()), _f(np.polyfit(d.elo_c, d.mkt, 1)[0], 2), _f(d[["mkt", "elo_c"]].corr().iloc[0, 1], 3)))
    L += _tabla(["temporada", "clubes", "desv. típica mercado", "desv. típica Elo (inicio de temporada)", "pendiente", "correlación"], filas)
    lg = ent.partidos[ent.partidos.tipo == "L"]
    mult = np.log(np.abs(lg.gl - lg.gv) + 1) + 1
    L += ["", f"Multiplicador de margen medio en partidos de liga: {_f(mult.mean(), 2)}; K efectivo medio = {_f(C.ELO_K * mult.mean(), 1)} (K nominal {_f(C.ELO_K, 0)}). "
          "Si la desviación típica del Elo crece con los años mientras la del mercado se mantiene, el Elo no regresa a la media entre temporadas. "
          "Los candidatos de `docs/protocolo_elo_europeo_v2.md` (regresión, K, margen) se evalúan con partidos de Champions, no con este diagnóstico.", ""]
    # (e) sin liga
    L += ["## 5. (e) Clubes sin liga en Football-Data", ""]
    sin = activos[activos.sin_liga]
    L += [f"Desplazamiento de la pseudo-liga «sin liga»: inicial {_f(-C.ELO_OFS_SIN_LIGA)}, actual {_f(est.desplazamiento[E.OTRA])}. La tabla incluye {len(sin)} clubes históricos sin liga "
          "(la mayoría ya no juega en Europa); los 15 de mayor Elo, con su número de partidos europeos, son: "
          + ", ".join(f"{r.club.split('|')[0]} {_f(r.elo)} ({r.partidos_europeos})" for r in sin.head(15).itertuples()) + ".", ""]
    # (f) modelo de partido
    L += ["## 6. (f) Modelo de partido: Elo → p, localía y fiabilidad", ""]
    nn = ch[~ch.neutral]
    theta = M.ajustar(nn.d.to_numpy(), nn.y.to_numpy())
    L += [f"Ajuste actual p(1X2) = f(diferencia de Elo / 400): a1 {_f(theta[0], 3)}, b1 {_f(theta[1], 3)}, a2 {_f(theta[2], 3)}, b2 {_f(theta[3], 3)} (referencia X). "
          "La localía de 55 puntos está dentro de la diferencia de Elo y el ajuste añade su propio sesgo local (a1, a2).", ""]
    wfa = T.walk_forward(ch, T.temporadas_entre("2009-10", "2025-26"))
    pm = wfa[["p1", "pX", "p2"]].to_numpy()
    pf = pm.max(1)
    acierto = pm.argmax(1) == wfa.y.to_numpy()
    q = pd.qcut(pf, 6, duplicates="drop")
    L += ["Fiabilidad del resultado más probable (walk-forward 2009/10-2025/26, partidos de la fase principal):", ""]
    L += _tabla(["grupo de p máxima", "partidos", "p media", "frecuencia real"],
                [(str(k), len(i), _f(100 * pf[i].mean(), 1) + " %", _f(100 * acierto[i].mean(), 1) + " %")
                 for k, i in pd.Series(np.arange(len(pf))).groupby(q, observed=True).groups.items()])
    L += ["", "Las p de un partido no incorporan la plantilla actual (lesiones, fichajes, entrenador): el Elo solo conoce resultados pasados; es una limitación sin dato histórico con el que medirla.", ""]
    return "\n".join(L) + "\n"


def main() -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    SALIDA.write_text(generar(), encoding="utf-8")
    print("escrito", SALIDA)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
