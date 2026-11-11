"""Compare nonlinear draw detectors in a chronological, leakage-safe backtest.

The existing detector is preserved as the baseline. New candidates are trained
only on earlier out-of-sample forecasts and are not promoted automatically.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer, StandardScaler

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
INPUT = DATA / "predicciones_detector_empates_walk_forward.csv"
OUT_PRED = DATA / "predicciones_detector_empates_mejorado.csv"
OUT_METRICS = DATA / "evaluacion_detector_empates_mejorado.csv"
REPORT = ROOT / "docs/laliga/mejora_detector_empates.md"
DEV_MAX_INDEX = 12  # 2020/21
HOLDOUT_MIN_INDEX = 13  # 2021/22 onwards; already inspected previously
MIN_TRAIN = 500

BASE_FEATURES = [
    "p_1", "p_X", "p_2", "p_1_dc", "p_X_dc", "p_2_dc",
    "lambda_home", "lambda_away", "elo_signed", "elo_abs", "goal_edge",
    "form_edge", "home_attack", "away_attack", "home_defence", "away_defence",
    "experience", "abs_p1_p2_gap", "goal_total", "goal_gap", "division_SP1", "division_SP2",
]
SPLINE_FEATURES = ["goal_total", "goal_gap", "abs_p1_p2_gap", "p_X", "p_X_dc", "elo_abs"]
METHODS = ("Detector actual", "Logística con curvas", "Gradient boosting")


def feature_views(frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    base = frame[BASE_FEATURES].to_numpy(float)
    total = frame.goal_total.to_numpy(float)
    gap = frame.goal_gap.to_numpy(float)
    # Domain-motivated interactions: evenly matched teams and low expected
    # scoring are not additive effects, so give the linear model curvature.
    extras = np.column_stack([
        total**2,
        gap**2,
        total * gap,
        np.abs(frame.elo_signed.to_numpy(float)),
        np.abs(frame.goal_edge.to_numpy(float)),
        frame.p_X.to_numpy(float) - frame.p_X_dc.to_numpy(float),
    ])
    return base, np.column_stack([base, extras])


def fit_predict(method: str, train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    y = train.target.eq(1).to_numpy(int)
    base_train, rich_train = feature_views(train)
    base_test, rich_test = feature_views(test)
    if method == "Detector actual":
        # Refit the documented existing L2 logistic detector from its features.
        # Existing output remains included as a second comparator in aggregation.
        from evaluar_detector_empates import fit_logistic, predict_logistic
        fitted = fit_logistic(base_train, y.astype(float))
        return predict_logistic(base_test, fitted)
    if method == "Logística con curvas":
        spline_cols = [BASE_FEATURES.index(col) for col in SPLINE_FEATURES]
        other_cols = [i for i in range(base_train.shape[1]) if i not in spline_cols]
        spline = SplineTransformer(n_knots=4, degree=2, knots="quantile", include_bias=False)
        train_spline = spline.fit_transform(base_train[:, spline_cols])
        test_spline = spline.transform(base_test[:, spline_cols])
        x_train = np.column_stack([base_train[:, other_cols], train_spline, rich_train[:, base_train.shape[1]:]])
        x_test = np.column_stack([base_test[:, other_cols], test_spline, rich_test[:, base_train.shape[1]:]])
        model = make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=2000, solver="lbfgs"))
        model.fit(x_train, y)
        return model.predict_proba(x_test)[:, 1]
    if method == "Gradient boosting":
        model = HistGradientBoostingClassifier(
            learning_rate=0.04, max_iter=120, max_leaf_nodes=7,
            min_samples_leaf=80, l2_regularization=5.0,
            early_stopping=False, random_state=41,
        )
        model.fit(rich_train, y)
        return model.predict_proba(rich_test)[:, 1]
    raise ValueError(method)


def score_draw(y_draw: np.ndarray, score: np.ndarray) -> dict[str, float]:
    order = np.argsort(-score, kind="stable")
    sorted_y = y_draw[order]
    result: dict[str, float] = {
        "draw_rate": float(y_draw.mean()),
        "pr_auc": float((np.cumsum(sorted_y) / np.arange(1, len(sorted_y)+1) * sorted_y).sum() / max(sorted_y.sum(), 1)),
        "draw_log_loss": float(-(y_draw*np.log(np.clip(score, 1e-12, 1)) + (1-y_draw)*np.log(np.clip(1-score, 1e-12, 1))).mean()),
        "draw_brier": float(np.square(score-y_draw).mean()),
    }
    for pct in (10, 20, 30):
        n = max(1, round(pct/100*len(y_draw)))
        result[f"top{pct}_precision"] = float(sorted_y[:n].mean())
        result[f"top{pct}_recall"] = float(sorted_y[:n].sum()/max(y_draw.sum(), 1))
    return result


def score_1x2(y: np.ndarray, p_draw: np.ndarray, base_1: np.ndarray, base_2: np.ndarray) -> dict[str, float]:
    non_draw = np.maximum(base_1 + base_2, 1e-12)
    p = np.column_stack([(1-p_draw)*base_1/non_draw, p_draw, (1-p_draw)*base_2/non_draw])
    pick = p.argmax(axis=1)
    return {
        "accuracy_1x2": float((pick == y).mean()),
        "log_loss_1x2": float(-np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1)).mean()),
        "brier_1x2": float(np.square(p-np.eye(3)[y]).sum(axis=1).mean()),
        "draw_pick_rate": float((pick == 1).mean()),
        "draw_recall": float((pick[y == 1] == 1).mean()) if (y == 1).any() else 0.0,
    }


def main() -> None:
    frame = pd.read_csv(INPUT)
    frame["kickoff"] = pd.to_datetime(frame.kickoff)
    frame = frame.sort_values(["season_index", "kickoff", "division", "home_name_key"]).reset_index(drop=True)
    outputs = []
    for season_index in sorted(frame.season_index.unique()):
        train = frame[frame.season_index.lt(season_index)]
        test = frame[frame.season_index.eq(season_index)].copy()
        if len(train) < MIN_TRAIN:
            continue
        y = test.target.to_numpy(int)
        for method in METHODS:
            p_draw = fit_predict(method, train, test)
            test[f"p_X_{method}"] = p_draw
            test[f"p_1_{method}"] = (1-p_draw)*test.p_1.to_numpy() / np.maximum(test.p_1.to_numpy()+test.p_2.to_numpy(), 1e-12)
            test[f"p_2_{method}"] = (1-p_draw)*test.p_2.to_numpy() / np.maximum(test.p_1.to_numpy()+test.p_2.to_numpy(), 1e-12)
            period = "desarrollo" if season_index <= DEV_MAX_INDEX else "diagnostico_holdout"
            outputs.append({
                "season": test.season.iloc[0], "season_index": int(season_index),
                "period": period, "method": method, "matches": len(test),
                **score_draw(y == 1, p_draw),
                **score_1x2(y, p_draw, test.p_1.to_numpy(float), test.p_2.to_numpy(float)),
            })
            print(f"{test.season.iloc[0]} | {method}: {len(test):,} partidos")

        # Already deployed detector predictions as a frozen reference.
        p_draw = test.p_X_detector.to_numpy(float)
        outputs.append({
            "season": test.season.iloc[0], "season_index": int(season_index),
            "period": "desarrollo" if season_index <= DEV_MAX_INDEX else "diagnostico_holdout",
            "method": "Detector actual guardado", "matches": len(test),
            **score_draw(y == 1, p_draw),
            **score_1x2(y, p_draw, test.p_1.to_numpy(float), test.p_2.to_numpy(float)),
        })
        test["target"] = y
        outputs[-1]["saved_reference"] = True
        # Keep predictions for later card-level comparison, without touching source.
        if "_predictions" not in locals():
            _predictions = []
        for method in METHODS:
            # last fit predictions are on test and already attached above
            pass
        _predictions.append(test[["kickoff", "season", "season_index", "division", "home_name_key", "away_name_key", "target",
                                  "p_X_detector", "p_1_detector", "p_2_detector",
                                  "p_X_Detector actual", "p_1_Detector actual", "p_2_Detector actual",
                                  "p_X_Logística con curvas", "p_1_Logística con curvas", "p_2_Logística con curvas",
                                  "p_X_Gradient boosting", "p_1_Gradient boosting", "p_2_Gradient boosting"]].copy())

    metrics = pd.DataFrame(outputs)
    metrics.to_csv(OUT_METRICS, index=False)
    preds = pd.concat(_predictions, ignore_index=True)
    preds.to_csv(OUT_PRED, index=False)
    dev = metrics[metrics.period.eq("desarrollo")].groupby("method", sort=False)
    dev_summary = dev.agg({"matches":"sum", "pr_auc":"mean", "draw_log_loss":"mean", "draw_brier":"mean",
                           "top20_precision":"mean", "top20_recall":"mean", "accuracy_1x2":"mean",
                           "log_loss_1x2":"mean", "brier_1x2":"mean", "draw_pick_rate":"mean", "draw_recall":"mean"}).reset_index()
    hold = metrics[(metrics.period.eq("diagnostico_holdout")) & metrics.method.isin(["Detector actual", "Detector actual guardado", "Logística con curvas", "Gradient boosting"])].groupby("method", sort=False).agg({
        "matches":"sum", "pr_auc":"mean", "draw_log_loss":"mean", "draw_brier":"mean", "top20_precision":"mean", "top20_recall":"mean",
        "accuracy_1x2":"mean", "log_loss_1x2":"mean", "brier_1x2":"mean", "draw_pick_rate":"mean", "draw_recall":"mean"
    }).reset_index()

    # Development criterion: reward precision in the top fifth of matches,
    # with proper scoring rules as tie-breakers. No holdout statistic chooses.
    choices = dev_summary[dev_summary.method.ne("Detector actual guardado")].sort_values(
        ["top20_precision", "top20_recall", "draw_log_loss", "log_loss_1x2"], ascending=[False, False, True, True])
    selected = str(choices.method.iloc[0])
    report_lines = ["# Experimento: mejorar la selección de partidos con empate", "",
                    "Se comparan el detector logístico actual, una logística con curvas/interacciones (total de goles esperados, equilibrio de goles, brecha entre probabilidades) y gradient boosting poco profundo. Todos se ajustan por temporada usando solo predicciones históricas OOS anteriores. El diagnóstico 2021/22–2025/26 ya fue consultado en análisis anteriores y no intervino en la selección.", "",
                    "Criterio fijado antes de mirar el diagnóstico: priorizar precisión de X en el 20% de partidos con mayor puntuación; usar recall de ese 20%, log loss de empate y log loss 1-X-2 para desempatar. Son métricas promedio por temporada, por eso cada temporada pesa igual.", "",
                    "## Validación temporal de desarrollo (hasta 2020/21)", "",
                    "| Modelo | Temporadas/partidos | Precisión top 20% X | Recall X top 20% | PR-AUC X | Log loss X ↓ | Log loss 1-X-2 ↓ | Acierto 1-X-2 | Picks X |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in dev_summary.itertuples(index=False):
        report_lines.append(f"| {r.method} | {r.matches:,} | {r.top20_precision:.2%} | {r.top20_recall:.2%} | {r.pr_auc:.4f} | {r.draw_log_loss:.4f} | {r.log_loss_1x2:.4f} | {r.accuracy_1x2:.2%} | {r.draw_pick_rate:.2%} |")
    report_lines += ["", f"Candidato seleccionado solo con desarrollo: **{selected}**.", "",
                     "## Diagnóstico retrospectivo (2021/22–2025/26)", "",
                     "| Modelo | Temporadas/partidos | Precisión top 20% X | Recall X top 20% | PR-AUC X | Log loss X ↓ | Log loss 1-X-2 ↓ | Acierto 1-X-2 | Picks X |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in hold.itertuples(index=False):
        report_lines.append(f"| {r.method} | {r.matches:,} | {r.top20_precision:.2%} | {r.top20_recall:.2%} | {r.pr_auc:.4f} | {r.draw_log_loss:.4f} | {r.log_loss_1x2:.4f} | {r.accuracy_1x2:.2%} | {r.draw_pick_rate:.2%} |")
    report_lines += ["", "## Lectura", "",
                     "Subir la probabilidad global de X no es el objetivo. El detector debe poner los partidos que acaban en empate más arriba que los demás, sin destruir las probabilidades de 1 y 2. Una mejora en el top 20% solo indica mejor selección de partidos; no significa que convenga marcar X como signo único ni demuestra más premios de Quiniela.", "",
                     "Predicciones por partido: `data/laliga/predicciones_detector_empates_mejorado.csv`. Métricas por temporada: `data/laliga/evaluacion_detector_empates_mejorado.csv`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(report_lines)+"\n", encoding="utf-8")
    print("Resumen desarrollo:\n", dev_summary.to_string(index=False))
    print("Resumen diagnóstico:\n", hold.to_string(index=False))
    print(f"Elegido con desarrollo: {selected}; informe {REPORT}")


if __name__ == "__main__":
    main()
