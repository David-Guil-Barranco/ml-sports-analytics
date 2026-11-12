"""Registro prospectivo 2026/27 de v1 y v2 (append-only, encadenado por hash).

PENDIENTE DE CONFIRMACIÓN DE DAVID: nada se registra salvo que se ejecute `predecir_jornada.py --registrar` o
`registro_prospectivo.py registrar <json>`. Los modelos y reglas deben quedar congelados antes de empezar (ver AGENTS.md).

Cada ejecución añade al final de data/prospectivo_2026_27/registro_prospectivo.csv una fila por partido con las
probabilidades de v1 y v2, el instante UTC de congelación, la versión del código y un hash encadenado con la fila
anterior (si alguien modifica una fila antigua, `verificar` lo detecta). Nunca se reescribe el archivo.

Uso:
    python src/quiniela/registro_prospectivo.py registrar outputs/jornada_actual.json
    python src/quiniela/registro_prospectivo.py verificar
    python src/quiniela/registro_prospectivo.py evaluar     # log loss/acierto v1 vs v2 con los resultados ya jugados
"""
from __future__ import annotations

import datetime as dt
import hashlib
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
REGISTRO = ROOT / "data/prospectivo_2026_27/registro_prospectivo.csv"
ZONA_MADRID = ZoneInfo("Europe/Madrid")
CAMPOS = ["reg_id", "congelado_utc", "temporada", "jornada", "fecha_corte", "cierre", "antes_del_cierre", "n",
          "local", "visitante", "division", "en_modelo", "fuente_prob", "p1_v1", "pX_v1", "p2_v1",
          "p1_v2", "pX_v2", "p2_v2", "version_codigo", "hash_prev", "hash"]
ARCHIVOS_VERSION = ["src/laliga/modelo_base.py", "src/laliga/v2/elo_v2.py", "src/laliga/v2/evaluar_v2.py",
                    "src/laliga/v2/predecir_v2.py", "data/laliga/v2/params_elo_v2.json",
                    "src/quiniela/predecir_jornada.py"]


def version_codigo() -> str:
    h = hashlib.sha256()
    for f in sorted(set(ARCHIVOS_VERSION)):
        h.update((ROOT / f).read_bytes())
    try:
        git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:  # noqa: BLE001
        git = ""
    return f"git:{git or 'n/d'};sha256:{h.hexdigest()[:16]}"


def _hash(prev: str, valores: list) -> str:
    return hashlib.sha256((prev + "|" + ";".join(str(v) for v in valores)).encode("utf-8")).hexdigest()


def _leer() -> pd.DataFrame:
    if not REGISTRO.exists():
        return pd.DataFrame(columns=CAMPOS)
    return pd.read_csv(REGISTRO, dtype=str, keep_default_na=False)


def verificar(ruta: Path | None = None) -> tuple[bool, str]:
    df = _leer() if ruta is None else (pd.read_csv(ruta, dtype=str, keep_default_na=False) if ruta.exists() else pd.DataFrame(columns=CAMPOS))
    prev = "GENESIS"
    for i, r in enumerate(df.itertuples(index=False)):
        if r.hash_prev != prev or _hash(prev, [getattr(r, c) for c in CAMPOS[:-2]]) != r.hash:
            return False, f"Cadena rota en la fila {i + 2} del registro (reg_id={r.reg_id})."
        prev = r.hash
    return True, f"Registro íntegro: {len(df)} filas, {df.reg_id.nunique() if len(df) else 0} congelaciones."


def registrar(res: dict, *, permitir_despues_cierre: bool = False, ahora: dt.datetime | None = None, ruta: Path | None = None) -> str:
    if res.get("estado") != "ok":
        raise ValueError("Solo se registra una predicción con estado 'ok'.")
    ruta = ruta or REGISTRO
    ok, msg = verificar(ruta)
    if not ok:
        raise RuntimeError(msg)
    df = _leer() if ruta == REGISTRO else (pd.read_csv(ruta, dtype=str, keep_default_na=False) if ruta.exists() else pd.DataFrame(columns=CAMPOS))
    ver = version_codigo()
    jornada = str(res.get("jornada", ""))
    temporada = str(res.get("temporada", ""))
    previos = df[(df.temporada == temporada) & (df.jornada == jornada)] if len(df) else df
    if len(previos) and previos.version_codigo.iloc[-1] == ver:
        return f"Ya existe una congelación para jornada {jornada} con este código ({ver}); no se duplica."
    if ahora is None:
        generado = res.get("generado_utc")
        ahora = dt.datetime.fromisoformat(generado.replace("Z", "+00:00")) if generado else dt.datetime.now(dt.timezone.utc)
    if ahora.tzinfo is None:
        ahora = ahora.replace(tzinfo=dt.timezone.utc)
    ahora = ahora.astimezone(dt.timezone.utc)
    cierre = res.get("cierre")
    if cierre:
        try:
            desde_cierre = dt.datetime.strptime(cierre, "%d/%m/%Y %H:%M").replace(tzinfo=ZONA_MADRID)
            if ahora >= desde_cierre.astimezone(dt.timezone.utc) and not permitir_despues_cierre:
                raise ValueError("El cierre ya pasó; no se registra la jornada.")
            antes = str(ahora < desde_cierre.astimezone(dt.timezone.utc))
        except ValueError as e:
            if "ya pasó" in str(e):
                raise
            antes = ""
    reg_id = f"R{len(df.reg_id.unique()) + 1:04d}" if len(df) else "R0001"
    prev = df.hash.iloc[-1] if len(df) else "GENESIS"
    if not cierre:
        antes = ""
    filas = []
    for d in res["partidos"]:
        vals = [reg_id, ahora.strftime("%Y-%m-%dT%H:%M:%SZ"), res["temporada"], res["jornada"], res["fecha_corte"],
                cierre or "", antes, d["n"], d["local"], d["visitante"], d["division"] or "", d["en_modelo"],
                d["fuente_prob"], *d["v1"]["p"], *d["v2"]["p"], ver]
        h = _hash(prev, vals)
        filas.append(vals + [prev, h])
        prev = h
    ruta.parent.mkdir(parents=True, exist_ok=True)
    nuevo = not ruta.exists()
    with open(ruta, "a", encoding="utf-8", newline="") as f:  # modo append: nunca se reescribe
        if nuevo:
            f.write(",".join(CAMPOS) + "\n")
        pd.DataFrame(filas, columns=CAMPOS).to_csv(f, header=False, index=False)
    return f"Registrada la congelación {reg_id} (jornada {res['jornada']}, {len(filas)} partidos) en {ruta}"


def evaluar() -> str:
    sys.path.insert(0, str(ROOT / "src/laliga")); sys.path.insert(0, str(ROOT / "src/quiniela"))
    import predecir_jornada as pj
    ok, msg = verificar()
    if not ok:
        return msg
    df = _leer()
    if df.empty:
        return "El registro está vacío."
    df = df[(df.en_modelo == "True") & (df.antes_del_cierre != "False")]
    df = df.sort_values("congelado_utc").drop_duplicates(["temporada", "jornada", "n"], keep="first")  # primera congelación
    hist = pj.cargar_historial("26-27")
    hist = hist[hist.season == "26-27"]
    import backtest_tarjetas_oficiales_premios as bt
    hist = hist.assign(h=hist.home_name_key.map(bt.card_team_key), a=hist.away_name_key.map(bt.card_team_key))
    filas = []
    for r in df.itertuples(index=False):
        k1, k2 = bt.card_team_key(r.local.replace("(M)", "").strip()), bt.card_team_key(r.visitante.replace("(M)", "").strip())
        m = hist[(hist.h == k1) & (hist.a == k2) & (hist.kickoff >= pd.Timestamp(r.fecha_corte))]
        if len(m):
            filas.append((r, int(m.target.iloc[0])))
    if not filas:
        return "Ningún partido registrado tiene aún resultado posterior al corte."
    y = np.array([t for _, t in filas])
    out = []
    for v in ("v1", "v2"):
        p = np.clip(np.array([[float(getattr(r, f"p{s}_{v}")) for s in ("1", "X", "2")] for r, _ in filas]), 1e-12, 1)
        out.append(f"{v}: n={len(y)} acierto={float((p.argmax(1) == y).mean()):.2%} "
                   f"log loss={float(-np.log(p[np.arange(len(y)), y]).mean()):.4f} "
                   f"Brier={float(np.square(p - np.eye(3)[y]).sum(1).mean()):.4f}")
    return "\n".join(out)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "verificar"
    if cmd == "registrar":
        import json
        print(registrar(json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))))
    elif cmd == "evaluar":
        print(evaluar())
    else:
        print(verificar()[1])
