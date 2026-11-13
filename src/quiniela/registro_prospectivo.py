"""Registro prospectivo 2026/27 de v1 y v2 (append-only, encadenado por hash).

ACTIVO desde el 2026-11-13: `predecir_jornada.py` registra automáticamente antes del cierre (salvo `--no-registrar`).
Solo se registra si v1 y v2 coinciden con la congelación de data/prospectivo_2026_27/congelacion_modelos.json
(ver src/quiniela/congelacion.py); si alguien cambia el código o los parámetros de un modelo, el registro se niega.

Cada ejecución añade al final de data/prospectivo_2026_27/registro_prospectivo.csv una fila por partido con las
probabilidades de v1 y v2, el instante UTC de congelación, la versión del código y un hash encadenado con la fila
anterior (si alguien modifica una fila antigua, `verificar` lo detecta). Nunca se reescribe el archivo.

Uso:
    python src/quiniela/registro_prospectivo.py registrar outputs/jornada_actual.json
    python src/quiniela/registro_prospectivo.py verificar
    python src/quiniela/registro_prospectivo.py evaluar     # log loss/acierto/Brier de v1, v2 y mercado con los resultados ya jugados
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
          "p1_v2", "pX_v2", "p2_v2", "huella_v1", "huella_v2", "version_codigo", "hash_prev", "hash"]
sys.path.insert(0, str(ROOT / "src/quiniela"))
import congelacion as cg  # noqa: E402


def estado_congelacion() -> dict:
    return cg.comprobar()


def version_codigo(estado: dict | None = None) -> str:
    """git + huellas de v1, v2 y del código de la herramienta (flujo)."""
    e = estado or estado_congelacion()
    h = e["huellas"]
    return f"git:{cg.git_commit()};v1:{h['v1']};v2:{h['v2']};flujo:{h['flujo']}"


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
    if len(df.columns) and list(df.columns) != CAMPOS:
        raise RuntimeError(f"{ruta} tiene columnas de otra versión del registro; no se mezcla. Revisa el archivo.")
    estado = estado_congelacion()
    if not estado["intacta"]:
        raise ValueError("Registro prospectivo NO realizado: v1/v2 no coinciden con la congelación "
                         f"({'; '.join(estado['cambios'][:5])}). Ver src/quiniela/congelacion.py.")
    ver = version_codigo(estado)
    jornada = str(res.get("jornada", ""))
    temporada = str(res.get("temporada", ""))
    previos = df[(df.temporada == temporada) & (df.jornada == jornada)] if len(df) else df
    sin_git = lambda v: v.split(";", 1)[-1]  # noqa: E731  (un commit de documentación no crea otra congelación)
    if len(previos) and sin_git(previos.version_codigo.iloc[-1]) == sin_git(ver):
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
                d["fuente_prob"], *d["v1"]["p"], *d["v2"]["p"], estado["huellas"]["v1"], estado["huellas"]["v2"], ver]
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


COLUMNAS_MERCADO = (("AvgCH", "AvgCD", "AvgCA"), ("AvgH", "AvgD", "AvgA"), ("B365CH", "B365CD", "B365CA"), ("B365H", "B365D", "B365A"))


def probabilidades_mercado(temporada: str) -> dict:
    """(fecha, local, visitante) -> probabilidades sin margen de las cuotas de Football-Data (solo referencia de evaluación;
    nunca entran en el predictor). Prefiere la media de cierre; si no, la media previa o Bet365."""
    sys.path.insert(0, str(ROOT / "src/laliga"))
    import modelo_base as common
    import backtest_tarjetas_oficiales_premios as bt
    out = {}
    for p in sorted((ROOT / "data/laliga").glob(f"SP[12]_{temporada}_*.csv")):
        f = pd.read_csv(p, encoding="utf-8-sig")
        for d in f.to_dict("records"):
            for cols in COLUMNAS_MERCADO:
                try:
                    o = np.array([float(d[c]) for c in cols])
                except (KeyError, TypeError, ValueError):
                    continue
                if np.isfinite(o).all() and (o > 1).all():
                    fecha = pd.to_datetime(d["Date"], dayfirst=True, errors="coerce")
                    if pd.notna(fecha):
                        k = (fecha.normalize(), bt.card_team_key(common.team_key(d["HomeTeam"])), bt.card_team_key(common.team_key(d["AwayTeam"])))
                        out[k] = (1 / o) / (1 / o).sum()
                    break
    return out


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
    mercado = probabilidades_mercado("26-27")
    filas = []
    for r in df.itertuples(index=False):
        k1, k2 = bt.card_team_key(r.local.replace("(M)", "").strip()), bt.card_team_key(r.visitante.replace("(M)", "").strip())
        m = hist[(hist.h == k1) & (hist.a == k2) & (hist.kickoff >= pd.Timestamp(r.fecha_corte))]
        if len(m):
            filas.append((r, int(m.target.iloc[0]), mercado.get((m.kickoff.iloc[0].normalize(), m.h.iloc[0], m.a.iloc[0]))))
    if not filas:
        return "Ningún partido registrado tiene aún resultado posterior al corte."
    y = np.array([t for _, t, _ in filas])

    def linea(nombre, p, yy):
        p = np.clip(p, 1e-12, 1)
        return (f"{nombre}: n={len(yy)} acierto={float((p.argmax(1) == yy).mean()):.2%} "
                f"log loss={float(-np.log(p[np.arange(len(yy)), yy]).mean()):.4f} "
                f"Brier={float(np.square(p - np.eye(3)[yy]).sum(1).mean()):.4f}")
    out = ["Todos los partidos con resultado:"]
    for v in ("v1", "v2"):
        out.append("  " + linea(v, np.array([[float(getattr(r, f"p{s}_{v}")) for s in ("1", "X", "2")] for r, _, _ in filas]), y))
    con_m = [(r, t, m) for r, t, m in filas if m is not None]
    out.append(f"Mismos partidos con cuotas de cierre/medias en Football-Data (referencia de mercado, {len(con_m)} de {len(filas)}):")
    if con_m:
        ym = np.array([t for _, t, _ in con_m])
        for v in ("v1", "v2"):
            out.append("  " + linea(v, np.array([[float(getattr(r, f"p{s}_{v}")) for s in ("1", "X", "2")] for r, _, _ in con_m]), ym))
        out.append("  " + linea("mercado", np.array([m for _, _, m in con_m]), ym))
    return "\n".join(out)


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    cmd = sys.argv[1] if len(sys.argv) > 1 else "verificar"
    if cmd == "registrar":
        import json
        print(registrar(json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))))
    elif cmd == "evaluar":
        print(evaluar())
    else:
        print(verificar()[1])
