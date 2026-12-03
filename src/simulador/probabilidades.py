"""p(1X2) de cada partido pendiente: v4_M2 si hay cuota capturada, v2 (respaldo) en el resto.

Reutiliza (solo lectura) `src/laliga/v2/predecir_v2.py` y `src/quiniela/mercado_v4.py`; no copia su lógica.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from .config import CAPTURADAS, ROOT, preparar_rutas

preparar_rutas()
warnings.filterwarnings("ignore")


def clave_equipo(equipo_id: str) -> str:
    import modelo_base as common
    return "spain:" + common.team_key(equipo_id)


def historico_modelo(jug_temporada: pd.DataFrame | None, division: str, temporada: str) -> pd.DataFrame:
    """Histórico del proyecto (ev.load_spain) + los resultados de la temporada en curso tomados de la BD (fuente de verdad)."""
    import evaluar_historico_sp1_sp2 as ev
    import predecir_v2 as pv
    hist = ev.load_spain()
    if jug_temporada is not None and len(jug_temporada):
        df = pd.DataFrame({
            "Div": division, "Date": pd.to_datetime(jug_temporada.fecha).dt.strftime("%d/%m/%Y"),
            "Time": jug_temporada.hora.fillna("12:00"), "HomeTeam": jug_temporada.local_id,
            "AwayTeam": jug_temporada.visitante_id, "FTHG": jug_temporada.gl, "FTAG": jug_temporada.gv})
        ex = pv._normalizar(df, temporada)
        ex["home_goals"] = ex.FTHG.astype(float)
        ex["away_goals"] = ex.FTAG.astype(float)
        ex["target"] = np.select([ex.home_goals > ex.away_goals, ex.home_goals == ex.away_goals], [0, 1], 2)
        hist = hist[~((hist.season == temporada) & (hist.division == division))]
        hist = pd.concat([hist, ex[hist.columns.intersection(ex.columns)]], ignore_index=True)
    return hist.sort_values("kickoff").reset_index(drop=True)


def p_v2(hist: pd.DataFrame, filas: pd.DataFrame, temporada: str, corte: pd.Timestamp) -> pd.DataFrame:
    """filas: columnas division, local_id, visitante_id (cualquier número de partidos, también hipotéticos).

    Devuelve el mismo orden con p1, pX, p2 de v2, lambda_h y lambda_a (Poisson de v2). Todos con el estado a la fecha `corte`.
    """
    import predecir_v2 as pv
    import modelo_base as common
    if not len(filas):
        return pd.DataFrame(columns=["p1", "pX", "p2", "lam_h", "lam_a"])
    hk = filas.local_id.map(lambda x: common.team_key(x))
    ak = filas.visitante_id.map(lambda x: common.team_key(x))
    fut = pd.DataFrame({
        "kickoff": pd.Timestamp(corte), "season": temporada, "division": filas.division.to_numpy(),
        "HomeTeam": [str(i) for i in range(len(filas))], "AwayTeam": "",
        "home_key": ("spain:" + hk).to_numpy(), "away_key": ("spain:" + ak).to_numpy(),
        "home_name_key": hk.to_numpy(), "away_name_key": ak.to_numpy()})
    res = pv.predecir(hist, fut, temporada).set_index("home_team").loc[fut.HomeTeam]
    return pd.DataFrame({"p1": res.p_1_v2.to_numpy(), "pX": res.p_X_v2.to_numpy(), "p2": res.p_2_v2.to_numpy(),
                         "lam_h": res.lambda_home.to_numpy(), "lam_a": res.lambda_away.to_numpy()}, index=filas.index)


def cuotas_pendientes(filas: pd.DataFrame, hist: pd.DataFrame, hasta: pd.Timestamp | None = None) -> dict:
    """posición en `filas` -> {'m': prob. mercado sin margen, 'avg', 'captura_utc'}, con la última captura de fixtures.csv.

    Con `hasta` solo cuenta las capturas anteriores a ese instante (hora de Madrid), para reconstruir una fecha pasada.

    Usa mercado_v4.cuotas_de_partidos (casa los nombres de Football-Data con las claves internas).
    """
    import mercado_v4 as mv
    if not CAPTURADAS.exists() or not len(filas):
        return {}
    fix = pd.read_csv(CAPTURADAS)
    if hasta is not None:
        cap = pd.to_datetime(fix.captura_utc, utc=True)
        lim = pd.Timestamp(hasta).tz_localize("Europe/Madrid").tz_convert("UTC")
        fix = fix[cap < lim]
        if fix.empty:
            return {}
    fix = fix.sort_values("captura_utc").drop_duplicates(["Div", "HomeTeam", "AwayTeam"], keep="last")
    partidos = []
    for i, r in enumerate(filas.itertuples(index=False)):
        partidos.append({"n": i, "en_modelo": True, "division": r.division,
                         "rl": {"key": clave_equipo(r.local_id)}, "rv": {"key": clave_equipo(r.visitante_id)}})
    return mv.cuotas_de_partidos(partidos, fix, hist)


def combinar(pv2: pd.DataFrame, cuotas: dict, calibrar_fn=None) -> tuple[np.ndarray, list[str]]:
    """p final (N,3) y fuente por partido: 'v4_mercado' si hay cuota, si no 'v2'."""
    import mercado_v4 as mv
    calibrar_fn = calibrar_fn or mv.calibrar
    p = pv2[["p1", "pX", "p2"]].to_numpy(float).copy()
    fuente = ["v2"] * len(p)
    for i, c in cuotas.items():
        p[i] = calibrar_fn(c["m"])
        fuente[i] = "v4_mercado"
    return p, fuente
