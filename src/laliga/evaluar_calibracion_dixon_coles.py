"""Evaluate probability calibration for Spain SP1/SP2 Dixon-Coles forecasts.

Calibration parameters are fit only on earlier out-of-sample base forecasts.
The 2021/22-2025/26 block is reported as a retrospective diagnostic because it
has already been inspected in previous Quiniela experiments; it is not a fresh
untouched test set.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
INPUT = DATA / "predicciones_poisson_sp1_sp2_walk_forward.csv"
OUT = DATA / "evaluacion_calibracion_dixon_coles.csv"
RELIABILITY = DATA / "fiabilidad_calibracion_dixon_coles.csv"
REPORT = ROOT / "docs/laliga/calibracion_dixon_coles.md"
DEV_MAX_INDEX = 12  # through 2020/21
HOLDOUT_MIN_INDEX = 13  # 2021/22 onward (previously inspected)
MIN_TRAIN = 1000
L2 = 0.03
SIGNS = ("1", "X", "2")


def softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - logits.max(axis=1, keepdims=True)
    exp = np.exp(shifted)
    return exp / exp.sum(axis=1, keepdims=True)


def fit_temperature(p: np.ndarray, y: np.ndarray) -> float:
    logp = np.log(np.clip(p, 1e-10, 1.0))
    best_t, best_loss = 1.0, float("inf")
    # A fixed, modest grid avoids optimizer dependencies and is selected only
    # on past OOS predictions.
    for temperature in np.linspace(0.60, 1.60, 201):
        calibrated = softmax(logp / temperature)
        loss = -np.log(np.clip(calibrated[np.arange(len(y)), y], 1e-12, 1)).mean()
        if loss < best_loss:
            best_t, best_loss = float(temperature), float(loss)
    return best_t


def fit_class_bias(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Fit regularized multiclass intercepts; preserve relative game ranking."""
    logp = np.log(np.clip(p, 1e-10, 1.0))
    onehot = np.eye(3)[y]
    bias = np.zeros(3)
    # Full-batch gradient descent on a convex, regularized multinomial loss.
    for _ in range(5000):
        calibrated = softmax(logp + bias)
        grad = (calibrated - onehot).mean(axis=0) + L2 * bias
        updated = bias - 0.25 * grad
        updated -= updated.mean()  # remove the unidentifiable common offset
        if np.max(np.abs(updated - bias)) < 1e-10:
            bias = updated
            break
        bias = updated
    return bias


def calibrate(p: np.ndarray, method: str, params: object) -> np.ndarray:
    logp = np.log(np.clip(p, 1e-10, 1.0))
    if method == "Sin calibrar":
        return p.copy()
    if method == "Temperatura":
        return softmax(logp / float(params))
    if method == "Sesgo por signo":
        return softmax(logp + np.asarray(params, dtype=float))
    raise ValueError(method)


def metrics(y: np.ndarray, p: np.ndarray) -> dict[str, float]:
    p = np.clip(p, 1e-12, 1.0)
    pick = p.argmax(axis=1)
    return {
        "partidos": int(len(y)),
        "acierto": float((pick == y).mean()),
        "log_loss": float(-np.log(p[np.arange(len(y)), y]).mean()),
        "brier": float(np.square(p - np.eye(3)[y]).sum(axis=1).mean()),
        "empates_reales": float((y == 1).mean()),
        "probabilidad_media_X": float(p[:, 1].mean()),
        "signo_X_predicho": float((pick == 1).mean()),
    }


def main() -> None:
    frame = pd.read_csv(INPUT)
    frame["kickoff"] = pd.to_datetime(frame.kickoff)
    frame = frame.sort_values(["season_index", "kickoff", "division", "home_name_key"]).reset_index(drop=True)
    pcols = [f"p_{s}_dc" for s in SIGNS]
    rows: list[dict] = []
    predictions: list[pd.DataFrame] = []

    # Prequential development evaluation: for each season, learn a calibrator
    # only from prior-season OOS probabilities, then predict the new season.
    development_indices = sorted(i for i in frame.season_index.unique() if i <= DEV_MAX_INDEX)
    for season_index in development_indices:
        train = frame[(frame.season_index < season_index) & (frame.season_index <= DEV_MAX_INDEX)]
        test = frame[frame.season_index.eq(season_index)].copy()
        if len(train) < MIN_TRAIN:
            continue
        p_train = train[pcols].to_numpy(float)
        y_train = train.target.to_numpy(int)
        params = {
            "Temperatura": fit_temperature(p_train, y_train),
            "Sesgo por signo": fit_class_bias(p_train, y_train),
        }
        raw = test[pcols].to_numpy(float)
        y = test.target.to_numpy(int)
        for method in ("Sin calibrar", "Temperatura", "Sesgo por signo"):
            calibrated = calibrate(raw, method, params.get(method))
            rows.append({"periodo": "Validación temporal desarrollo", "season": test.season.iloc[0],
                         "season_index": season_index, "division": "Ambas", "metodo": method,
                         **metrics(y, calibrated),
                         "parametros": ("T=1.000" if method == "Sin calibrar" else
                                        (f"T={params[method]:.3f}" if method == "Temperatura" else
                                         ",".join(f"{v:.3f}" for v in params[method]))),
                         "n_calibrador": len(train)})

    # Select between fixed, prespecified calibration families using only the
    # chronological development folds, then fit once on all development data.
    dev_scored = pd.DataFrame(rows)
    dev_summary = dev_scored.groupby("metodo", sort=False).agg(
        partidos=("partidos", "sum"),
        log_loss_ponderado=("log_loss", lambda x: float(np.average(x, weights=dev_scored.loc[x.index, "partidos"]))),
        brier_ponderado=("brier", lambda x: float(np.average(x, weights=dev_scored.loc[x.index, "partidos"]))),
        acierto_ponderado=("acierto", lambda x: float(np.average(x, weights=dev_scored.loc[x.index, "partidos"]))),
    ).reset_index()
    ranked = dev_summary[dev_summary.metodo.ne("Sin calibrar")].sort_values(
        ["log_loss_ponderado", "brier_ponderado"])
    selected = str(ranked.metodo.iloc[0]) if not ranked.empty and ranked.iloc[0].log_loss_ponderado < float(
        dev_summary.loc[dev_summary.metodo.eq("Sin calibrar"), "log_loss_ponderado"].iloc[0]) else "Sin calibrar"

    dev = frame[frame.season_index.le(DEV_MAX_INDEX)]
    holdout = frame[frame.season_index.ge(HOLDOUT_MIN_INDEX)]
    p_dev, y_dev = dev[pcols].to_numpy(float), dev.target.to_numpy(int)
    p_hold, y_hold = holdout[pcols].to_numpy(float), holdout.target.to_numpy(int)
    fitted_params: object = None
    if selected == "Temperatura":
        fitted_params = fit_temperature(p_dev, y_dev)
    elif selected == "Sesgo por signo":
        fitted_params = fit_class_bias(p_dev, y_dev)

    # The diagnostic holdout is not used to select a method or parameter.
    for division in ("SP1", "SP2", "Ambas"):
        subset = holdout if division == "Ambas" else holdout[holdout.division.eq(division)]
        p = subset[pcols].to_numpy(float)
        y = subset.target.to_numpy(int)
        for method in ("Sin calibrar", "Temperatura", "Sesgo por signo"):
            if method == selected:
                params = fitted_params
            elif method == "Temperatura":
                params = fit_temperature(p_dev, y_dev)
            elif method == "Sesgo por signo":
                params = fit_class_bias(p_dev, y_dev)
            else:
                params = None
            calibrated = calibrate(p, method, params)
            rows.append({"periodo": "Diagnóstico holdout ya inspeccionado", "season": "21-22 a 25-26",
                         "season_index": -1, "division": division, "metodo": method,
                         **metrics(y, calibrated),
                         "parametros": ("T=1.000" if method == "Sin calibrar" else
                                        (f"T={params:.3f}" if method == "Temperatura" else
                                         ",".join(f"{v:.3f}" for v in params))),
                         "n_calibrador": len(dev)})

    # Reliability bins for the actual fixed calibration selected on development.
    applied = calibrate(p_hold, selected, fitted_params)
    rel_rows = []
    for class_index, sign in enumerate(SIGNS):
        actual = (y_hold == class_index).astype(float)
        forecast = applied[:, class_index]
        bins = np.linspace(0, 1, 11)
        for lo, hi in zip(bins[:-1], bins[1:]):
            mask = (forecast >= lo) & ((forecast < hi) if hi < 1 else (forecast <= hi))
            if not mask.any():
                continue
            rel_rows.append({"signo": sign, "bin_desde": lo, "bin_hasta": hi,
                             "partidos": int(mask.sum()), "probabilidad_media": float(forecast[mask].mean()),
                             "frecuencia_real": float(actual[mask].mean()),
                             "metodo_aplicado": selected})

    # Preserve all seasonal development rows plus holdout summaries.
    result = pd.DataFrame(rows)
    result.to_csv(OUT, index=False)
    pd.DataFrame(rel_rows).to_csv(RELIABILITY, index=False)

    dev_table = dev_summary.sort_values("metodo")
    hold_rows = result[(result.periodo == "Diagnóstico holdout ya inspeccionado") & (result.division == "Ambas")]
    lines = ["# Calibración de probabilidades Dixon-Coles 1-X-2", "",
             f"Se evaluaron {len(frame):,} pronósticos walk-forward de Primera y Segunda. La calibración no cambia el modelo de goles; solo transforma sus probabilidades 1-X-2.", "",
             "## Protocolo", "",
             "En la validación temporal de desarrollo, cada temporada se calibra usando únicamente pronósticos fuera de muestra de temporadas anteriores. Se comparan el modelo sin calibrar, escalado de temperatura (ajusta confianza global) y sesgo regularizado por signo (ajusta la frecuencia general de 1/X/2). La familia se selecciona solo en desarrollo hasta 2020/21; sus parámetros se vuelven a ajustar con todo ese periodo y se aplican sin cambios a 2021/22–2025/26.", "",
             "El bloque 2021/22–2025/26 ya se había inspeccionado en análisis previos de Quiniela; por tanto, aquí es un diagnóstico retrospectivo, no una prueba final intacta. No se usa para elegir calibrador ni sus parámetros.", "",
             "## Validación temporal de desarrollo", "",
             "| Método | Partidos | Acierto | Log loss ↓ | Brier ↓ | Frecuencia real X | P(X) media |", "|---|---:|---:|---:|---:|---:|---:|"]
    for r in dev_table.itertuples(index=False):
        # Fold metrics are already aggregated from disjoint validation seasons.
        groups = dev_scored[dev_scored.metodo.eq(r.metodo)]
        w = groups.partidos.to_numpy(float)
        actual_draw = np.average(groups.empates_reales, weights=w)
        avg_draw_p = np.average(groups.probabilidad_media_X, weights=w)
        lines.append(f"| {r.metodo} | {int(r.partidos):,} | {r.acierto_ponderado:.2%} | {r.log_loss_ponderado:.4f} | {r.brier_ponderado:.4f} | {actual_draw:.2%} | {avg_draw_p:.2%} |")
    lines += ["", f"Calibrador elegido únicamente con desarrollo: **{selected}**" +
              (f" (T={fitted_params:.3f})." if selected == "Temperatura" else
               (f" (sesgos 1/X/2={','.join(f'{v:.3f}' for v in fitted_params)})." if selected == "Sesgo por signo" else ".")),
              "", "## Diagnóstico en 2021/22–2025/26", "",
              "| Método | Partidos | Acierto | Log loss ↓ | Brier ↓ | Frecuencia real X | P(X) media |", "|---|---:|---:|---:|---:|---:|---:|"]
    for r in hold_rows.itertuples(index=False):
        lines.append(f"| {r.metodo} | {int(r.partidos):,} | {r.acierto:.2%} | {r.log_loss:.4f} | {r.brier:.4f} | {r.empates_reales:.2%} | {r.probabilidad_media_X:.2%} |")
    lines += ["", "## Fiabilidad por bandas", "",
              f"El archivo `{RELIABILITY.relative_to(ROOT)}` compara probabilidad y frecuencia observada por signo en bandas de 10 puntos usando el calibrador seleccionado ({selected}). Las bandas con pocas observaciones son ruidosas; no deben leerse como tasas exactas.", "",
              "## Límite y siguiente evaluación", "",
              "La calibración solo puede mejorar la calidad de las probabilidades si el error era sistemático. No puede crear información nueva ni garantiza más aciertos. La exactitud del signo puede quedarse igual aunque log loss/Brier mejoren. El siguiente backtest útil para la Quiniela debe usar un periodo futuro no consultado para elegir ni calibrador ni selector de columnas.", "",
              f"Detalle temporal: `{OUT.relative_to(ROOT)}`. Bandas de fiabilidad: `{RELIABILITY.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Calibrador elegido en desarrollo: {selected}; parámetros finales: {fitted_params}")
    print("Validación desarrollo:\n", dev_summary.to_string(index=False))
    print("Diagnóstico holdout:\n", hold_rows[["metodo", "partidos", "acierto", "log_loss", "brier", "empates_reales", "probabilidad_media_X", "signo_X_predicho"]].to_string(index=False))
    print(f"Informe: {REPORT}")


if __name__ == "__main__":
    import sys
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    main()
