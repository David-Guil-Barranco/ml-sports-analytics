"""Walk-forward binary draw detector stacked on prior OOS model forecasts."""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
BASE = DATA / "predicciones_sp1_sp2_walk_forward.csv"
GOALS = DATA / "predicciones_poisson_sp1_sp2_walk_forward.csv"
OUT = DATA / "predicciones_detector_empates_walk_forward.csv"
REPORT = ROOT / "docs/laliga/evaluacion_detector_empates.md"
SIGNS = np.array(["1", "X", "2"])
L2 = 0.05

KEYS = ["kickoff", "season", "division", "home_name_key", "away_name_key"]
NUMERIC_FEATURES = [
    "p_1", "p_X", "p_2", "p_1_dc", "p_X_dc", "p_2_dc",
    "lambda_home", "lambda_away", "elo_signed", "elo_abs", "goal_edge",
    "form_edge", "home_attack", "away_attack", "home_defence", "away_defence",
    "experience",
]


def fit_logistic(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mean = x.mean(axis=0)
    scale = x.std(axis=0)
    scale[scale < 1e-8] = 1.0
    z = np.column_stack([np.ones(len(x)), (x - mean) / scale])
    def objective(w: np.ndarray) -> tuple[float, np.ndarray]:
        logits = np.clip(z @ w, -30, 30)
        loss = np.logaddexp(0, logits) - y * logits
        value = loss.mean() + 0.5 * L2 * np.square(w[1:]).sum()
        grad = z.T @ (expit(logits) - y) / len(y)
        grad[1:] += L2 * w[1:]
        return float(value), grad
    result = minimize(objective, np.zeros(z.shape[1]), jac=True, method="L-BFGS-B",
                      options={"maxiter": 1500, "ftol": 1e-10, "gtol": 1e-8})
    if not result.success and np.max(np.abs(result.jac)) > 1e-5:
        raise RuntimeError(f"Detector de empates no convergió: {result.message}")
    return result.x, mean, scale


def predict_logistic(x: np.ndarray, fitted: tuple[np.ndarray, np.ndarray, np.ndarray]) -> np.ndarray:
    w, mean, scale = fitted
    z = np.column_stack([np.ones(len(x)), (x - mean) / scale])
    return expit(np.clip(z @ w, -30, 30))


def metrics_1x2(y: np.ndarray, p: np.ndarray) -> dict:
    p = np.clip(p, 1e-12, 1.0)
    pick = p.argmax(axis=1)
    return {
        "matches": len(y), "accuracy": float((pick == y).mean()),
        "log_loss": float(-np.log(p[np.arange(len(y)), y]).mean()),
        "brier": float(np.square(p - np.eye(3)[y]).sum(axis=1).mean()),
        "draw_recall": float((pick[y == 1] == 1).mean()),
        "draw_pick_rate": float((pick == 1).mean()),
    }


def draw_metrics(y_draw: np.ndarray, score: np.ndarray) -> dict:
    order = np.argsort(-score, kind="stable")
    sorted_y = y_draw[order]
    ranks = np.arange(1, len(y_draw) + 1)
    ap = float((np.cumsum(sorted_y) / ranks * sorted_y).sum() / max(sorted_y.sum(), 1))
    clipped = np.clip(score, 1e-12, 1 - 1e-12)
    return {"draw_rate": float(y_draw.mean()),
            "draw_auc_pr": ap,
            "draw_log_loss": float(-(y_draw * np.log(clipped) + (1-y_draw) * np.log(1-clipped)).mean()),
            "draw_brier": float(np.square(score - y_draw).mean()),
            "precision_top_10pct": float(sorted_y[:max(1, round(.10*len(sorted_y)))].mean()),
            "recall_top_10pct": float(sorted_y[:max(1, round(.10*len(sorted_y)))].sum()/max(y_draw.sum(),1)),
            "precision_top_20pct": float(sorted_y[:max(1, round(.20*len(sorted_y)))].mean()),
            "recall_top_20pct": float(sorted_y[:max(1, round(.20*len(sorted_y)))].sum()/max(y_draw.sum(),1)),
            "precision_top_30pct": float(sorted_y[:max(1, round(.30*len(sorted_y)))].mean()),
            "recall_top_30pct": float(sorted_y[:max(1, round(.30*len(sorted_y)))].sum()/max(y_draw.sum(),1))}


def main() -> None:
    base = pd.read_csv(BASE)
    goals = pd.read_csv(GOALS)
    goal_cols = KEYS + ["p_1_dc", "p_X_dc", "p_2_dc", "lambda_home", "lambda_away"]
    frame = base.merge(goals[goal_cols], on=KEYS, how="inner", validate="one_to_one")
    if len(frame) != len(base):
        raise ValueError(f"Faltan pronósticos Poisson para {len(base)-len(frame)} partidos")
    frame["season_index"] = frame.season.map({s: i for i, s in enumerate(
        f"{year:02d}-{(year+1)%100:02d}" for year in range(8, 26))})
    frame["abs_p1_p2_gap"] = (frame.p_1 - frame.p_2).abs()
    frame["goal_total"] = frame.lambda_home + frame.lambda_away
    frame["goal_gap"] = (frame.lambda_home - frame.lambda_away).abs()
    for div in ("SP1", "SP2"):
        frame[f"division_{div}"] = frame.division.eq(div).astype(float)
    feature_cols = NUMERIC_FEATURES + ["abs_p1_p2_gap", "goal_total", "goal_gap", "division_SP1", "division_SP2"]
    frame = frame.sort_values(["season_index", "kickoff", "division", "home_name_key"]).reset_index(drop=True)

    outputs = []
    # First held-out season is reserved to seed genuinely prior OOS meta-training.
    for season_index in sorted(frame.season_index.unique()):
        train = frame[frame.season_index.lt(season_index)]
        test = frame[frame.season_index.eq(season_index)].copy()
        test["p_X_detector"] = test.p_X
        test["p_1_detector"] = test.p_1
        test["p_2_detector"] = test.p_2
        if len(train) >= 500:
            fitted = fit_logistic(train[feature_cols].to_numpy(float), train.target.eq(1).to_numpy(float))
            p_draw = predict_logistic(test[feature_cols].to_numpy(float), fitted)
            # Preserve the current model's 1-vs-2 split; replace only draw mass.
            non_draw = np.maximum(test.p_1.to_numpy() + test.p_2.to_numpy(), 1e-12)
            test["p_X_detector"] = p_draw
            test["p_1_detector"] = (1-p_draw) * test.p_1.to_numpy() / non_draw
            test["p_2_detector"] = (1-p_draw) * test.p_2.to_numpy() / non_draw
            print(f"{test.season.iloc[0]}: detector entrenado con {len(train):,} pronósticos OOS previos")
        outputs.append(test)

    pred = pd.concat(outputs, ignore_index=True)
    pred.to_csv(OUT, index=False)
    # Compare only seasons on which the detector had at least one prior OOS season.
    evaluated = pred[pred.season_index.gt(pred.season_index.min())].copy()
    y = evaluated.target.to_numpy(int)
    models = {
        "Modelo actual Elo + forma/goles": ["p_1", "p_X", "p_2"],
        "Poisson Dixon-Coles": ["p_1_dc", "p_X_dc", "p_2_dc"],
        "Detector de empate (dos etapas)": ["p_1_detector", "p_X_detector", "p_2_detector"],
    }
    overall_1x2 = [{"model": name, **metrics_1x2(y, evaluated[cols].to_numpy(float))}
                   for name, cols in models.items()]
    overall_draw = []
    for name, col in (("Modelo actual Elo + forma/goles", "p_X"),
                      ("Poisson Dixon-Coles", "p_X_dc"),
                      ("Detector de empate (dos etapas)", "p_X_detector")):
        overall_draw.append({"model": name, **draw_metrics(y == 1, evaluated[col].to_numpy(float))})

    by_div = []
    for division, group in evaluated.groupby("division"):
        for name, cols in models.items():
            by_div.append({"division": division, "model": name,
                           **metrics_1x2(group.target.to_numpy(int), group[cols].to_numpy(float))})
    by_season = []
    for season, group in evaluated.groupby("season", sort=True):
        for name, cols in models.items():
            by_season.append({"season": season, "model": name,
                              **metrics_1x2(group.target.to_numpy(int), group[cols].to_numpy(float))})

    lines = ["# Evaluación walk-forward de un detector específico de empates", "",
             f"El detector usa las probabilidades OOS del modelo Elo + forma/goles y Dixon-Coles, tasas esperadas de gol, diferencia de goles esperados y variables prepartido del modelo actual. Se entrena como un clasificador binario X/no-X usando solo temporadas ya evaluadas y para la siguiente temporada. Tras estimar P(X), reparte la probabilidad restante entre 1 y 2 manteniendo la proporción del modelo actual. No usa resultados de la temporada que predice ni cuotas.", "",
             f"Evaluación: {len(evaluated):,} partidos de 2010/11–2025/26; 2009/10 sirve como primera temporada de datos OOS para entrenar el detector posterior. Para medir si el detector encuentra partidos propicios al empate se comparan log loss binario, Brier binario, área precisión-recall y empates capturados al ordenar el 10 %, 20 % o 30 % de partidos con mayor P(X).", "",
             "## Resultado 1-X-2", "",
             "| Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall X | Predice X |", "|---|---:|---:|---:|---:|---:|---:|"]
    for r in pd.DataFrame(overall_1x2).itertuples(index=False):
        lines.append(f"| {r.model} | {r.matches:,} | {r.accuracy:.2%} | {r.log_loss:.4f} | {r.brier:.4f} | {r.draw_recall:.2%} | {r.draw_pick_rate:.2%} |")
    lines += ["", "## Capacidad para ordenar empates", "",
              "| Modelo / puntuación P(X) | Tasa X base | PR-AUC | Log loss X ↓ | Brier X ↓ | Precisión top 10 % | Empates capturados top 10 % | Precisión top 20 % | Empates capturados top 20 % | Precisión top 30 % | Empates capturados top 30 % |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in pd.DataFrame(overall_draw).itertuples(index=False):
        lines.append(f"| {r.model} | {r.draw_rate:.2%} | {r.draw_auc_pr:.4f} | {r.draw_log_loss:.4f} | {r.draw_brier:.4f} | {r.precision_top_10pct:.2%} | {r.recall_top_10pct:.2%} | {r.precision_top_20pct:.2%} | {r.recall_top_20pct:.2%} | {r.precision_top_30pct:.2%} | {r.recall_top_30pct:.2%} |")
    lines += ["", "## Métricas 1-X-2 por división", "",
              "| División | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall X | Predice X |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in pd.DataFrame(by_div).itertuples(index=False):
        lines.append(f"| {r.division} | {r.model} | {r.matches:,} | {r.accuracy:.2%} | {r.log_loss:.4f} | {r.brier:.4f} | {r.draw_recall:.2%} | {r.draw_pick_rate:.2%} |")
    lines += ["", "## Acierto por temporada", "",
              "| Temporada | Modelo | Acierto | Log loss ↓ | Brier ↓ | Recall X | Predice X |", "|---|---|---:|---:|---:|---:|---:|"]
    for r in pd.DataFrame(by_season).itertuples(index=False):
        lines.append(f"| {r.season} | {r.model} | {r.accuracy:.2%} | {r.log_loss:.4f} | {r.brier:.4f} | {r.draw_recall:.2%} | {r.draw_pick_rate:.2%} |")
    lines += ["", f"Predicciones detector: `{OUT.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\nMétricas 1-X-2:\n", pd.DataFrame(overall_1x2).to_string(index=False))
    print("\nPuntuación de empates:\n", pd.DataFrame(overall_draw).to_string(index=False))
    print(f"\nInforme: {REPORT}")


if __name__ == "__main__":
    main()
