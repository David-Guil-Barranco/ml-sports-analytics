"""predecir_jornada: probabilidades v1 y v2 de la jornada abierta de La Quiniela + propuesta de columna/dobles.

Uso (desde la raíz del repositorio; en Windows con la .venv del proyecto):
    .venv\\Scripts\\python.exe src\\quiniela\\predecir_jornada.py
    .venv\\Scripts\\python.exe src\\quiniela\\predecir_jornada.py --descargar-resultados --presupuesto 12
    python src/quiniela/predecir_jornada.py --sin-red --proximos p.json --fecha f.json --estadisticas e.json

Escribe SIEMPRE (también si falla, con "estado": "error") outputs/jornada_actual.json y outputs/jornada_actual.csv.
El formato está documentado en AGENTS.md (schema_version 2). Código de salida: 0 ok, 1 error.

Datos que necesita (ver AGENTS.md): (1) la jornada abierta, que se descarga de la API de SELAE exactamente como
hace seguimiento_excel.py (o se pasa con --sin-red); (2) los resultados de 2026/27 hasta hoy en
data/laliga/SP1_26-27_*.csv y SP2_26-27_*.csv. Sin cuotas como variables. Los partidos que no son de Primera/Segunda
masculinas (fútbol femenino, selecciones, otras ligas, equipos filiales no cubiertos) NO tienen modelo: se marcan
`en_modelo: false` y para la propuesta se usan los % del público de LAE si están disponibles (o la frecuencia histórica).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import subprocess
import sys
import urllib.request
import warnings
import shutil
import tempfile
from datetime import date
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import poisson

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
for sub in ("src/quiniela", "src/laliga", "src/laliga/v2"):
    sys.path.insert(0, str(ROOT / sub))
SALIDA_JSON = ROOT / "outputs/jornada_actual.json"
SALIDA_CSV = ROOT / "outputs/jornada_actual.csv"
SCHEMA_VERSION = 2
CONFIG = ROOT / "src/quiniela/config_modelo.json"
CALIBRACION = ROOT / "data/quiniela/v2/calibracion_publico.json"
PRECIO = 0.75
SIGNOS = ["1", "X", "2"]
log = logging.getLogger("predecir_jornada")


# ------------------------------------------------------------------ utilidades
def viernes_semana(fecha: dt.date) -> dt.datetime:
    """Viernes 00:00 de la semana de Quiniela de `fecha` (igual que modelo_base.add_week_card_dates)."""
    return dt.datetime.combine(fecha - dt.timedelta(days=(fecha.weekday() - 4) % 7), dt.time())


def descargar_resultados(temporada: str) -> list[str]:
    if temporada != "26-27":
        raise ValueError("La descarga automática solo está habilitada para la temporada 26-27.")
    cod = "2627"
    hechos = []
    for div in ("SP1", "SP2"):
        url = f"https://www.football-data.co.uk/mmz4281/{cod}/{div}.csv"
        destino = ROOT / f"data/laliga/{div}_{temporada}_football-data.csv"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            contenido = r.read()
        nuevo = pd.read_csv(pd.io.common.BytesIO(contenido))
        requeridas = {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"}
        if not requeridas.issubset(nuevo.columns):
            raise ValueError(f"{div}: faltan columnas requeridas en Football-Data.")
        fechas = pd.to_datetime(nuevo["Date"], dayfirst=True, errors="coerce")
        goles_l = pd.to_numeric(nuevo["FTHG"], errors="coerce")
        goles_v = pd.to_numeric(nuevo["FTAG"], errors="coerce")
        ftr = nuevo["FTR"].fillna("").astype(str).str.strip().str.upper()
        pendiente = goles_l.isna() & goles_v.isna() & ftr.eq("")
        esperado = np.where(goles_l > goles_v, "H", np.where(goles_l == goles_v, "D", "A"))
        incoherente = (~pendiente) & (goles_l.isna() | goles_v.isna() | (ftr.to_numpy() != esperado))
        if fechas.isna().any() or incoherente.any():
            raise ValueError(f"{div}: fechas o resultados inválidos/incoherentes.")
        if nuevo.duplicated(["Date", "HomeTeam", "AwayTeam"]).any():
            raise ValueError(f"{div}: hay partidos duplicados.")
        if destino.exists():
            local = pd.read_csv(destino)
            if len(nuevo) < len(local):
                raise ValueError(f"{div}: descarga más corta que el archivo local ({len(nuevo)} < {len(local)}).")
            backup = destino.with_suffix(destino.suffix + ".bak")
            shutil.copy2(destino, backup)
        destino.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=destino.name, suffix=".tmp", dir=destino.parent)
        try:
            with open(fd, "wb") as f:
                f.write(contenido)
            Path(tmp).replace(destino)
        finally:
            Path(tmp).unlink(missing_ok=True)
        hechos.append(destino.name)
    return hechos


_IMPORTE = r"([\d.]+,\d{2})"


def _eur(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))


def extraer_datos_nota(texto: str) -> dict:
    """Extrae datos de una nota oficial de prensa de La Quiniela (texto de pdfplumber o pypdf).

    Devuelve recaudación, apuestas estimadas (recaudación / 0,75), acertantes de Pleno al 15 y el bote que pasa a la jornada
    siguiente. La nota NO publica el importe del bote: solo dice "BOTE" cuando nadie acierta el Pleno al 15. Por eso
    `bote_eur` vale 0.0 si hubo acertantes (la Categoría Especial se reparte y se reinicia), el importe si la nota lo cita
    y None si hay BOTE sin importe (desconocido; hay que darlo a mano con --bote).
    """
    m = (re.search(r"recaudaci.n de esta jornada ascendi. a[ \t]*" + _IMPORTE, texto, re.I)
         or re.search(_IMPORTE + r"\s*\.?-?\s*euros\s*La recaudaci.n de esta jornada", texto, re.I))  # pypdf desordena
    if not m:
        raise ValueError("La nota no contiene la línea de recaudación reconocida.")
    recaudacion = _eur(m.group(1))
    pleno = re.search(r"Pleno al 15\s+(\d[\d.]*)\s+(" + _IMPORTE[1:-1] + r"|BOTE)", texto)
    acertantes = int(pleno.group(1).replace(".", "")) if pleno else None
    premio_pleno = _eur(pleno.group(2)) if pleno and pleno.group(2) != "BOTE" else None
    bote = None
    for patron in (r"BOTE[^\n\r]{0,180}?" + _IMPORTE + r"\s*(?:euros|€)",
                   r"BOTE[^\n\r]{0,180}?ganar\s+" + _IMPORTE + r"\s*(?:euros|€)"):
        bm = re.search(patron, texto, re.I)
        if bm:
            bote = _eur(bm.group(1))
            break
    if bote is None and acertantes is not None and acertantes >= 1:
        bote = 0.0
    jn = re.search(r"Jornada\s+(\d+)\S*\s+de la temporada\s+(\d{4})-(\d{4})", texto)
    return {"recaudacion_eur": recaudacion, "bote_eur": bote, "pleno15_acertantes": acertantes,
            "pleno15_premio_unitario": premio_pleno, "jornada": int(jn.group(1)) if jn else None,
            "apuestas_estimadas": recaudacion / PRECIO, "fuente": "pdf"}


def texto_pdf(contenido: bytes) -> str:
    """Texto de la nota con pdfplumber (pypdf desordena la tabla de premios, por eso no se usa como respaldo)."""
    from io import BytesIO
    import pdfplumber
    with pdfplumber.open(BytesIO(contenido)) as pdf:
        return "\n".join(pg.extract_text() or "" for pg in pdf.pages)


def descargar_pdf(url: str) -> bytes | None:
    """Descarga con curl_cffi (el antibots de SELAE da 403 a urllib); None si no es un PDF."""
    try:
        from curl_cffi import requests as cr
        r = cr.get(url, impersonate="chrome", timeout=20)
        contenido = r.content if r.status_code == 200 else b""
    except ImportError:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                contenido = resp.read()
        except Exception:  # noqa: BLE001
            return None
    except Exception:  # noqa: BLE001
        return None
    return contenido if contenido[:4] == b"%PDF" else None


def descargar_datos_nota(fecha_referencia: date, cache: Path | None = None,
                         jornada_esperada: int | None = None) -> dict | None:
    """Busca la nota de prensa más reciente anterior al sorteo (patrón de URL de SELAE; solo se acepta un PDF válido).

    Si se da `jornada_esperada` (la anterior a la abierta), se descartan las notas cuya jornada sea otra
    (una nota que falte o una jornada entre semana daría bote y recaudación ajenos).
    El PDF válido se guarda en `cache` (data/quiniela/selae_cache/notas_prensa/ por defecto)."""
    cache = cache if cache is not None else ROOT / "data/quiniela/selae_cache/notas_prensa"
    for delta in range(1, 9):
        f = fecha_referencia - dt.timedelta(days=delta)
        nombre = f"NOTA_DE_PRENSA_LA_QUINIELA_{f.day:02d}_{f.month:02d}_{f:%y}.pdf"
        url = "https://www.loteriasyapuestas.es/f/loterias/documentos/Quiniela/Notas%20de%20prensa/" + nombre
        f_cache = cache / nombre
        contenido = f_cache.read_bytes() if f_cache.exists() else descargar_pdf(url)
        if not contenido:
            continue
        try:
            datos = extraer_datos_nota(texto_pdf(contenido))
        except Exception:  # noqa: BLE001
            continue
        if jornada_esperada is not None and datos.get("jornada") not in (None, jornada_esperada):
            continue
        cache.mkdir(parents=True, exist_ok=True)
        if not f_cache.exists():
            f_cache.write_bytes(contenido)
        return {**datos, "url": url, "fecha_nota": f.isoformat()}
    return None


def _jornada_previa(j: dict) -> int | None:
    """Número de la jornada anterior a la abierta; None si no se conoce o es la 1 (cambio de temporada)."""
    try:
        n = int(j.get("jornada")) - 1
    except (TypeError, ValueError):
        return None
    return n if n >= 1 else None


def cargar_historial(temporada: str):
    import evaluar_historico_sp1_sp2 as ev
    import predecir_v2 as pv
    hist = ev.load_spain()
    extras = sorted(str(p) for p in (ROOT / "data/laliga").glob(f"SP[12]_{temporada}_*.csv"))
    if extras:
        # un único bloque por fuente; los duplicados (misma fecha, división y equipos) se resuelven quedándose con el último
        ex = pv.leer_extra(extras, temporada)
        hist = pd.concat([hist, ex[hist.columns.intersection(ex.columns)]], ignore_index=True)
    hist = hist.drop_duplicates(["kickoff", "division", "home_key", "away_key"], keep="last")
    return hist.sort_values("kickoff").reset_index(drop=True)


def catalogo_equipos(hist: pd.DataFrame, temporada: str) -> dict[str, dict]:
    """Clave de equipo (alias de tarjeta) -> división actual y clave interna, con equipos de las últimas 3 temporadas."""
    import backtest_tarjetas_oficiales_premios as bt
    reciente = hist[hist.season >= f"{int(temporada[:2]) - 2:02d}-{int(temporada[:2]) - 1:02d}"].sort_values("kickoff")
    cat: dict[str, dict] = {}
    for r in reciente.itertuples(index=False):
        for lado in ("home", "away"):
            nk = getattr(r, f"{lado}_name_key")
            cat[bt.card_team_key(nk)] = {"name_key": nk, "key": getattr(r, f"{lado}_key"), "division": r.division}
    return cat


def resolver(nombre: str, cat: dict) -> dict | None:
    import backtest_tarjetas_oficiales_premios as bt
    import seguimiento_excel as se
    n = " ".join(str(nombre).split())
    if n.lower().endswith("(f)"):
        return None
    base = n[:-3].strip() if n.lower().endswith("(m)") else n
    k = bt.card_team_key(base)
    if k in cat:
        return cat[k]
    if k.endswith(" b") or k.endswith(" ii"):
        # filiales: solo coincidencia exacta, tolerando el prefijo "Real" ("Real Sociedad B" / "Sociedad B")
        sin = lambda t: t.replace("real ", "", 1) if t.startswith("real ") else t  # noqa: E731
        iguales = [c for c in cat if sin(c) == sin(k)]
        return cat[iguales[0]] if len(iguales) == 1 else None
    tn = se._tokens(base)
    exactos = [c for c in cat if se._tokens(c) == tn]
    if len(exactos) == 1:
        return cat[exactos[0]]
    sub = [c for c in cat if tn <= se._tokens(c) and not c.endswith(" b")]
    return cat[sub[0]] if len(sub) == 1 else None


def obtener_jornada(a) -> dict:
    import seguimiento_excel as se
    if a.sin_red:
        proximos = json.loads(Path(a.proximos).read_text(encoding="utf-8"))
        fecha = json.loads(Path(a.fecha).read_text(encoding="utf-8"))
        est = json.loads(Path(a.estadisticas).read_text(encoding="utf-8")) if a.estadisticas else None
        abiertos = [p for p in proximos if p.get("estado") == "abierto"]
        if not abiertos:
            raise RuntimeError("No hay jornada abierta en --proximos")
        j = se.construir_jornada_abierta(abiertos[0], fecha, est)
        fecha_sorteo = str(abiertos[0]["fecha"])[:10]
    else:
        proximos = se.descargar_proximos()
        j = se.descargar_jornada_abierta(proximos)
        abiertos = [p for p in proximos if p.get("estado") == "abierto"]
        fecha_sorteo = str(abiertos[0]["fecha"])[:10] if abiertos else None
    if not j:
        raise RuntimeError("No hay jornada abierta (o no se pudo leer la lista de partidos). "
                           "Prueba más tarde o usa --sin-red con los JSON de la API.")
    j["fecha_sorteo"] = fecha_sorteo
    return j


def pleno_probs(lh: float, la: float) -> list[float]:
    def cat(l):
        p = [poisson.pmf(g, l) for g in range(3)]
        return p + [1 - sum(p)]
    return cat(lh) + cat(la)


def propuesta(probs: np.ndarray, presupuesto: float) -> dict:
    import cartera
    max_col = max(1, int(presupuesto // PRECIO))
    marcas, lineas, _ = cartera.choose_system_13plus(probs, max_col)
    cols = cartera.expand_system(marcas)
    signos = ["".join(SIGNOS[i] for i in sorted(m)) for m in marcas]
    return {"presupuesto_eur": presupuesto, "columnas": int(lineas), "coste_eur": round(lineas * PRECIO, 2),
            "p13_estimada": round(float(cartera.probability_13plus(probs, cols)), 5),
            "signos_por_partido": signos, "columna_base": "".join(SIGNOS[int(i)] for i in probs.argmax(1)),
            "dobles": [i + 1 for i, s in enumerate(signos) if len(s) == 2],
            "triples": [i + 1 for i, s in enumerate(signos) if len(s) == 3]}


def config_modelo() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def propuesta_ev(P: np.ndarray, pct: list, pleno_in: dict | None, p15: dict | None, a, modelo: str, columnas_prob: list | None) -> dict:
    """Propuesta que maximiza el EV pari-mutuel con el % del público; ver docs/quiniela/ev_pari_mutuel.md."""
    import ev_quiniela as evq
    import reglas_premios as rg
    q = np.array(pct, float); q = q / q.sum(1, keepdims=True)
    escala = np.array(a.lam_escala) if a.lam_escala else np.array(json.loads(CALIBRACION.read_text())["escala_concentracion"])
    pp = pq = None
    if pleno_in:
        qa, qb = np.array(pleno_in[0], float), np.array(pleno_in[1], float)
        pq = np.outer(qa / qa.sum(), qb / qb.sum()).ravel()
        pp = (np.outer(p15["p_goles_local"], p15["p_goles_visitante"]).ravel() if p15 and p15.get("en_modelo") and p15.get("p_goles_local") else pq)
    T = a.apuestas
    m = evq.ModeloEV(P, q, T, bote=a.bote, pleno_p=pp, pleno_q=pq, lam_escala=escala)
    max_col = max(1, int(a.presupuesto // rg.PRECIO_COLUMNA))
    marcas, cols = evq.sistema_max_ev(m, max_col)
    coste = len(cols) * rg.PRECIO_COLUMNA
    ev_tot = m.ev_exacto(cols)
    out = {"estado": "ok", "fiable": True, "modelo": modelo, "objetivo": "maximizar EV pari-mutuel", "presupuesto_eur": a.presupuesto, "columnas": len(cols),
           "coste_eur": round(coste, 2), "ev_total_eur": round(ev_tot, 2), "ev_por_euro": round(ev_tot / coste, 4),
           "signos_por_partido": ["".join(SIGNOS[i] for i in sorted(mk)) for mk in marcas],
           "dobles": [i + 1 for i, mk in enumerate(marcas) if len(mk) == 2],
           "columnas_lista": ["".join(SIGNOS[i] for i in c) for c in cols][:200],
           "p13_estimada": None,
           "pleno15": None, "supuestos": {"apuestas_estimadas": T, "recaudacion_eur": round(m.recaudacion), "bote_eur": a.bote,
                                          "factor_concentracion_publico": [round(float(x), 2) for x in escala],
                                          "fuente_bote_apuestas": a.fuente_bote_apuestas,
                                          "fuentes": {"bote": a.fuente_bote, "apuestas": a.fuente_apuestas},
                                          "nota_pdf": a.datos_nota_pdf,
                                          "reglas": "SELAE 2017/18: 47,5 % a categorías 14-10 (16/7,5/7,5/7,5/9) y 7,5 % + bote a Especial"}}
    if m.pleno_idx is not None:
        et = ["0", "1", "2", "M"]
        out["pleno15"] = f"{et[m.pleno_idx // 4]}-{et[m.pleno_idx % 4]}"
    try:
        import cartera
        out["p13_estimada"] = round(float(cartera.probability_13plus(P, [tuple(c) for c in cols])), 5)
    except Exception:  # noqa: BLE001
        pass
    if columnas_prob:
        evp = m.ev_exacto(columnas_prob)
        out["comparacion_max_prob"] = {"ev_por_euro": round(evp / (len(columnas_prob) * rg.PRECIO_COLUMNA), 4), "columnas": len(columnas_prob)}
    out["aviso"] = ("EV bajo el supuesto de público independiente entre partidos con los % de LAE, corregido por un factor de concentración "
                    "ajustado con 62 jornadas; no hay histórico de % de público para validarlo. Un EV/€ < 1 significa pérdida esperada. "
                    "ESTE EV ESTÁ SOBREESTIMADO: en el backtest de 62 tarjetas el modelo predecía 0,64-1,13 €/€ para las carteras de máximo EV y el retorno real fue 0,19-0,34 €/€. "
                    "Ver docs/quiniela/ev_pari_mutuel.md.")
    return out


# ------------------------------------------------------------------ principal
def generar(a) -> dict:
    import predecir_v2 as pv
    ahora = dt.datetime.now(dt.timezone.utc) if not a.ahora else dt.datetime.fromisoformat(a.ahora)
    ahora = ahora.replace(tzinfo=dt.timezone.utc) if ahora.tzinfo is None else ahora.astimezone(dt.timezone.utc)
    avisos: list[str] = []
    if a.descargar_resultados:
        try:
            log.info("Resultados descargados: %s", descargar_resultados(a.temporada))
        except Exception as e:  # noqa: BLE001
            avisos.append(f"No se pudieron descargar los resultados de Football-Data ({e}); se usan los CSV locales.")
    j = obtener_jornada(a)
    fecha_sorteo = dt.date.fromisoformat(j["fecha_sorteo"]) if j.get("fecha_sorteo") else ahora.date()
    datos_pdf = None if a.sin_red else descargar_datos_nota(fecha_sorteo, jornada_esperada=_jornada_previa(j))
    a.datos_nota_pdf = None
    if datos_pdf:
        a.datos_nota_pdf = {k: datos_pdf[k] for k in ("url", "fecha_nota", "jornada", "recaudacion_eur", "bote_eur",
                                                      "pleno15_acertantes", "pleno15_premio_unitario")}
    else:
        avisos.append("No se pudo obtener una nota PDF reciente de SELAE: sin bote ni apuestas verificables, el EV no es fiable.")
    if a.bote_manual is not None:
        a.fuente_bote = "manual"
    elif datos_pdf and datos_pdf["bote_eur"] is not None:
        a.bote, a.fuente_bote = datos_pdf["bote_eur"], "pdf"
    else:
        a.bote, a.fuente_bote = None, "desconocido"
        if datos_pdf:
            avisos.append("La nota de SELAE indica BOTE sin importe: indícalo con --bote para calcular el EV.")
    if a.apuestas is not None:
        a.fuente_apuestas = "manual"
    elif datos_pdf:
        a.apuestas, a.fuente_apuestas = datos_pdf["apuestas_estimadas"], "pdf_jornada_anterior"
    else:
        a.fuente_apuestas = "desconocido"
    a.fuente_bote_apuestas = ("desconocido" if "desconocido" in (a.fuente_bote, a.fuente_apuestas)
                              else "manual" if "manual" in (a.fuente_bote, a.fuente_apuestas) else "pdf")
    avisos.append(f"Fuente de bote/apuestas: bote={a.fuente_bote}, apuestas={a.fuente_apuestas}.")
    hist = cargar_historial(a.temporada)
    ultimo = hist[hist.season == a.temporada].kickoff.max() if (hist.season == a.temporada).any() else hist.kickoff.max()
    dias = (ahora.replace(tzinfo=None) - ultimo.to_pydatetime()).days
    if dias > 10:
        avisos.append(f"Los resultados más recientes son del {ultimo:%d/%m/%Y} (hace {dias} días): actualiza "
                      f"data/laliga/SP1_{a.temporada}_*.csv y SP2 (o usa --descargar-resultados) antes de fiarte de las probabilidades.")
    corte = viernes_semana(fecha_sorteo)
    cat = catalogo_equipos(hist, a.temporada)

    partidos = []
    for n in range(1, 16):
        txt = j["partidos"].get(n)
        if txt is None:
            continue
        loc, vis = [t.strip() for t in txt.split(" - ", 1)]
        rl, rv = resolver(loc, cat), resolver(vis, cat)
        ok = bool(rl and rv and rl["division"] == rv["division"])
        pc = j["pct"][n - 1] if (j.get("pct") and n <= 14) else None
        partidos.append({"n": n, "local": loc, "visitante": vis, "rl": rl, "rv": rv, "en_modelo": ok,
                         "division": rl["division"] if ok else None, "pct": pc})
    dentro = [p for p in partidos if p["en_modelo"] and p["n"] <= 14 or (p["en_modelo"] and p["n"] == 15)]
    cfg = config_modelo()
    cuotas = {}
    if "p_oficial_mercado" in cfg and not a.sin_red:
        try:
            import mercado_v4 as mv
            fix = mv.descargar_fixtures(ahora)
            cuotas = mv.cuotas_de_partidos(partidos, fix, hist)
            avisos.append(f"v4: cuotas de Football-Data (fixtures.csv, captura {ahora:%Y-%m-%d %H:%M} UTC) para {len(cuotas)} partidos; "
                          "el resto usa v2 como respaldo.")
        except Exception as e:  # noqa: BLE001
            avisos.append(f"v4: no se pudieron obtener las cuotas ({type(e).__name__}: {e}); se usa v2 como respaldo.")
    res = None
    if dentro:
        fut = pd.DataFrame([{
            "kickoff": pd.Timestamp(corte), "season": a.temporada, "division": p["division"],
            "HomeTeam": str(p["n"]), "AwayTeam": "", "home_key": p["rl"]["key"], "away_key": p["rv"]["key"],
            "home_name_key": p["rl"]["name_key"], "away_name_key": p["rv"]["name_key"]} for p in dentro])
        res = pv.predecir(hist, fut, a.temporada).set_index("home_team")
    freq = hist.target.value_counts(normalize=True).reindex([0, 1, 2]).to_numpy()
    modelo_desc = {"v1": "Elo + forma/goles (softmax); congelado", "v2": f"{pv.VERSION_MODELO}; params en data/laliga/v2/params_elo_v2.json"}
    out_partidos, P1, P2, P4 = [], [], [], []
    for p in partidos:
        d = {"n": p["n"], "local": p["local"], "visitante": p["visitante"], "division": p["division"],
             "en_modelo": p["en_modelo"], "publico_pct": p["pct"], "avisos": []}
        if p["en_modelo"]:
            r = res.loc[str(p["n"])]
            v1 = np.array([r.p_1_v1, r.p_X_v1, r.p_2_v1]); v2 = np.array([r.p_1_v2, r.p_X_v2, r.p_2_v2])
            d["fuente_prob"] = "modelo"
            d["lambda_goles"] = [round(float(r.lambda_home), 3), round(float(r.lambda_away), 3)]
        else:
            if p["pct"]:
                v1 = v2 = np.array(p["pct"], float) / sum(p["pct"])
                d["fuente_prob"] = "publico_LAE"
            else:
                v1 = v2 = freq
                d["fuente_prob"] = "frecuencia_historica"
            d["avisos"].append("Fuera de Primera/Segunda masculinas o equipo no identificado: sin modelo; "
                               f"probabilidades de respaldo ({d['fuente_prob']}), no del predictor.")
        d["v1"] = {"p": [round(float(x), 4) for x in v1], "signo": SIGNOS[int(v1.argmax())]}
        d["v2"] = {"p": [round(float(x), 4) for x in v2], "signo": SIGNOS[int(v2.argmax())]}
        if p["n"] in cuotas:
            import mercado_v4 as mv
            v4 = mv.calibrar(cuotas[p["n"]]["m"])
            d["fuente_v4"] = "v4_mercado"
            d["cuota_v4"] = {"avg": cuotas[p["n"]]["avg"], "captura_utc": cuotas[p["n"]]["captura_utc"],
                             "mercado_sin_margen": [round(float(x), 4) for x in cuotas[p["n"]]["m"]]}
        else:
            v4 = v2
            d["fuente_v4"] = "v2_respaldo" if p["en_modelo"] else d["fuente_prob"]
        d["claves_v4"] = [p["rl"]["key"], p["rv"]["key"]] if p["en_modelo"] else ["", ""]
        d["v4"] = {"p": [round(float(x), 4) for x in v4], "signo": SIGNOS[int(v4.argmax())]}
        if p["n"] <= 14:
            P1.append(v1); P2.append(v2); P4.append(v4)
        out_partidos.append(d)
    p15 = next((d for d in out_partidos if d["n"] == 15), None)
    pleno = None
    if p15:
        pleno = {"local": p15["local"], "visitante": p15["visitante"], "en_modelo": p15["en_modelo"]}
        if p15["en_modelo"]:
            pp = pleno_probs(*p15["lambda_goles"])
            et = ["0", "1", "2", "M"]
            pleno.update({"categorias": et, "p_goles_local": [round(x, 4) for x in pp[:4]],
                          "p_goles_visitante": [round(x, 4) for x in pp[4:]],
                          "propuesta": f"{et[int(np.argmax(pp[:4]))]}-{et[int(np.argmax(pp[4:]))]}",
                          "nota": "Poisson independiente con las tasas de goles del modelo de goles (aproximación)."})
        else:
            pleno["propuesta"] = None
        out_partidos = [d for d in out_partidos if d["n"] <= 14]
    n14 = len(out_partidos)
    if n14 != 14:
        raise RuntimeError(f"La jornada tiene {n14} partidos ordinarios en lugar de 14.")
    n_mod = sum(d["en_modelo"] for d in out_partidos)
    if n_mod < 14:
        avisos.append(f"{14 - n_mod} de los 14 partidos están fuera del modelo (probabilidades de respaldo).")
    PO, PA = (np.array(P2), np.array(P1)) if cfg["modelo_oficial"] == "v2" else (np.array(P1), np.array(P2))
    oficial = cfg["modelo_oficial"]
    if cuotas:  # p oficial = v4 (mercado calibrado) donde hay cuota; v2 de respaldo en el resto
        PO, oficial = np.array(P4), "v4"
        n_v4 = sum(d["fuente_v4"] == "v4_mercado" for d in out_partidos)
        avisos.append(f"p oficial: v4 en {n_v4} de 14 partidos; respaldo (v2/público/frecuencia) en {14 - n_v4}.")
    elif "p_oficial_mercado" in cfg:
        avisos.append("v4 no disponible (sin cuotas): la p oficial es el respaldo v2.")
    pev = None
    if not a.sin_ev:
        if a.bote is None or a.apuestas is None:
            faltan = [n for n, v in (("bote", a.bote), ("apuestas", a.apuestas)) if v is None]
            pev = {"estado": "no_fiable", "fiable": False, "modelo": oficial,
                   "motivo": f"Falta {' y '.join(faltan)} verificable (nota de SELAE no disponible o sin importe de bote); "
                             "no se calcula el EV con valores inventados. Usa --apuestas y --bote si los conoces.",
                   "ev_por_euro": None, "ev_total_eur": None, "signos_por_partido": None, "dobles": None, "pleno15": None,
                   "fuente_bote_apuestas": a.fuente_bote_apuestas, "nota_pdf": a.datos_nota_pdf}
        elif j.get("pct") and len(j["pct"]) == 14:
            try:
                import cartera
                mx = max(1, int(a.presupuesto // PRECIO))
                cp = cartera.expand_system(cartera.choose_system_13plus(PO, mx)[0])
                cp = cp + cartera.best_additional_columns(PO, mx - len(cp), set(cp))
                pev = propuesta_ev(PO, j["pct"], j.get("pleno"), pleno, a, oficial, cp)
            except Exception as e:  # noqa: BLE001
                avisos.append(f"No se pudo calcular la propuesta por EV: {type(e).__name__}: {e}")
        else:
            avisos.append("Sin porcentajes del público de LAE: no se calcula la propuesta por EV.")
    try:
        import recolector_publico as rp_
        if j.get("pct") and rp_.capturar(j, a.temporada):
            avisos.append("Porcentajes del público capturados en data/quiniela/publico/ (histórico para futuros backtests de EV).")
    except Exception as e:  # noqa: BLE001
        avisos.append(f"No se pudo guardar la captura del público: {e}")
    res_json = {
        "schema_version": SCHEMA_VERSION, "estado": "ok", "error": None,
        "generado_utc": ahora.strftime("%Y-%m-%dT%H:%M:%SZ"), "jornada": j["jornada"], "temporada": a.temporada,
        "fecha_sorteo": j.get("fecha_sorteo"), "cierre": j.get("cierre"), "fecha_corte": corte.isoformat(),
        "modelos": modelo_desc | ({"v4": "mercado (cuota media Avg sin margen) + calibración M2; ver docs/laliga/v4_vs_mercado.md"} if cuotas else {}),
        "datos": {"ultimo_resultado_temporada": str(ultimo)[:10], "dias_desde_ultimo_resultado": dias,
                  "partidos_en_modelo": n_mod},
        "partidos": out_partidos, "pleno15": pleno,
        "modelo_oficial": oficial, "modelo_archivado": cfg["modelo_archivado"],
        "propuesta": {"modelo": oficial, **propuesta(PO, a.presupuesto),
                      "pleno15": pleno.get("propuesta") if pleno else None,
                      "nota": "Maximiza la P(13+) modelada con el modelo oficial; sin cuotas ni % del público. "
                              "No es una recomendación de apuesta: ninguna estrategia ha sido rentable en el backtest."},
        "propuesta_archivada": {"modelo": cfg["modelo_archivado"], **propuesta(PA, a.presupuesto)},
        "propuesta_ev": pev,
        "avisos": avisos,
    }
    return res_json


def escribir(res: dict) -> None:
    SALIDA_JSON.parent.mkdir(parents=True, exist_ok=True)
    SALIDA_JSON.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    cols = ["jornada", "n", "local", "visitante", "division", "en_modelo", "fuente_prob",
            "p1_v1", "pX_v1", "p2_v1", "signo_v1", "p1_v2", "pX_v2", "p2_v2", "signo_v2",
            "pct1", "pctX", "pct2", "propuesta_oficial", "propuesta_ev", "p1_v4", "pX_v4", "p2_v4", "fuente_v4"]
    rows = []
    if res.get("estado") == "ok":
        ev_ = (res.get("propuesta_ev") or {}).get("signos_por_partido") or [""] * 14
        for d, s, se in zip(res["partidos"], res["propuesta"]["signos_por_partido"], ev_):
            pc = d["publico_pct"] or [None] * 3
            rows.append([res["jornada"], d["n"], d["local"], d["visitante"], d["division"], d["en_modelo"],
                         d["fuente_prob"], *d["v1"]["p"], d["v1"]["signo"], *d["v2"]["p"], d["v2"]["signo"], *pc, s, se, *d["v4"]["p"], d["fuente_v4"]])
    pd.DataFrame(rows, columns=cols).to_csv(SALIDA_CSV, index=False, encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--temporada", default="26-27")
    ap.add_argument("--presupuesto", type=float, default=6.0, help="euros para la propuesta (columnas a 0,75 €)")
    ap.add_argument("--descargar-resultados", action="store_true", help="baja SP1/SP2 de Football-Data antes de predecir")
    ap.add_argument("--sin-red", action="store_true"); ap.add_argument("--proximos"); ap.add_argument("--fecha")
    ap.add_argument("--estadisticas"); ap.add_argument("--ahora", help="fecha/hora UTC ISO para pruebas")
    ap.add_argument("--apuestas", type=float, default=None, help="nº de boletos estimado de la jornada; prevalece sobre la nota de SELAE (recaudación de la jornada anterior / 0,75)")
    ap.add_argument("--bote", type=float, default=None, help="bote manual de la Categoría Especial; prevalece sobre el PDF")
    ap.add_argument("--lam-escala", type=float, nargs=5, default=None, help="factores de concentración del público para 10..14 aciertos")
    ap.add_argument("--sin-ev", action="store_true", help="omitir la propuesta por EV (más rápido)")
    ap.add_argument("--registrar", action="store_true",
                    help="fuerza el registro prospectivo aunque el cierre haya pasado")
    ap.add_argument("--no-registrar", action="store_true", help="desactiva el registro prospectivo automático")
    a = ap.parse_args(argv)
    a.bote_manual = a.bote
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        res = generar(a)
    except Exception as e:  # noqa: BLE001
        res = {"schema_version": SCHEMA_VERSION, "estado": "error", "error": f"{type(e).__name__}: {e}",
               "generado_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        escribir(res)
        print(res["error"], file=sys.stderr)
        return 1
    if not a.no_registrar:
        import registro_prospectivo as rp
        try:
            msg = rp.registrar(res, permitir_despues_cierre=a.registrar)
            res.setdefault("avisos", []).append(msg)
            print(msg)
        except Exception as e:  # noqa: BLE001  (un fallo del registro no debe impedir escribir el JSON)
            msg = str(e) if isinstance(e, ValueError) else f"Registro prospectivo no realizado: {type(e).__name__}: {e}"
            res.setdefault("avisos", []).append(msg)
            print("AVISO:", msg)
    if not a.no_registrar and res.get("modelo_oficial") == "v4":
        import mercado_v4 as mv
        try:
            msg = mv.registrar(res, permitir_despues_cierre=a.registrar)
        except Exception as e:  # noqa: BLE001
            msg = str(e) if isinstance(e, ValueError) else f"Registro v4 no realizado: {type(e).__name__}: {e}"
        res.setdefault("avisos", []).append(msg)
        print(msg)
    escribir(res)
    print(f"Jornada {res['jornada']}: {SALIDA_JSON} y {SALIDA_CSV}")
    print("Propuesta máx. prob.", res["propuesta"]["modelo"], ":", " ".join(res["propuesta"]["signos_por_partido"]), "|",
          res["propuesta"]["columnas"], "columnas | P13+", f"{res['propuesta']['p13_estimada']:.2%}")
    if res.get("propuesta_ev") and res["propuesta_ev"].get("fiable") is False:
        print("Propuesta máx. EV: NO FIABLE -", res["propuesta_ev"]["motivo"])
    elif res.get("propuesta_ev"):
        e = res["propuesta_ev"]
        print("Propuesta máx. EV:", " ".join(e["signos_por_partido"]), "| pleno", e["pleno15"], "| EV/€", e["ev_por_euro"])
    for av in res["avisos"]:
        print("AVISO:", av)
    return 0


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
