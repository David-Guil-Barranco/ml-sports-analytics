"""Entrenamiento y predicción del modelo v2 (ensamble Elo2 softmax + XGBoost + Poisson/Dixon-Coles).

NO modifica el modelo congelado v1. Se entrena con todo el histórico disponible hasta la fecha de
corte y predice una lista de partidos futuros (todos con la misma fecha de corte: ninguno ve a otro).

Uso (desde la raíz):
  python src/laliga/v2/predecir_v2.py --temporada 26-27 \\
      --extra data/laliga/SP1_26-27_actualizado.csv data/laliga/SP2_26-27_actualizado.csv \\
      --partidos partidos.csv --salida predicciones_v2.csv
`partidos.csv`: columnas Div (SP1/SP2), Date (dd/mm/aaaa), HomeTeam, AwayTeam (Time opcional).
`--extra`: CSV Football-Data con columna Div de temporadas ya empezadas (solo se usan filas con marcador).
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[3]
for sub in ("src/laliga", "src/laliga/v2"):
    sys.path.insert(0, str(ROOT / sub))
import modelo_base as common  # noqa: E402
import evaluar_historico_sp1_sp2 as ev  # noqa: E402
import evaluar_poisson_walk_forward as pw  # noqa: E402
import elo_v2  # noqa: E402
from evaluar_v2 import KEYS, V1_FEATURES, design, logmean, v2_features  # noqa: E402

PARAMS_JSON = ROOT / "data/laliga/v2/params_elo_v2.json"
RHO_JSON = ROOT / "data/laliga/v2/rho_dc_v2.json"  # congelado el 2026-11-13 (evaluación prospectiva 2026/27)
VERSION_MODELO = "v2-ensamble-elo2-xgb-dc"


def rhos_dc() -> dict:
    """rho de Dixon-Coles por división: el congelado si existe; si no, la última estimación walk-forward (no versionada)."""
    if RHO_JSON.exists():
        return {k: float(v) for k, v in json.loads(RHO_JSON.read_text(encoding="utf-8"))["rho"].items()}
    dc_hist = pd.read_csv(ROOT / "data/laliga/predicciones_poisson_sp1_sp2_walk_forward.csv")
    return dc_hist.groupby("division").rho.last().to_dict()


def season_index(season: str) -> int:
    return int(season[:2]) - 8  # 08-09 -> 0, igual que ev.SEASONS


def _normalizar(frame: pd.DataFrame, season: str, division_col: str = "Div") -> pd.DataFrame:
    frame = frame.copy()
    dates = pd.to_datetime(frame["Date"], dayfirst=True, errors="coerce", format="mixed")
    time = frame["Time"].fillna("12:00").astype(str).str.slice(0, 5) if "Time" in frame else "12:00"
    frame["kickoff"] = pd.to_datetime(dates.dt.strftime("%Y-%m-%d") + " " + time, errors="coerce")
    frame["division"] = frame[division_col]
    frame["season"] = season
    frame["home_name_key"] = frame.HomeTeam.map(common.team_key)
    frame["away_name_key"] = frame.AwayTeam.map(common.team_key)
    frame["home_key"] = "spain:" + frame.home_name_key
    frame["away_key"] = "spain:" + frame.away_name_key
    return frame


def leer_extra(paths: list[str], season: str) -> pd.DataFrame:
    frames = []
    for p in paths:
        f = pd.read_csv(p, encoding="utf-8-sig")
        f = f.dropna(subset=["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"])
        f = _normalizar(f, season)
        f["home_goals"] = pd.to_numeric(f.FTHG)
        f["away_goals"] = pd.to_numeric(f.FTAG)
        f["target"] = np.select([f.home_goals > f.away_goals, f.home_goals == f.away_goals], [0, 1], 2)
        frames.append(f)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def predecir(historico: pd.DataFrame, partidos: pd.DataFrame, temporada: str,
             prm: elo_v2.ParamsElo | None = None, n_jobs: int = 2) -> pd.DataFrame:
    """historico: partidos jugados (columnas de ev.load_spain). partidos: futuros (_normalizar)."""
    from xgboost import XGBClassifier
    prm = prm or elo_v2.ParamsElo(**json.loads(PARAMS_JSON.read_text()))
    hist = historico[historico.kickoff < partidos.kickoff.min()].copy()
    corte = partidos.kickoff.min()
    fut = partidos.copy()
    fut["kickoff"] = corte  # todos congelados en la fecha de corte
    fut["home_goals"], fut["away_goals"], fut["target"] = 0.0, 0.0, 1
    cols = ["kickoff", "season", "division", "HomeTeam", "AwayTeam", "home_key", "away_key",
            "home_name_key", "away_name_key", "home_goals", "away_goals", "target"]
    todo = pd.concat([hist[cols], fut[cols]], ignore_index=True).sort_values("kickoff", kind="stable").reset_index(drop=True)
    df = common.build_features(todo).merge(elo_v2.build_elo_v2(todo, prm), on=KEYS)
    df["season_index"] = df.season.map(season_index)
    es_fut = (df.kickoff >= corte).to_numpy()
    # los partidos futuros comparten kickoff == corte; un histórico con ese mismo kickoff queda excluido arriba
    # Mismo protocolo que el walk-forward: los modelos se ajustan solo con temporadas COMPLETAS anteriores;
    # el estado (Elo, forma, goles) sí incluye lo jugado de la temporada en curso hasta el corte.
    tr = (~es_fut) & (df.season_index < season_index(temporada)).to_numpy()
    te = es_fut
    y = df.target.to_numpy(int)
    cols2 = v2_features()
    x = design(df, cols2)
    x1 = design(df, V1_FEATURES)
    pV1 = common.predict(x1[te], common.fit_softmax(x1[tr], y[tr]))
    pA = common.predict(x[te], common.fit_softmax(x[tr], y[tr]))
    mdl = XGBClassifier(n_estimators=150, max_depth=2, learning_rate=0.03, subsample=0.8,
                        colsample_bytree=0.8, min_child_weight=20, reg_lambda=5.0,
                        objective="multi:softprob", random_state=0, n_jobs=n_jobs)
    mdl.fit(x[tr][:, 1:], y[tr])
    pX = mdl.predict_proba(x[te][:, 1:])

    # Poisson / Dixon-Coles por división, rho de la última estimación walk-forward archivada
    rhos = rhos_dc()
    hist2 = hist.assign(season_index=hist.season.map(season_index))
    pD = np.zeros((te.sum(), 3))
    lam = np.zeros((te.sum(), 2))
    fut_df = df[te].reset_index(drop=True)
    for div in ("SP1", "SP2"):
        h = hist2[(hist2.division == div) & (hist2.season_index < season_index(temporada))]
        last = season_index(temporada) - 1
        val = h[h.season_index == last]
        alpha = pw.fit_select_alpha(h[h.season_index < last], val if not val.empty else None, div)
        model = pw.GoalPoisson(alpha).fit(pw.make_events(h))
        m = (fut_df.division == div).to_numpy()
        if m.any():
            out = pw.predict(model, fut_df[m], season_index(temporada), rho=rhos.get(div, 0.0))
            pD[m] = out[["p_1", "p_X", "p_2"]].to_numpy()
            lam[m] = out[["lambda_home", "lambda_away"]].to_numpy()
    p = logmean(pA, pX, pD)
    res = fut_df[["division", "home_team", "away_team"]].copy()
    res["lambda_home"], res["lambda_away"] = lam[:, 0], lam[:, 1]
    for nombre, q in (("v1", pV1), ("elo2", pA), ("xgb", pX), ("dc", pD), ("v2", p)):
        for j, s in enumerate("1X2"):
            res[f"p_{s}_{nombre}"] = q[:, j]
    res["signo_mas_probable"] = np.array(["1", "X", "2"])[p.argmax(1)]
    res["modelo"] = VERSION_MODELO
    res["fecha_corte"] = corte
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--temporada", required=True)
    ap.add_argument("--extra", nargs="*", default=[])
    ap.add_argument("--partidos", required=True)
    ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    hist = ev.load_spain()
    extra = leer_extra(a.extra, a.temporada)
    if len(extra):
        hist = pd.concat([hist, extra[hist.columns.intersection(extra.columns)]], ignore_index=True)
    fut = _normalizar(pd.read_csv(a.partidos, encoding="utf-8-sig"), a.temporada)
    res = predecir(hist, fut, a.temporada)
    res.to_csv(a.salida, index=False)
    print(res.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
