"""Backtest con público real según ``docs/protocolo_ev_real.md``.

La cobertura no lee resultados ni escrutinios. Las demás fases quedan separadas
para que confirmación no pueda abrir la muestra ciega antes de crear su lock.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/quiniela"))
sys.path.insert(0, str(ROOT / "src/laliga/v4"))
import cartera  # noqa: E402
import ev_quiniela as ev  # noqa: E402
import reglas_premios as rg  # noqa: E402
sys.path.insert(0, str(ROOT / "src/laliga"))
sys.path.insert(0, str(ROOT / "src/laliga/v2"))
import evaluar_historico_sp1_sp2 as league  # noqa: E402
import predecir_jornada as pj  # noqa: E402
from candidatos_v4 import ajustar as ajustar_m2, predecir as predecir_m2  # noqa: E402

OUT = ROOT / "data/quiniela/ev_real"
DOCS = ROOT / "docs/quiniela"
Q_CSV = ROOT / "data/quiniela/publico/historico_selae_estadisticas.csv"
SORTEOS = ROOT / "data/quiniela/selae_cache/sorteos"
TEMPORADAS = tuple(f"{a:02d}-{(a+1)%100:02d}" for a in range(13, 26))


def temporada_corta(value):
    """Convierte 2021-2022/2021/22/21-22 a 21-22."""
    s = str(value)
    m = re.search(r"(20\d\d)[-/](20\d\d|\d\d)", s)
    if m:
        a = int(m.group(1)) % 100
        b = int(m.group(2)) % 100
        return f"{a:02d}-{b:02d}"
    m = re.fullmatch(r"(\d{2})-(\d{2})", s)
    if m:
        return f"{int(m.group(1)):02d}-{int(m.group(2)):02d}"
    m = re.fullmatch(r"(\d{2})(\d{2})", s)
    return f"{m.group(1)}-{m.group(2)}" if m else s


def normalizar_nombre(value):
    s = str(value or "").replace("(M)", "").replace("(F)", "")
    # Reparación conservadora de texto UTF-8 leído como Latin-1/CP1252.
    for _ in range(2):
        if any(c in s for c in "ÃÂ�"):
            try:
                s = s.encode("latin1").decode("utf-8")
            except (UnicodeEncodeError, UnicodeDecodeError):
                break
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]", "", s)


def regla_muestra(n_q_validos, n_mercado):
    return int(n_q_validos) == 14 and int(n_mercado) >= 10


def cargar_q():
    df = pd.read_csv(Q_CSV, dtype=str, keep_default_na=False)
    df["temporada_corta"] = df.temporada.map(temporada_corta)
    df["jornada"] = df.jornada.astype(str).str.replace(r"\.0$", "", regex=True)
    df["valida_bool"] = df.valida.str.lower().isin(("true", "1", "si", "sí"))
    return df


def _resolver_y_mercado():
    """Construye catálogo de producción y mercado enlazado por claves, sin usar targets."""
    hist = league.load_spain()
    original = league.SEASONS
    try:
        league.SEASONS = tuple(s for s in original if s <= "25-26")
        market = league.market_probabilities()
    finally:
        league.SEASONS = original
    joined = hist.merge(market, left_on=["season", "division", "HomeTeam", "AwayTeam"],
                        right_on=["season", "division", "home_team", "away_team"], how="inner")
    market_idx = {}
    for r in joined.itertuples(index=False):
        key = (r.season, r.division, r.home_key, r.away_key)
        market_idx.setdefault(key, []).append((pd.Timestamp(r.kickoff), np.array([r.m_1, r.m_X, r.m_2], float)))
    catalogs = {}
    for season in TEMPORADAS:
        cutoff = f"{int(season[:2])-2:02d}-{int(season[:2])-1:02d}"
        recent = hist[(hist.season <= season) & (hist.season >= cutoff)]
        catalogs[season] = pj.catalogo_equipos(recent, season) if len(recent) else {}
    return catalogs, market_idx


def resolver_posicion(draw, partido, catalogos, mercado, calibrar=False, exigir_ventana=True):
    """Devuelve p M2 de la posición o None; ambigüedades y fuera del modelo usan q."""
    temporada = temporada_corta(draw.get("temporada", ""))
    if temporada not in catalogos:
        return None
    local = pj.resolver(" ".join(str(partido.get("local", "")).split()), catalogos[temporada])
    visitante = pj.resolver(" ".join(str(partido.get("visitante", "")).split()), catalogos[temporada])
    if not local or not visitante or local["division"] != visitante["division"]:
        return None
    key = (temporada, local["division"], local["key"], visitante["key"])
    matches = mercado.get(key, [])
    try:
        fecha = pd.Timestamp(str(draw["fecha_sorteo"])[:10])
    except Exception:
        return None
    valid = [p for kickoff, p in matches if not exigir_ventana or
             fecha - pd.Timedelta(days=8) <= kickoff <= fecha + pd.Timedelta(days=1)]
    if not valid or (exigir_ventana and len(valid) != 1):
        return None
    if not calibrar:
        return valid[0]
    prior = hist_m2_training(temporada)
    if prior is None:
        return None
    prm = ajustar_m2("M2", prior[0], prior[1])
    return predecir_m2("M2", valid[0][None, :], parametros=prm)[0]


_M2_CACHE = {}
def hist_m2_training(temporada):
    """M2 usa resultados de temporadas estrictamente anteriores a la tarjeta."""
    if temporada not in _M2_CACHE:
        previous = [s for s in league.SEASONS if s < temporada]
        if not previous:
            _M2_CACHE[temporada] = None
        else:
            old = league.SEASONS
            try:
                league.SEASONS = tuple(previous)
                h = league.load_spain()
                mkt = league.market_probabilities()
            finally:
                league.SEASONS = old
            d = h.merge(mkt, left_on=["season", "division", "HomeTeam", "AwayTeam"],
                        right_on=["season", "division", "home_team", "away_team"], how="inner")
            _M2_CACHE[temporada] = (d[["m_1", "m_X", "m_2"]].to_numpy(float), d.target.to_numpy(int)) if len(d) else None
    return _M2_CACHE[temporada]


def calcular_cobertura():
    protocolo_hash()
    OUT.mkdir(parents=True, exist_ok=True)
    q = cargar_q()
    catalogos, mercado = _resolver_y_mercado()
    filas = []
    # Agrupar sorteo por temporada y jornada, tolerando el orden de los JSON.
    draws = {}
    for path in sorted(SORTEOS.glob("sorteos_*.json")):
        for d in json.loads(path.read_text(encoding="utf-8")):
            t = temporada_corta(d.get("temporada", path.stem.removeprefix("sorteos_")))
            j = str(d.get("jornada", ""))
            if t in TEMPORADAS and j.isdigit():
                draws[(t, j)] = d
    for (t, j), draw in sorted(draws.items()):
        qg = q[(q.temporada_corta == t) & (q.jornada == j) & q.valida_bool]
        # Se consideran válidas solo las 14 filas y las posiciones 1..14.
        qg = qg.drop_duplicates("n")
        nq = int(qg.n.nunique()) if len(qg) == 14 and set(qg.n) == set(map(str, range(1, 15))) else 0
        market = 0
        for partido in draw.get("partidos", []):
            try:
                pos = str(int(partido.get("posicion")))
            except (TypeError, ValueError):
                continue
            if not 1 <= int(pos) <= 14:
                continue
            if resolver_posicion(draw, partido, catalogos, mercado, exigir_ventana=False) is not None:
                market += 1
        filas.append({"temporada": t, "jornada": j, "q_validos": nq, "posiciones_mercado": market,
                      "muestra_principal": regla_muestra(nq, market)})
    det = pd.DataFrame(filas, columns=["temporada", "jornada", "q_validos", "posiciones_mercado", "muestra_principal"])
    det["umbral_mercado"] = det.posiciones_mercado >= 10
    det.to_csv(OUT / "cobertura.csv", index=False, encoding="utf-8-sig")
    resumen = det.groupby("temporada", as_index=False).agg(jornadas_q14=("q_validos", lambda x: int((x == 14).sum())),
        jornadas_mercado_10mas=("umbral_mercado", "sum"), jornadas_principales=("muestra_principal", "sum"),
        posiciones_mercado=("posiciones_mercado", "sum")) if len(det) else pd.DataFrame(columns=["temporada", "jornadas_q14", "jornadas_mercado_10mas", "jornadas_principales", "posiciones_mercado"])
    lineas = ["# Cobertura del backtest de EV con público real", "", "Cobertura calculada sin leer resultados ni premios. La muestra principal exige 14 posiciones válidas de q y al menos 10 posiciones con cuota de mercado.", "",
              "| Temporada | Jornadas con 14 q válidos | ≥10 posiciones con mercado | Muestra principal (q14 y ≥10) | Posiciones con mercado |", "|---|---:|---:|---:|---:|"]
    for r in resumen.itertuples(index=False):
        lineas.append(f"| {r.temporada} | {r.jornadas_q14} | {r.jornadas_mercado_10mas} | {r.jornadas_principales} | {r.posiciones_mercado} |")
    total = int(det.muestra_principal.sum()) if len(det) else 0
    lineas += ["", f"Jornadas en la muestra principal: {total}.", ""]
    (DOCS / "backtest_ev_real_cobertura.md").write_text("\n".join(lineas), encoding="utf-8")
    print("\n".join(lineas))
    if total < 150:
        print(f"Muestra principal insuficiente: {total} jornadas (<150). Se detiene según el protocolo.")
        return 2
    return 0


def liquidar(cols, resultado, recaudacion, ganadores):
    """Liquidación por premio por columna, con G real y mínimos oficiales."""
    if len(cols) == 0:
        return 0.0, 0
    cols = np.asarray(cols, dtype=np.int8)
    r = np.asarray(resultado, dtype=np.int8)
    hits = (cols == r[None, :]).sum(axis=1)
    total = 0.0
    for k in range(10, 15):
        m = int((hits == k).sum())
        if not m:
            continue
        premio_col = rg.SHARE[k] * float(recaudacion) / (int(ganadores.get(k, 0)) + m)
        if (k in (11, 12, 13) and premio_col < 1.0) or (k == 10 and premio_col < 1.5):
            continue
        total += m * premio_col
    return total, int(hits.max(initial=0))


def crear_lock(path, payload=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as f:
        json.dump(payload or {}, f, ensure_ascii=False)
        f.write("\n")


def apuestas_previas(filas, temporada, jornada):
    """Devuelve T de la jornada inmediatamente anterior; nunca la fila evaluada."""
    orden = sorted(filas, key=lambda x: (temporada_corta(x["temporada"]), int(x["jornada"])))
    actual = (temporada_corta(temporada), int(jornada))
    prev = [x for x in orden if (temporada_corta(x["temporada"]), int(x["jornada"])) < actual]
    return float(prev[-1]["apuestas"]) if prev else None


def parametros_walk_forward(d, season_col="season", mercado_cols=("m_1", "m_X", "m_2"), target_col="target"):
    """M2 por temporada; cada fila se ajusta solo con temporadas estrictamente anteriores."""
    from candidatos_v4 import ajustar, predecir
    seasons = list(dict.fromkeys(d[season_col].tolist()))
    result = np.full((len(d), 3), np.nan)
    def ordinal(s):
        raw = str(s)
        m = re.search(r"(20\d\d)[-/](20\d\d|\d\d)", raw)
        if m:
            return int(m.group(1))
        m = re.fullmatch(r"(\d{2})-(\d{2})", raw)
        if m:
            return 2000 + int(m.group(1))
        raise ValueError(f"Formato de temporada no reconocido: {s}")
    years = {s: ordinal(s) for s in seasons}
    for s in seasons:
        test = d[season_col].to_numpy() == s
        train = np.array([years[x] < years[s] for x in d[season_col]])
        if not train.any():
            continue
        m = d.loc[train, list(mercado_cols)].to_numpy(float)
        y = d.loc[train, target_col].to_numpy(int)
        prm = ajustar("M2", m, y)
        result[test] = predecir("M2", d.loc[test, list(mercado_cols)].to_numpy(float), parametros=prm)
    return result


def protocolo_hash():
    raw = (ROOT / "docs/protocolo_ev_real.md").read_bytes().replace(b"\r\n", b"\n")
    h = hashlib.sha256(raw).hexdigest()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "huella_protocolo.json"
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        recorded = saved.get("sha256") or saved.get("sha256_saltos_normalizados")
        if recorded != h:
            raise RuntimeError("El protocolo EV real cambió tras congelarse.")
    else:
        path.write_text(json.dumps({"sha256": h}, indent=2) + "\n", encoding="utf-8")
    return h


def indice_sorteos():
    out = {}
    for path in sorted(SORTEOS.glob("sorteos_*.json")):
        for d in json.loads(path.read_text(encoding="utf-8")):
            s = d.get("temporada") or path.stem.removeprefix("sorteos_")
            season = temporada_corta(s)
            j = str(d.get("jornada", ""))
            if season in TEMPORADAS and j.isdigit():
                out[(season, j)] = d
    return out


def _numero_selae(x):
    if x is None or x == "": return 0.0
    return float(str(x).replace(".", "").replace(",", "."))


def _q_jornada(q, season, jornada):
    g = q[(q.temporada_corta == season) & (q.jornada == str(jornada)) & q.valida_bool].copy()
    g["n_int"] = pd.to_numeric(g.n, errors="coerce")
    g = g.drop_duplicates("n_int").sort_values("n_int")
    if len(g) != 14 or g.n_int.tolist() != list(range(1, 15)):
        return None
    arr = g[["pct1", "pctX", "pct2"]].apply(pd.to_numeric, errors="coerce").to_numpy(float).copy()
    if not np.isfinite(arr).all() or (arr.sum(axis=1) <= 0).any(): return None
    arr /= arr.sum(axis=1, keepdims=True)
    return arr


def _resultado(draw):
    bypos = {int(p["posicion"]): str(p.get("signo", "")).strip().upper() for p in draw.get("partidos", [])
             if str(p.get("posicion", "")).isdigit() and int(p["posicion"]) <= 14}
    if len(bypos) != 14: return None
    codes = {"1": 0, "X": 1, "2": 2}
    try: return np.array([codes[bypos[i]] for i in range(1, 15)], dtype=np.int8)
    except KeyError: return None


def _ganadores(draw):
    # categorías SELAE: 2=14, 3=13, 4=12, 5=11, 6=10.
    out = {k: 0 for k in range(10, 15)}
    for x in draw.get("escrutinio", []):
        try:
            cat = int(x.get("categoria")); k = {2: 14, 3: 13, 4: 12, 5: 11, 6: 10}.get(cat)
            if k is not None: out[k] = int(str(x.get("ganadores", "0")).replace(".", ""))
        except (TypeError, ValueError): pass
    return out


def _cards(partition, include_outcomes=True):
    qdf = cargar_q()
    coverage = pd.read_csv(OUT / "cobertura.csv", dtype={"temporada": str, "jornada": str})
    allowed = set((r.temporada, str(r.jornada)) for r in coverage.itertuples(index=False)
                  if bool(r.muestra_principal) and r.temporada in partition)
    draws = indice_sorteos()
    catalogs, markets = _resolver_y_mercado()
    out = []
    # T usa el sorteo oficial inmediatamente anterior, sin mirar la recaudación de la tarjeta evaluada.
    ordered = sorted(draws, key=lambda x: (TEMPORADAS.index(x[0]), int(x[1])))
    prior_bets = {}
    last = None
    for key in ordered:
        if last is not None: prior_bets[key] = last
        d = draws[key]
        try: last = float(d.get("apuestas", 0))
        except (TypeError, ValueError): last = None
    for season, j in sorted(allowed, key=lambda x: (TEMPORADAS.index(x[0]), int(x[1]))):
        draw = draws.get((season, j)); q = _q_jornada(qdf, season, j)
        if draw is None or q is None or prior_bets.get((season, j)) is None: continue
        rawp = q.copy(); nmarket = 0
        for p in draw.get("partidos", []):
            if not str(p.get("posicion", "")).isdigit(): continue
            n = int(p["posicion"])
            if not 1 <= n <= 14: continue
            m = resolver_posicion(draw, p, catalogs, markets)
            if m is not None:
                prmdata = hist_m2_training(season)
                if prmdata:
                    # Cache calibrador por temporada; jamás usa datos de la propia campaña.
                    if season not in _M2_PARAMS:
                        _M2_PARAMS[season] = ajustar_m2("M2", prmdata[0], prmdata[1])
                    rawp[n - 1] = predecir_m2("M2", np.asarray(m)[None, :], parametros=_M2_PARAMS[season])[0]
                    nmarket += 1
        if nmarket < 10: continue
        card = {"temporada": season, "jornada": j, "p": rawp, "q": q,
                "T": float(prior_bets[(season, j)]), "sorteo": draw, "id": f"{season}-J{j}"}
        if include_outcomes:
            card["r"] = _resultado(draw)
            card["G"] = _ganadores(draw)
            card["recaudacion"] = _numero_selae(draw.get("recaudacion")) / 100.0
            if card["r"] is None or card["recaudacion"] <= 0: continue
        out.append(card)
    return out


_M2_PARAMS = {}


def _dist_aciertos(q, resultado):
    d = np.zeros(15); d[0] = 1.0
    for x in q[np.arange(14), resultado]:
        d[1:] = d[1:] * (1 - x) + d[:-1] * x
        d[0] *= 1 - x
    return d


def calibracion():
    protocolo_hash()
    selection = tuple(s for s in TEMPORADAS if "13-14" <= s <= "20-21")
    cards = _cards(selection)
    obs = np.array([[c["G"][k] for k in range(10, 15)] for c in cards], float)
    pred = np.array([c["T"] * _dist_aciertos(c["q"], c["r"])[10:15] for c in cards])
    kappa = np.divide(obs.sum(axis=0), pred.sum(axis=0), out=np.ones(5), where=pred.sum(axis=0) > 0)
    progress = OUT / "calibracion_ev_progreso.csv"
    done = pd.read_csv(progress).to_dict("records") if progress.exists() else []
    known = {x["id"] for x in done}
    for i, card in enumerate(cards):
        if card["id"] in known: continue
        card_rows = _process_card(card, kappa)
        done.extend(card_rows)
        pd.DataFrame(done).to_csv(progress, index=False, encoding="utf-8-sig")
    evdf = pd.DataFrame(done)
    deciles = {}
    if len(evdf):
        s2 = evdf[evdf.estrategia == "S2"].copy()
        for budget, g in s2.groupby("presupuesto"):
            g["decil"] = pd.qcut(g.ev_eur.rank(method="first"), 10, labels=False, duplicates="drop") + 1
            deciles[str(int(budget))] = [{"decil": int(d), "n": int(len(z)), "ev_eur_medio": float(z.ev_eur.mean()),
                "retorno_real_eur": float(z.premio.mean() / z.coste.mean())} for d, z in g.groupby("decil")]
    result = {"protocolo_sha256": protocolo_hash(), "temporadas": list(selection), "n_jornadas": len(cards),
              "categorias_10_a_14": [10, 11, 12, 13, 14], "kappa_10_a_14": kappa.tolist(),
              "observados_G_suma": obs.sum(axis=0).tolist(), "predichos_sin_escala": pred.sum(axis=0).tolist(),
              "calibracion_ev_deciles": deciles,
              "metodo": "razón de suma de G reales / G predichos condicionados al resultado y T previo"}
    result["huella_sha256"] = hashlib.sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()
    (OUT / "calibracion.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def _columnas(model, p, q, budget):
    n = int(budget // rg.PRECIO_COLUMNA)
    system = cartera.expand_system(cartera.choose_system_13plus(p, n)[0])
    s1 = system + cartera.best_additional_columns(p, n - len(system), set(system))
    _, s2 = ev.sistema_max_ev(model, n)
    s3 = cartera.best_additional_columns(q, n, set())
    return {"S1": s1, "S2": s2, "S3": s3}


def _azar(rng, n):
    out = set()
    while len(out) < n:
        out.add(tuple(rng.integers(0, 3, 14).tolist()))
    return list(out)


def _process_card(card, kappa, seed=20261114):
    model = ev.ModeloEV(card["p"], card["q"], card["T"], lam_escala=np.asarray(kappa, float))
    rows = []
    rng = np.random.default_rng(seed + int(card["jornada"]) + TEMPORADAS.index(card["temporada"])*1000)
    for budget in (6, 30):
        n = int(budget // rg.PRECIO_COLUMNA)
        cols = _columnas(model, card["p"], card["q"], budget)
        cols["S0"] = [_azar(np.random.default_rng(seed + i + n*10000), n) for i in range(200)]
        ev_ratio = model.ev_exacto(cols["S2"]) / (len(cols["S2"]) * rg.PRECIO_COLUMNA)
        cols["S4"] = cols["S2"] if ev_ratio > 1 else []
        for strategy, sets in cols.items():
            outcomes = sets if strategy == "S0" else [sets]
            pays = []; max_hits = []
            for group in outcomes:
                pay, mh = liquidar(group, card["r"], card["recaudacion"], card["G"])
                pays.append(pay); max_hits.append(mh)
            mean_pay = float(np.mean(pays))
            count = len(sets) if strategy != "S0" else n
            cost = count * rg.PRECIO_COLUMNA
            played = bool(count)
            rows.append({"id": card["id"], "temporada": card["temporada"], "jornada": card["jornada"],
                         "presupuesto": budget, "estrategia": strategy, "columnas": count,
                         "coste": cost, "premio": mean_pay, "neto": mean_pay-cost,
                         "roi": mean_pay/cost-1 if cost else None, "ev_eur": ev_ratio if strategy in ("S2", "S4") else None,
                         "max_aciertos": float(np.mean(max_hits)), "jugada": played})
    return rows


def confirmacion():
    cal_path = OUT / "calibracion.json"
    if not cal_path.exists(): raise RuntimeError("Falta calibracion.json; ejecute calibracion primero.")
    cal = json.loads(cal_path.read_text(encoding="utf-8"))
    fp = hashlib.sha256(cal_path.read_bytes()).hexdigest()
    lock, progress = OUT / "confirmacion.lock", OUT / "confirmacion_progreso.csv"
    if lock.exists():
        data = json.loads(lock.read_text(encoding="utf-8"))
        if data.get("calibracion_sha256") != fp:
            raise RuntimeError("Confirmación bloqueada o parámetros distintos; no se permite recalcular.")
    else:
        crear_lock(lock, {"calibracion_sha256": fp, "protocolo_sha256": cal.get("protocolo_sha256")})
    # El lock se crea antes de abrir sorteos, q o resultados del periodo ciego.
    existing = pd.read_csv(progress).to_dict("records") if progress.exists() else []
    finished = set(r["id"] for r in existing if r["estrategia"] == "S0" and float(r["presupuesto"]) == 30)
    cards = _cards(tuple(s for s in TEMPORADAS if "21-22" <= s <= "25-26"))
    rows = existing
    for card in cards:
        if card["id"] in finished: continue
        rows.extend(_process_card(card, cal["kappa_10_a_14"]))
        pd.DataFrame(rows).to_csv(progress, index=False, encoding="utf-8-sig")
    return progress


def _bootstrap(x, seed=20261114, n=10000):
    a = np.asarray(x, float)
    if not len(a): return [float("nan"), float("nan")]
    rng = np.random.default_rng(seed)
    samples = a[rng.integers(0, len(a), size=(n, len(a)))].mean(axis=1)
    return [float(np.percentile(samples, 2.5)), float(np.percentile(samples, 97.5))]


def informe():
    data = OUT / "confirmacion_progreso.csv"
    if not data.exists(): raise RuntimeError("Falta confirmacion_progreso.csv.")
    df = pd.read_csv(data)
    records = []
    for (budget, strategy), g in df.groupby(["presupuesto", "estrategia"]):
        played = g[g.jugada == True] if strategy == "S4" else g
        rois = played.roi.dropna().to_numpy(float)
        trim = float(__import__("scipy.stats", fromlist=["trim_mean"]).trim_mean(rois, 0.05)) if len(rois) else None
        records.append({"presupuesto": int(budget), "estrategia": strategy, "n": int(len(played)),
                        "roi_mediana": float(np.median(rois)) if len(rois) else None,
                        "roi_media_recortada": trim,
                        "premio": float(played.premio.sum()), "coste": float(played.coste.sum()),
                        "roi_total": float(played.premio.sum()/played.coste.sum()-1) if played.coste.sum() else None})
    summary = pd.DataFrame(records)
    # Bootstrap pareado por jornada: premios netos (S2-S1 y S2-S0), 10.000 remuestreos fijos.
    contrasts = {}
    for budget in (6, 30):
        wide = df[df.presupuesto == budget].pivot(index="id", columns="estrategia", values="neto")
        for other in ("S1", "S0"):
            diff = (wide.S2 - wide[other]).dropna().to_numpy(float)
            seasonal = df[df.presupuesto == budget].pivot_table(index="temporada", columns="estrategia", values="neto", aggfunc="mean")
            sd = (seasonal.S2 - seasonal[other]).dropna().to_numpy(float)
            contrasts[f"{budget}_S2_menos_{other}"] = {"media_neta_por_jornada": float(diff.mean()), "ic95": _bootstrap(diff),
                "media_temporadas": float(sd.mean()) if len(sd) else None, "ic95_temporadas": _bootstrap(sd)}
    s4_ok = {}
    for budget in (6, 30):
        g = df[(df.presupuesto == budget) & (df.estrategia == "S4") & (df.jugada == True)]
        roi = g.roi.to_numpy(float)
        ci = _bootstrap(roi)
        seasonal = g.groupby("temporada").apply(lambda x: x.premio.sum()/x.coste.sum()-1).to_dict()
        best = g.premio.idxmax() if len(g) else None
        no_best = g.drop(index=best) if best is not None else g
        roi_no_best = no_best.premio.sum()/no_best.coste.sum()-1 if len(no_best) and no_best.coste.sum() else None
        s4_ok[str(budget)] = {"jornadas": len(g), "roi_total": float(g.premio.sum()/g.coste.sum()-1) if len(g) else None,
            "ic95_roi_jornada": ci, "temporadas_roi_positivo": sum(v > 0 for v in seasonal.values()),
            "roi_sin_mejor_jornada": roi_no_best,
            "cumple": bool(len(g)>=30 and ci[0]>0 and sum(v>0 for v in seasonal.values())>=4 and roi_no_best is not None and roi_no_best>0)}
    for item in contrasts.values():
        lo, hi = item["ic95"]
        item["cumple_criterio"] = bool(item["media_neta_por_jornada"] > 0 and (lo > 0 or hi < 0) and lo > 0)
    verdict = {"protocolo_sha256": protocolo_hash(), "s2_supera_s1_y_s0": contrasts,
               "s4": s4_ok, "hay_evidencia_ev_positivo": bool(all(v["cumple"] for v in s4_ok.values()))}
    (OUT / "veredicto.json").write_text(json.dumps(verdict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# Backtest de EV con público real", "", "Resultado bruto de impuestos; Especial y Pleno al 15 excluidos. No se modelan traspasos entre categorías vacías.", "",
             "## ROI por estrategia y presupuesto", "", "| € | Estrategia | Jornadas | ROI mediano | ROI media recortada | ROI total |", "|---:|---|---:|---:|---:|---:|"]
    for r in records: lines.append(f"| {r['presupuesto']} | {r['estrategia']} | {r['n']} | {r['roi_mediana'] if r['roi_mediana'] is not None else float('nan'):.3%} | {r['roi_media_recortada'] if r['roi_media_recortada'] is not None else float('nan'):.3%} | {r['roi_total'] if r['roi_total'] is not None else float('nan'):.3%} |")
    lines += ["", "## Diferencias pareadas de premio neto por jornada (bootstrap, 10.000)", "", "| Comparación | Media | IC95% |", "|---|---:|---:|"]
    for k,v in contrasts.items(): lines.append(f"| {k} | {v['media_neta_por_jornada']:.2f} € | [{v['ic95'][0]:.2f}, {v['ic95'][1]:.2f}] € |")
    lines += ["", "## Regla S4", "", "| Presupuesto | Jornadas | ROI | IC95% | Temporadas positivas | ROI sin mejor jornada | Cumple |", "|---:|---:|---:|---|---:|---:|---|"]
    for b,v in s4_ok.items(): lines.append(f"| {b} | {v['jornadas']} | {v['roi_total']} | {v['ic95_roi_jornada']} | {v['temporadas_roi_positivo']} | {v['roi_sin_mejor_jornada']} | {v['cumple']} |")
    lines += ["", "La conclusión solo se considera positiva si se cumplen conjuntamente los criterios del protocolo en ambos presupuestos.", ""]
    calpath = OUT / "calibracion.json"
    if calpath.exists():
        cal = json.loads(calpath.read_text(encoding="utf-8"))
        lines += ["## Calibración del EV por deciles (selección)", "", "| Presupuesto | Decil | Jornadas | EV/€ medio | Retorno real/€ |", "|---:|---:|---:|---:|---:|"]
        for budget, groups in cal.get("calibracion_ev_deciles", {}).items():
            for x in groups: lines.append(f"| {budget} | {x['decil']} | {x['n']} | {x['ev_eur_medio']:.3f} | {x['retorno_real_eur']:.3f} |")
        lines.append("")
    (DOCS / "backtest_ev_real.md").write_text("\n".join(lines), encoding="utf-8")
    return verdict


def prueba():
    """Ejecuta el motor en una tarjeta de selección sin escribir archivos de salida."""
    cards = _cards(("13-14",))
    if not cards: raise RuntimeError("No hay jornada elegible 2013/14 para --prueba.")
    card = cards[0]
    kappa = json.loads((OUT / "calibracion.json").read_text(encoding="utf-8"))["kappa_10_a_14"] if (OUT / "calibracion.json").exists() else np.ones(5)
    model = ev.ModeloEV(card["p"], card["q"], card["T"], lam_escala=np.asarray(kappa))
    cols = ev.columnas_max_ev(model, 8)
    print(f"Prueba sin persistencia: {card['id']}, {len(cols)} columnas EV, T previo={card['T']:.0f}; categorías 10-14 solamente.")
    return 0


def main(argv=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fase", nargs="?", choices=("cobertura", "calibracion", "confirmacion", "informe"))
    p.add_argument("--prueba", action="store_true", help="mide el motor con una jornada de selección, sin persistir")
    a = p.parse_args(argv)
    if a.prueba: return prueba()
    if a.fase is None: p.error("indique una fase o --prueba")
    if a.fase == "cobertura":
        return calcular_cobertura()
    return {"calibracion": calibracion, "confirmacion": confirmacion, "informe": informe}[a.fase]() or 0


if __name__ == "__main__":
    raise SystemExit(main())
