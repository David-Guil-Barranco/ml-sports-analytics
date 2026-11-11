"""Train 1X2 on past seasons and evaluate matchdays 1-7 of 2026/27.

Only bookmaker 1X2 prices available before kickoff are model inputs. The
current season is strictly held out. A flat-stake simulation is reported as a
small-sample diagnostic, not evidence of a durable betting edge.

Run from the project root:
    python src/laliga/evaluar_1x2_temporadas.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, log_loss
from xgboost import XGBClassifier


ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "data/laliga/dataset_entrenamiento_1x2.csv"
PREDICTIONS = ROOT / "data/laliga/predicciones_1x2_jornadas_1-7.csv"
REPORT = ROOT / "docs/evaluacion_modelo_1x2_2026-27.md"
CLASS_ORDER = [0, 1, 2]  # empate, local, visitante
LABELS = {0: "X", 1: "1", 2: "2"}
TARGET = {"H": 1, "D": 0, "A": 2}


def probabilities_from_odds(frame: pd.DataFrame, prefix: str) -> tuple[np.ndarray, np.ndarray]:
    odds = frame[[f"{prefix}H", f"{prefix}D", f"{prefix}A"]].astype(float).to_numpy()
    if not np.isfinite(odds).all() or (odds <= 1).any():
        raise ValueError(f"Cuotas {prefix} inválidas o incompletas.")
    implied = 1 / odds
    overround = implied.sum(axis=1)
    fair = implied / overround[:, None]
    # Reorder to the target encoding: X, 1, 2.
    return fair[:, [1, 0, 2]], overround


def metric_row(name: str, y: np.ndarray, probabilities: np.ndarray) -> dict:
    picks = probabilities.argmax(axis=1)
    one_hot = np.eye(3)[y]
    return {
        "Modelo": name,
        "Acierto": accuracy_score(y, picks),
        "LogLoss": log_loss(y, probabilities, labels=CLASS_ORDER),
        "Brier multiclass": np.mean(np.sum((probabilities - one_hot) ** 2, axis=1)),
    }


def flat_stakes(y: np.ndarray, picks: np.ndarray, odds: np.ndarray) -> tuple[int, float, float]:
    selected_odds = odds[np.arange(len(y)), picks]
    pnl = np.where(y == picks, selected_odds - 1, -1.0)
    return len(pnl), float(pnl.sum()), float(100 * pnl.mean())


def main() -> None:
    dataset = pd.read_csv(DATASET)
    dataset["Target_1X2"] = dataset["FTR"].map(TARGET)
    historic = dataset[dataset["Season"].isin(["21-22", "22-23", "23-24", "24-25", "25-26"])].copy()
    current = dataset[dataset["Season"] == "26-27 jornadas 1-7"].copy()
    if current.empty or historic.empty:
        raise ValueError("Se necesitan temporadas históricas y datos actuales 2026/27.")

    b365_fair, b365_margin = probabilities_from_odds(dataset, "B365")
    avg_fair, avg_margin = probabilities_from_odds(dataset, "Avg")
    features = pd.DataFrame({
        "B365_p_X": b365_fair[:, 0],
        "B365_p_1": b365_fair[:, 1],
        "B365_p_2": b365_fair[:, 2],
        "B365_overround": b365_margin,
        "Avg_p_X": avg_fair[:, 0],
        "Avg_p_1": avg_fair[:, 1],
        "Avg_p_2": avg_fair[:, 2],
        "Avg_overround": avg_margin,
    }, index=dataset.index)

    train_idx = historic.index
    test_idx = current.index
    y_train = historic["Target_1X2"].astype(int)
    y_test = current["Target_1X2"].astype(int).to_numpy()
    model = XGBClassifier(
        objective="multi:softprob",
        num_class=3,
        n_estimators=300,
        max_depth=2,
        learning_rate=0.03,
        min_child_weight=8,
        subsample=0.9,
        colsample_bytree=0.9,
        reg_lambda=8.0,
        eval_metric="mlogloss",
        random_state=42,
        n_jobs=4,
    )
    model.fit(features.loc[train_idx], y_train)
    model_probs = model.predict_proba(features.loc[test_idx])

    market_probs, _ = probabilities_from_odds(current, "Avg")
    model_stats = metric_row("XGBoost 1-X-2", y_test, model_probs)
    market_stats = metric_row("Promedio mercado sin margen", y_test, market_probs)

    odds = current[["B365D", "B365H", "B365A"]].astype(float).to_numpy()
    model_picks = model_probs.argmax(axis=1)
    market_picks = market_probs.argmax(axis=1)
    n_model, profit_model, roi_model = flat_stakes(y_test, model_picks, odds)
    n_market, profit_market, roi_market = flat_stakes(y_test, market_picks, odds)

    # One unit on the highest model EV outcome when estimated EV is at least +5%.
    ev = model_probs * odds
    value_picks = ev.argmax(axis=1)
    value_mask = ev.max(axis=1) >= 1.05
    if value_mask.any():
        n_value, profit_value, roi_value = flat_stakes(
            y_test[value_mask], value_picks[value_mask], odds[value_mask]
        )
    else:
        n_value, profit_value, roi_value = 0, 0.0, float("nan")

    out = current[["Matchday", "Date", "HomeTeam", "AwayTeam", "FTR", "B365H", "B365D", "B365A"]].copy()
    out = out.rename(columns={"FTR": "Resultado_real"})
    out["Pick_modelo"] = [LABELS[x] for x in model_picks]
    out["Prob_modelo_1"] = model_probs[:, 1]
    out["Prob_modelo_X"] = model_probs[:, 0]
    out["Prob_modelo_2"] = model_probs[:, 2]
    out["Pick_mercado"] = [LABELS[x] for x in market_picks]
    out["Prob_mercado_1"] = market_probs[:, 1]
    out["Prob_mercado_X"] = market_probs[:, 0]
    out["Prob_mercado_2"] = market_probs[:, 2]
    out["Acierto_modelo"] = model_picks == y_test
    out["EV_pick_modelo_a_cuota_Bet365"] = ev.max(axis=1)
    out["Apuesta_valor_EV_mayor_igual_1_05"] = value_mask
    out.to_csv(PREDICTIONS, index=False, date_format="%Y-%m-%d")

    round_rows = []
    for md, group in out.groupby("Matchday", dropna=True):
        round_rows.append(
            f"| {int(md)} | {len(group)} | {int(group['Acierto_modelo'].sum())} "
            f"| {group['Acierto_modelo'].mean():.1%} |"
        )

    report = f"""# Evaluación 1-X-2, LaLiga 2026/27 jornadas 1–7

## Diseño

- Entrenamiento: temporadas 2021/22 a 2025/26 ({len(historic)} partidos).
- Evaluación fuera de muestra: las jornadas 1–7 de 2026/27 ({len(current)} partidos; un partido aplazado de la jornada 6 no entra).
- Entradas del XGBoost: probabilidades 1-X-2 sin margen y margen de Bet365 y del promedio de mercado. No se usaron cuotas de cierre ni resultados de 2026/27 para entrenar.
- Comparación probabilística: promedio del mercado normalizado para quitar el margen.
- Simulación: una unidad fija por partido a cuotas Bet365; el pick del modelo es la clase más probable. También se informa una estrategia exploratoria de valor estimado ≥5%.

## Métricas probabilísticas

| Sistema | Acierto | Log loss (menor es mejor) | Brier multiclass (menor es mejor) |
|---|---:|---:|---:|
| XGBoost 1-X-2 | {model_stats['Acierto']:.1%} | {model_stats['LogLoss']:.4f} | {model_stats['Brier multiclass']:.4f} |
| Promedio mercado sin margen | {market_stats['Acierto']:.1%} | {market_stats['LogLoss']:.4f} | {market_stats['Brier multiclass']:.4f} |

## Aciertos del modelo por jornada

| Jornada | Partidos | Aciertos | Porcentaje |
|---:|---:|---:|---:|
{chr(10).join(round_rows)}
| **Total** | **{len(current)}** | **{int((model_picks == y_test).sum())}** | **{(model_picks == y_test).mean():.1%}** |

## Simulación plana con Bet365

| Estrategia | Apuestas | Beneficio neto (unidades) | ROI |
|---|---:|---:|---:|
| Pick más probable XGBoost, una apuesta por partido | {n_model} | {profit_model:+.2f} | {roi_model:+.2f}% |
| Favorito del promedio de mercado, cuota Bet365 | {n_market} | {profit_market:+.2f} | {roi_market:+.2f}% |
| Pick de mayor EV estimado ≥5% | {n_value} | {profit_value:+.2f} | {roi_value:+.2f}% |

La muestra actual es pequeña y el modelo conoce las cuotas de las casas como entradas. El rendimiento de 69 partidos no demuestra una ventaja estable; una estrategia basada en el EV estimado es especialmente sensible a mala calibración. El contraste útil aquí es si mejora las métricas probabilísticas frente al promedio de mercado y si mantiene rendimiento en muchas más jornadas futuras.

Predicciones partido a partido: `data/laliga/predicciones_1x2_jornadas_1-7.csv`.
"""
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(report, encoding="utf-8")

    print(f"Entrenamiento: {len(historic)} partidos (2021/22–2025/26)")
    print(f"Evaluación: {len(current)} partidos (jornadas 1–7 de 2026/27)")
    print(pd.DataFrame([model_stats, market_stats]).to_string(index=False, formatters={
        "Acierto": "{:.1%}".format,
        "LogLoss": "{:.4f}".format,
        "Brier multiclass": "{:.4f}".format,
    }))
    print(f"ROI flat XGBoost: {roi_model:+.2f}% ({profit_model:+.2f} unidades / {n_model})")
    print(f"ROI flat mercado: {roi_market:+.2f}% ({profit_market:+.2f} unidades / {n_market})")
    print(f"ROI EV >=5%: {roi_value:+.2f}% ({profit_value:+.2f} unidades / {n_value})")
    print(f"Predicciones: {PREDICTIONS}")
    print(f"Informe: {REPORT}")


if __name__ == "__main__":
    main()
