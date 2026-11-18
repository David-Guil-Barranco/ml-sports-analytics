"""v4 en producción: mercado (cuota media Avg de Football-Data, margen quitado) + calibración M2.

Decisión y evidencia: docs/laliga/v4_vs_mercado.md (confirmación ciega 2021/22-2025/26).
- Las cuotas salen de https://www.football-data.co.uk/fixtures.csv, que NO trae hora de captura: cada descarga se guarda
  entera (data/quiniela/cuotas/fixtures_AAAAMMDDTHHMMSSZ.csv) y sus filas de SP1/SP2 se añaden a
  data/quiniela/cuotas/cuotas_capturadas.csv con la hora UTC de captura.
- Los parámetros M2 se ajustan con todas las temporadas completas (hasta 2025/26) y se guardan en
  data/laliga/v4/params_m2_produccion.json.
- Registro prospectivo propio (append-only, hash encadenado): data/prospectivo_2026_27/registro_v4_mercado.csv, con su
  congelación data/prospectivo_2026_27/congelacion_v4.json. No toca el registro ni las huellas de v1/v2.

Uso:
    python src/quiniela/mercado_v4.py congelar [--forzar --motivo ...]
    python src/quiniela/mercado_v4.py comprobar | verificar | evaluar
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/laliga")); sys.path.insert(0, str(ROOT / "src/laliga/v2")); sys.path.insert(0, str(ROOT / "src/laliga/v4"))
URL_FIXTURES = "https://www.football-data.co.uk/fixtures.csv"
DIR_CUOTAS = ROOT / "data/quiniela/cuotas"
CAPTURADAS = DIR_CUOTAS / "cuotas_capturadas.csv"
PARAMS = ROOT / "data/laliga/v4/params_m2_produccion.json"
REGISTRO = ROOT / "data/prospectivo_2026_27/registro_v4_mercado.csv"
CONGELACION = ROOT / "data/prospectivo_2026_27/congelacion_v4.json"
ARCHIVOS_V4 = ["src/laliga/v4/candidatos_v4.py", "src/laliga/v4/evaluar_v4.py", "src/quiniela/mercado_v4.py",
               "data/laliga/v4/seleccion.json", "data/laliga/v4/params_m2_produccion.json"]
COLS_CUOTA = ["AvgH", "AvgD", "AvgA", "MaxH", "MaxD", "MaxA", "B365H", "B365D", "B365A", "PPH", "PPD", "PPA"]
ZONA_MADRID = ZoneInfo("Europe/Madrid")
CAMPOS = ["reg_id", "congelado_utc", "temporada", "jornada", "fecha_corte", "cierre", "antes_del_cierre", "n", "local",
          "visitante", "division", "home_key", "away_key", "en_modelo", "fuente_v4", "p1_v4", "pX_v4", "p2_v4", "AvgH", "AvgD", "AvgA",
          "captura_cuota_utc", "p1_v2", "pX_v2", "p2_v2", "huella_v4", "hash_prev", "hash"]


# ---------------------------------------------------------------- cuotas
def descargar_fixtures(ahora: dt.datetime, *, texto: str | None = None) -> pd.DataFrame:
    """Baja fixtures.csv, lo guarda con su hora de captura y devuelve SP1/SP2 con la columna `captura_utc`."""
    if texto is None:
        req = urllib.request.Request(URL_FIXTURES, headers={"User-Agent": "Mozilla/5.0"})
        texto = urllib.request.urlopen(req, timeout=30).read().decode("utf-8-sig", errors="replace")
    sello = ahora.strftime("%Y%m%dT%H%M%SZ")
    DIR_CUOTAS.mkdir(parents=True, exist_ok=True)
    (DIR_CUOTAS / f"fixtures_{sello}.csv").write_text(texto, encoding="utf-8", newline="")
    import io
    df = pd.read_csv(io.StringIO(texto))
    df = df[df.Div.isin(["SP1", "SP2"])].copy()
    for c in COLS_CUOTA:
        if c not in df.columns:
            df[c] = np.nan
    df["captura_utc"] = ahora.strftime("%Y-%m-%dT%H:%M:%SZ")
    cols = ["captura_utc", "Div", "Date", "Time", "HomeTeam", "AwayTeam"] + COLS_CUOTA
    out = df[cols]
    if len(out):
        out.to_csv(CAPTURADAS, mode="a", header=not CAPTURADAS.exists(), index=False, encoding="utf-8")
    return out.reset_index(drop=True)


def probs_mercado(h, d, a) -> np.ndarray | None:
    o = np.array([h, d, a], float)
    if not np.isfinite(o).all() or (o <= 1).any():
        return None
    inv = 1 / o
    return inv / inv.sum()


def indice_nombres(hist: pd.DataFrame) -> dict:
    """(división, nombre de Football-Data) -> clave interna de equipo."""
    idx = {}
    for r in hist.sort_values("kickoff").itertuples(index=False):
        idx[(r.division, r.HomeTeam)] = r.home_key
        idx[(r.division, r.AwayTeam)] = r.away_key
    return idx


def cuotas_de_partidos(partidos: list[dict], fix: pd.DataFrame, hist: pd.DataFrame) -> dict:
    """n -> {'m': [p1,pX,p2] del mercado sin margen, 'avg': [H,D,A], 'captura_utc'} para los partidos en modelo con cuota."""
    idx = indice_nombres(hist)
    fila = {}
    for r in fix.itertuples(index=False):
        kh, ka = idx.get((r.Div, r.HomeTeam)), idx.get((r.Div, r.AwayTeam))
        if kh and ka:
            fila[(r.Div, kh, ka)] = r
    out = {}
    for p in partidos:
        if not p["en_modelo"]:
            continue
        r = fila.get((p["division"], p["rl"]["key"], p["rv"]["key"]))
        if r is None:
            continue
        m = probs_mercado(r.AvgH, r.AvgD, r.AvgA)
        if m is not None:
            out[p["n"]] = {"m": m, "avg": [float(r.AvgH), float(r.AvgD), float(r.AvgA)], "captura_utc": r.captura_utc}
    return out


# ---------------------------------------------------------------- calibración M2
def parametros_m2() -> dict:
    if PARAMS.exists():
        return json.loads(PARAMS.read_text(encoding="utf-8"))
    import evaluar_v4 as e4
    from candidatos_v4 import ajustar
    d = e4.cargar("25-26")
    m, v, el, r, y = e4.arrays(d)
    prm = ajustar("M2", m, y)
    out = {"candidato": "M2", "entrenado_hasta": "25-26", "n_partidos": int(len(d)), **prm}
    PARAMS.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return out


def calibrar(m: np.ndarray) -> np.ndarray:
    from candidatos_v4 import predecir
    q = parametros_m2()
    return predecir("M2", np.atleast_2d(m), parametros={k: q[k] for k in ("a", "b_X", "b_2")})[0]


# ---------------------------------------------------------------- congelación y registro
def _sha(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def huella_actual() -> dict:
    arch = {f: _sha(ROOT / f) for f in ARCHIVOS_V4}
    h = hashlib.sha256("".join(f"{k}:{arch[k]}\n" for k in sorted(arch)).encode()).hexdigest()[:16]
    return {"archivos": arch, "huella": h}


def congelar(forzar: bool = False, motivo: str = "congelación inicial") -> dict:
    parametros_m2()
    previo = json.loads(CONGELACION.read_text(encoding="utf-8")) if CONGELACION.exists() else None
    if previo and not forzar:
        raise FileExistsError("Ya existe congelacion_v4.json; usa --forzar --motivo '...'")
    h = huella_actual()
    man = {"descripcion": "Congelación de v4 (mercado Avg + calibración M2) para el registro prospectivo 2026/27.",
           "congelado_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "motivo": motivo,
           "huella": h["huella"], "archivos": h["archivos"], "parametros": parametros_m2(),
           "historial": (previo.get("historial", []) + [{"congelado_utc": previo["congelado_utc"], "huella": previo["huella"],
                                                         "motivo": previo["motivo"]}]) if previo else []}
    CONGELACION.write_text(json.dumps(man, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return man


def comprobar() -> tuple[bool, str, str]:
    if not CONGELACION.exists():
        return False, "", "No existe congelacion_v4.json"
    man = json.loads(CONGELACION.read_text(encoding="utf-8")); h = huella_actual()
    if man["huella"] != h["huella"]:
        cam = [f for f in h["archivos"] if h["archivos"][f] != man["archivos"].get(f)]
        return False, h["huella"], f"v4 no coincide con la congelación: {', '.join(cam)}"
    return True, h["huella"], "v4 intacto"


def _hash(prev: str, valores: list) -> str:
    return hashlib.sha256((prev + "|" + ";".join(str(v) for v in valores)).encode("utf-8")).hexdigest()


def _leer(ruta: Path) -> pd.DataFrame:
    return pd.read_csv(ruta, dtype=str, keep_default_na=False) if ruta.exists() else pd.DataFrame(columns=CAMPOS)


def verificar(ruta: Path | None = None) -> tuple[bool, str]:
    df = _leer(ruta or REGISTRO); prev = "GENESIS"
    for i, r in enumerate(df.itertuples(index=False)):
        if r.hash_prev != prev or _hash(prev, [getattr(r, c) for c in CAMPOS[:-2]]) != r.hash:
            return False, f"Cadena rota en la fila {i + 2} (reg_id={r.reg_id})."
        prev = r.hash
    return True, f"Registro v4 íntegro: {len(df)} filas, {df.reg_id.nunique() if len(df) else 0} congelaciones."


def registrar(res: dict, *, permitir_despues_cierre: bool = False, ahora: dt.datetime | None = None, ruta: Path | None = None) -> str:
    if res.get("estado") != "ok":
        raise ValueError("Solo se registra una predicción con estado 'ok'.")
    ruta = ruta or REGISTRO
    ok, msg = verificar(ruta)
    if not ok:
        raise RuntimeError(msg)
    intacto, huella, txt = comprobar()
    if not intacto:
        raise ValueError(f"Registro v4 NO realizado: {txt}.")
    df = _leer(ruta)
    if len(df.columns) and list(df.columns) != CAMPOS:
        raise RuntimeError("El registro v4 tiene columnas de otra versión.")
    jornada, temporada = str(res["jornada"]), str(res["temporada"])
    previos = df[(df.temporada == temporada) & (df.jornada == jornada)] if len(df) else df
    partidos = res["partidos"]
    if len(previos) and previos.huella_v4.iloc[-1] == huella:
        # segunda ejecución de la jornada: solo entran los partidos que ahora tienen cuota y antes no
        # (los ya registrados con cuota no se duplican; el registro previo no se modifica)
        con_cuota = set(previos[previos.fuente_v4 == "v4_mercado"].n.astype(str))
        partidos = [d for d in partidos if d["fuente_v4"] == "v4_mercado" and str(d["n"]) not in con_cuota]
        if not partidos:
            return f"v4: ya existe una congelación de la jornada {jornada} con esta huella; no se duplica."
    ahora = ahora or dt.datetime.fromisoformat(res["generado_utc"].replace("Z", "+00:00"))
    ahora = (ahora.replace(tzinfo=dt.timezone.utc) if ahora.tzinfo is None else ahora).astimezone(dt.timezone.utc)
    cierre, antes = res.get("cierre"), ""
    if cierre:
        lim = dt.datetime.strptime(cierre, "%d/%m/%Y %H:%M").replace(tzinfo=ZONA_MADRID).astimezone(dt.timezone.utc)
        if ahora >= lim and not permitir_despues_cierre:
            raise ValueError("v4: el cierre ya pasó; no se registra la jornada.")
        antes = str(ahora < lim)
    reg_id = f"R{len(df.reg_id.unique()) + 1:04d}" if len(df) else "R0001"
    prev = df.hash.iloc[-1] if len(df) else "GENESIS"
    filas = []
    for d in partidos:
        c = d.get("cuota_v4") or {}
        vals = [reg_id, ahora.strftime("%Y-%m-%dT%H:%M:%SZ"), temporada, jornada, res["fecha_corte"], cierre or "", antes,
                d["n"], d["local"], d["visitante"], d["division"] or "", *d.get("claves_v4", ["", ""]), d["en_modelo"], d["fuente_v4"],
                *d["v4"]["p"], *(c.get("avg") or ["", "", ""]), c.get("captura_utc", ""), *d["v2"]["p"], huella]
        h = _hash(prev, vals); filas.append(vals + [prev, h]); prev = h
    ruta.parent.mkdir(parents=True, exist_ok=True)
    nuevo = not ruta.exists()
    with open(ruta, "a", encoding="utf-8", newline="") as f:
        if nuevo:
            f.write(",".join(CAMPOS) + "\n")
        pd.DataFrame(filas, columns=CAMPOS).to_csv(f, header=False, index=False)
    return f"v4: registrada la congelación {reg_id} (jornada {jornada}, {len(filas)} partidos) en {ruta}"


def evaluar() -> str:
    """Log loss de v4, v2 y mercado crudo (cuota registrada) en los partidos con cuota y resultado ya jugado."""
    import predecir_v2 as pv
    df = _leer(REGISTRO)
    if not len(df):
        return "Registro v4 vacío."
    df = df[df.fuente_v4 == "v4_mercado"].drop_duplicates(["temporada", "jornada", "n"], keep="first")
    jug = []
    for tmp in sorted(set(df.temporada)):
        fich = sorted(str(p) for p in (ROOT / "data/laliga").glob(f"SP[12]_{tmp}_*.csv"))
        if fich:
            jug.append(pv.leer_extra(fich, tmp))
    if not jug:
        return f"{len(df)} partidos v4 registrados; sin resultados descargados todavía."
    jug = pd.concat(jug).drop_duplicates(["division", "home_key", "away_key"], keep="last")
    d = df.merge(jug[["division", "home_key", "away_key", "target", "kickoff"]], on=["division", "home_key", "away_key"])
    d = d[d.kickoff >= pd.to_datetime(d.fecha_corte)]
    if not len(d):
        return f"{len(df)} partidos v4 registrados; ninguno jugado todavía."
    y = d.target.to_numpy(int)
    P = {"v4": d[["p1_v4", "pX_v4", "p2_v4"]].to_numpy(float), "v2": d[["p1_v2", "pX_v2", "p2_v2"]].to_numpy(float),
         "mercado": np.array([probs_mercado(*r) for r in d[["AvgH", "AvgD", "AvgA"]].to_numpy(float)])}
    ll = {k: float(-np.log(np.clip(v[np.arange(len(y)), y], 1e-12, 1)).mean()) for k, v in P.items()}
    ac = {k: float((v.argmax(1) == y).mean()) for k, v in P.items()}
    return (f"Partidos jugados con cuota: {len(d)}. Log loss " + ", ".join(f"{k} {ll[k]:.4f}" for k in P)
            + ". Acierto " + ", ".join(f"{k} {ac[k]:.3f}" for k in P) + ". (Muestra pequeña: no concluyente.)")


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("congelar", "comprobar", "verificar", "evaluar"))
    ap.add_argument("--forzar", action="store_true"); ap.add_argument("--motivo", default="congelación inicial")
    a = ap.parse_args(argv)
    if a.cmd == "congelar":
        print(json.dumps(congelar(a.forzar, a.motivo)["huella"]))
    elif a.cmd == "comprobar":
        print(comprobar()[2])
    elif a.cmd == "verificar":
        print(verificar()[1])
    else:
        print(evaluar())
    return 0


if __name__ == "__main__":
    for _f in (sys.stdout, sys.stderr):
        if hasattr(_f, "reconfigure"):
            _f.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
