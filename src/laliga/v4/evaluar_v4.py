"""Selección y confirmación de v4, con confirmación de un solo uso."""
from __future__ import annotations

import hashlib, json, sys, warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src/laliga")); sys.path.insert(0, str(ROOT / "src/laliga/v2"))
import evaluar_historico_sp1_sp2 as ev
import modelo_base as common
from v4.candidatos_v4 import ajustar, logloss, predecir
from v2.elo_v2 import build_elo_v2

OUT = ROOT / "data/laliga/v4"
SELECCION = OUT / "seleccion.json"
LOCK = OUT / "confirmacion.lock"
V2FILE = ROOT / "data/laliga/v2/predicciones_v2_walk_forward.csv"
V2COL = "Ensamble Elo2 + XGB + DC"
DIVISA = {s: i for i, s in enumerate(ev.SEASONS)}
SEL_START, SEL_END = "12-13", "20-21"
CONF_START, CONF_END = "21-22", "25-26"
CS = (0.01, 0.1, 1.0, 10.0)


def utf8():
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")


def cargar(max_season):
    """Carga y corta antes de computar las señales/modelos del intervalo permitido."""
    seasons_original = ev.SEASONS
    ev.SEASONS = tuple(s for s in seasons_original if DIVISA[s] <= DIVISA[max_season])
    try:
        matches = ev.load_spain()
    finally:
        ev.SEASONS = seasons_original
    matches["season_index"] = matches.season.map(DIVISA)
    # El Elo v2 y descanso son estados previos al encuentro, creados solo con este corte.
    elo = build_elo_v2(matches.rename(columns={"home_goals":"home_goals", "away_goals":"away_goals"}))
    matches = matches.merge(elo[["kickoff","division","home_key","away_key","elo2_signed"]], on=["kickoff","division","home_key","away_key"], how="left")
    matches = matches.rename(columns={"HomeTeam":"home_team","AwayTeam":"away_team"})
    matches = matches.reset_index(drop=True)
    matches["_i"] = matches.index
    largo = pd.concat([matches[["_i", "kickoff", "home_key"]].rename(columns={"home_key": "eq"}).assign(lado="h"),
                       matches[["_i", "kickoff", "away_key"]].rename(columns={"away_key": "eq"}).assign(lado="a")])
    largo = largo.sort_values(["eq", "kickoff", "_i"])
    largo["rest"] = largo.groupby("eq").kickoff.diff().dt.total_seconds() / 86400  # días desde el partido anterior del equipo (local o visitante)
    rest = largo.pivot(index="_i", columns="lado", values="rest")
    matches["descanso"] = (rest["h"].reindex(matches._i).fillna(7).clip(0, 60).to_numpy()
                           - rest["a"].reindex(matches._i).fillna(7).clip(0, 60).to_numpy()) / 30
    matches = matches.drop(columns="_i")
    v2 = pd.read_csv(V2FILE, parse_dates=["kickoff"], usecols=["kickoff","division","home_key","away_key","season", *[f"{V2COL}|p_{s}" for s in "1X2"]])
    matches = matches.merge(v2, on=["kickoff","division","home_key","away_key","season"], how="inner")
    # market_probabilities se invoca con universo truncado, nunca procesa temporadas posteriores.
    seasons_original = ev.SEASONS
    try:
        ev.SEASONS = tuple(s for s in seasons_original if DIVISA[s] <= DIVISA[max_season])
        market = ev.market_probabilities()
    finally:
        ev.SEASONS = seasons_original
    matches = matches.merge(market, on=["season","division","home_team","away_team"], how="inner")
    return matches.sort_values(["kickoff","division"]).reset_index(drop=True)


def arrays(d):
    return (d[["m_1","m_X","m_2"]].to_numpy(float), d[[f"{V2COL}|p_{s}" for s in "1X2"]].to_numpy(float),
            d.elo2_signed.to_numpy(float), d.descanso.to_numpy(float), d.target.to_numpy(int))


def oos(d, method, c=None):
    out = np.full((len(d),3), np.nan)
    m,v,e,r,y=arrays(d)
    for season in sorted(d.season.unique(), key=lambda s: DIVISA[s]):
        idx=np.flatnonzero(d.season.to_numpy()==season)
        tr=np.flatnonzero(d.season.map(lambda s: DIVISA[s] < DIVISA[season]).to_numpy())
        if not len(tr): continue
        prm=ajustar(method,m[tr],y[tr],v[tr],e[tr],r[tr],c or 1.0)
        out[idx]=predecir(method,m[idx],v[idx],e[idx],r[idx],prm)
    return out


def digest_selection(payload):
    raw=json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()
    return hashlib.sha256(raw).hexdigest()


def seleccion():
    OUT.mkdir(parents=True,exist_ok=True)
    protocol_hash=json.loads((OUT/"huella_protocolo.json").read_text(encoding="utf-8"))["sha256_saltos_normalizados"]
    actual=hashlib.sha256((ROOT/"docs/protocolo_v4_mercado.md").read_bytes().replace(b"\r\n",b"\n")).hexdigest()
    if actual!=protocol_hash: raise RuntimeError("El protocolo ha cambiado respecto a su huella congelada")
    d_all=cargar(SEL_END)
    eval_mask=d_all.season.map(lambda s: DIVISA[SEL_START] <= DIVISA[s] <= DIVISA[SEL_END]).to_numpy()
    d=d_all.loc[eval_mask].reset_index(drop=True)
    m,v,e,r,y=arrays(d)
    resultados={}
    for name in ("M1","M2","M3"):
        if name=="M3":
            scores=[]
            for c in CS:
                p=oos(d_all,name,c)[eval_mask]
                valid=np.isfinite(p[:,0]); scores.append((logloss(p[valid],y[valid]),c))
            _,best_c=min(scores)
            p=oos(d_all,name,best_c)[eval_mask]; params={"C":best_c}
        else:
            p=oos(d_all,name)[eval_mask]
            # Ajuste de parámetros de producción final únicamente con selección.
            params=ajustar(name,m,y,v,e,r)
        base=m
        resultados[name]={"log_loss":logloss(p,y),"parametros":params}
    ll0=logloss(m,y)
    elegibles=[(v["log_loss"],k) for k,v in resultados.items() if v["log_loss"]<ll0]
    ganador=min(elegibles)[1] if elegibles else "M0"
    parametros=resultados.get(ganador,{}).get("parametros",{})
    payload={"protocolo_sha256":protocol_hash,
             "temporadas_seleccion":[SEL_START,SEL_END],"candidato":ganador,"hiperparametros":parametros,
             "resultados_seleccion":{"M0":{"log_loss":ll0},**resultados},"no_mejora":not bool(elegibles)}
    payload["huella_sha256"]=digest_selection(payload)
    SELECCION.write_text(json.dumps(payload,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(payload,indent=2,ensure_ascii=False))
    if not elegibles: print("Fracaso en selección: M0 adoptado; confirmación no habilitada.")


def bootstrap_temporadas(deltas, seed=20261113, n=10000):
    rng=np.random.default_rng(seed); x=np.asarray(deltas,float)
    vals=x[rng.integers(0,len(x),(n,len(x)))].mean(axis=1)
    return [float(np.percentile(vals,2.5)),float(np.percentile(vals,97.5))]


def bootstrap_bloques(delta_partido, seed=20261113, n=10000, tam_bloque=100):
    """IC secundario por bloques contiguos de encuentros pareados."""
    x=np.asarray(delta_partido,float); rng=np.random.default_rng(seed)
    bloques=[x[i:i+tam_bloque] for i in range(0,len(x),tam_bloque)]
    medias=np.empty(n)
    for b in range(n):
        elegidos=rng.integers(0,len(bloques),len(bloques))
        muestra=np.concatenate([bloques[i] for i in elegidos])[:len(x)]
        medias[b]=muestra.mean()
    return [float(np.percentile(medias,2.5)),float(np.percentile(medias,97.5))]


def crear_bloqueo(path, seleccion_hash):
    try:
        with Path(path).open("x",encoding="utf-8") as fd:
            fd.write(json.dumps({"inicio_utc":pd.Timestamp.utcnow().isoformat(),"seleccion_sha256":seleccion_hash})+"\n")
    except FileExistsError as exc:
        raise RuntimeError("Confirmación ya ejecutada o bloqueada; no se repite") from exc


def confirmacion():
    if not SELECCION.exists(): raise RuntimeError("Falta seleccion.json")
    sel=json.loads(SELECCION.read_text(encoding="utf-8"))
    if sel["no_mejora"] or sel["candidato"]=="M0": raise RuntimeError("Selección fallida; confirmación cerrada")
    # Crear el bloqueo antes de leer/calcular dato alguno de confirmación.
    crear_bloqueo(LOCK,sel["huella_sha256"])
    d_all=cargar(CONF_END)
    mask=d_all.season.map(lambda s: DIVISA[CONF_START] <= DIVISA[s] <= DIVISA[CONF_END]).to_numpy()
    name=sel["candidato"]; prm=sel["hiperparametros"]
    # walk-forward con TODAS las temporadas anteriores (selección incluida), mismo código que en selección
    probs_all=oos(d_all,name,prm.get("C"))
    d=d_all.loc[mask].reset_index(drop=True); probs=probs_all[mask]
    m,v,e,r,y=arrays(d)
    if not np.isfinite(probs).all(): raise RuntimeError("Probabilidades no finitas en confirmación")
    per=[]
    for s,g in d.groupby("season",sort=False):
        idx=g.index.to_numpy(); per.append({"temporada":s,"delta_log_loss":logloss(probs[idx],y[idx])-logloss(m[idx],y[idx])})
    ds=[x["delta_log_loss"] for x in per]; ci=bootstrap_temporadas(ds)
    pp=np.clip(probs,1e-12,1.0); pm=np.clip(m,1e-12,1.0)
    llp=-np.log(pp[np.arange(len(y)),y]); llm=-np.log(pm[np.arange(len(y)),y])
    delta_bloques=bootstrap_bloques(llp-llm)
    met={}
    for div in ("SP1","SP2"):
        idx=np.flatnonzero(d.division.to_numpy()==div)
        met[div]={"n":int(len(idx)),"log_loss_M0":logloss(m[idx],y[idx]),"log_loss_candidato":logloss(probs[idx],y[idx]),
                  "brier_M0":float(np.square(m[idx]-np.eye(3)[y[idx]]).sum(1).mean()),"brier_candidato":float(np.square(probs[idx]-np.eye(3)[y[idx]]).sum(1).mean())}
    passed=float(np.mean(ds))<0 and (ci[1]<0 or ci[0]>0) and sum(x<0 for x in ds)>=4
    result={"candidato":name,"delta_media":float(np.mean(ds)),"ic95_temporadas":ci,"ic95_bloques_partidos":delta_bloques,
            "temporadas_mejora":sum(x<0 for x in ds),"por_temporada":per,"divisiones":met,
            "accuracy_M0":float((m.argmax(1)==y).mean()),"accuracy_candidato":float((probs.argmax(1)==y).mean()),"exito":bool(passed)}
    (OUT/"confirmacion.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2,ensure_ascii=False))


def informe():
    # La generación del informe consume solo artefactos ya calculados; nunca estima métricas.
    sel=json.loads(SELECCION.read_text(encoding="utf-8")); confp=OUT/"confirmacion.json"
    conf=json.loads(confp.read_text(encoding="utf-8")) if confp.exists() else None
    winner=conf["candidato"] if conf and conf["exito"] else "M0"
    verdict={"p_oficial":winner,"seleccion":sel,"confirmacion":conf}
    (OUT/"veredicto.json").write_text(json.dumps(verdict,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    lines=["# v4 frente al mercado","","Informe generado desde los artefactos de evaluación v4.","",
           f"Candidato seleccionado: {sel['candidato']}. Huella de selección: `{sel['huella_sha256']}`.",
           f"Protocolo SHA-256: `{sel['protocolo_sha256']}`.","",
           "La sensibilidad a Pinnacle (PS*), Bet365 (B365*) y AvgC* es informativa y no forma parte de las entradas del modelo.",
           "Las cuotas de Football-Data no incluyen hora de captura; pueden ser posteriores al cierre de la Quiniela.",""]
    if conf: lines += [f"Confirmación ejecutada: éxito = {conf['exito']}; delta medio = {conf['delta_media']:.6f}; IC95% temporadas = {conf['ic95_temporadas']}; temporadas con mejora = {conf['temporadas_mejora']}/5.",""]
    else: lines += ["No hay artefacto de confirmación. La p oficial continúa siendo M0.",""]
    if conf:
        lines += ["## Confirmación por temporada (candidato − M0, log loss)","","| Temporada | Δ log loss |","|---|---:|"]
        lines += [f"| {x['temporada']} | {x['delta_log_loss']:+.4f} |" for x in conf["por_temporada"]]
        lines += ["",f"IC95% bootstrap de partidos por bloques (secundario): [{conf['ic95_bloques_partidos'][0]:+.4f}, {conf['ic95_bloques_partidos'][1]:+.4f}].","",
                  "## Por división","","| División | Partidos | LL M0 | LL candidato | Brier M0 | Brier candidato |","|---|---:|---:|---:|---:|---:|"]
        lines += [f"| {k} | {v['n']:,} | {v['log_loss_M0']:.4f} | {v['log_loss_candidato']:.4f} | {v['brier_M0']:.4f} | {v['brier_candidato']:.4f} |" for k,v in conf["divisiones"].items()]
        lines += ["",f"Acierto 1-X-2 (no decide): M0 {conf['accuracy_M0']:.4f}, candidato {conf['accuracy_candidato']:.4f}.",""]
    lines += [f"## p oficial","",f"{winner}",""]
    (ROOT/"docs/laliga/v4_vs_mercado.md").write_text("\n".join(lines),encoding="utf-8")


def main():
    utf8(); import argparse
    p=argparse.ArgumentParser(); p.add_argument("fase",choices=("seleccion","confirmacion","informe")); a=p.parse_args()
    {"seleccion":seleccion,"confirmacion":confirmacion,"informe":informe}[a.fase]()

if __name__=="__main__": main()
