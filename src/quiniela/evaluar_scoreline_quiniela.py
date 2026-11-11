"""Test a scoreline-first Poisson model for all 14 Quiniela signs.

No odds are used. Hyperparameters are selected on 2023/24 and 2024/25 only;
2025/26 is held out for the final comparison with the direct 1-X-2 model.
"""
from __future__ import annotations

from collections import defaultdict
from itertools import product
from math import exp, lgamma
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/quiniela"))
import backtest_14_signos as base  # noqa: E402

SOURCE = ROOT / "data/quiniela/historical_quiniela_master.csv"
OUT = ROOT / "data/quiniela/evaluacion_scoreline_quiniela.csv"
REPORT = ROOT / "docs/quiniela/evaluacion_scoreline_quiniela.md"
DEV = ("2023-2024", "2024-2025")
HOLDOUT = "2025-2026"
MAX_GOALS = 10
DECAYS = (0.70, 0.85, 0.95)
PRIORS = (3.0, 8.0, 16.0)
STRENGTHS = (0.35, 0.65, 1.0)


def poisson_vector(rate: float) -> np.ndarray:
    # Recurrence avoids scipy and is numerically stable for the clipped rates.
    p = np.empty(MAX_GOALS + 1, dtype=float)
    p[0] = exp(-rate)
    for k in range(1, MAX_GOALS + 1):
        p[k] = p[k - 1] * rate / k
    p /= p.sum()  # Fold the tiny >10-goal tail into the modeled score grid.
    return p


def scoreline_probs(lambda_home: float, lambda_away: float) -> tuple[np.ndarray, str]:
    grid = np.outer(poisson_vector(lambda_home), poisson_vector(lambda_away))
    # target classes follow the project convention: 1=home, X=draw, 2=away.
    p1 = float(np.tril(grid, -1).sum())
    px = float(np.trace(grid))
    p2 = float(np.triu(grid, 1).sum())
    p = np.array([p1, px, p2])
    p /= p.sum()
    h, a = np.unravel_index(int(grid.argmax()), grid.shape)
    return p, f"{h}-{a}"


def run_model(matches: pd.DataFrame, decay: float, prior_n: float, strength: float) -> pd.DataFrame:
    """Walk forward card by card; use EW team scoring/conceding rates."""
    teams: dict[str, dict[str, float]] = defaultdict(lambda: {
        "h_for": 0.0, "h_against": 0.0, "h_n": 0.0,
        "a_for": 0.0, "a_against": 0.0, "a_n": 0.0,
    })
    # Broad historical baselines; updated only from results already played.
    global_h_sum, global_a_sum, global_n = 14.0, 12.0, 10.0
    output: list[dict] = []
    for (round_id, season), card in matches.groupby(["official_round_id", "season"], sort=False):
        card = card.sort_values("match_number")
        staged = []
        mu_h = global_h_sum / global_n
        mu_a = global_a_sum / global_n
        for row in card.itertuples(index=False):
            hs, aws = teams[row.home_key], teams[row.away_key]
            h_att = (hs["h_for"] + prior_n * mu_h) / (hs["h_n"] + prior_n)
            h_conc = (hs["h_against"] + prior_n * mu_a) / (hs["h_n"] + prior_n)
            a_att = (aws["a_for"] + prior_n * mu_a) / (aws["a_n"] + prior_n)
            a_conc = (aws["a_against"] + prior_n * mu_h) / (aws["a_n"] + prior_n)
            lam_h = mu_h * (h_att / mu_h) ** strength * (a_conc / mu_h) ** strength
            lam_a = mu_a * (a_att / mu_a) ** strength * (h_conc / mu_a) ** strength
            lam_h, lam_a = float(np.clip(lam_h, 0.15, 5.0)), float(np.clip(lam_a, 0.15, 5.0))
            p, modal = scoreline_probs(lam_h, lam_a)
            output.append({
                "official_round_id": round_id, "season": season, "date": row.date,
                "match_number": int(row.match_number), "home_team": row.home_team_canonical,
                "away_team": row.away_team_canonical, "official_sign": row.official_sign,
                "target": row.target, "lambda_home": lam_h, "lambda_away": lam_a,
                "scoreline_modal": modal,
                "_actual_score": f"{int(row.home_goals)}-{int(row.away_goals)}",
                "p_1": p[0], "p_X": p[1], "p_2": p[2],
            })
            staged.append(row)

        # Update states after predicting the complete card.
        for row in staged:
            hs, aws = teams[row.home_key], teams[row.away_key]
            for s in (hs, aws):
                for key in ("h_for", "h_against", "h_n", "a_for", "a_against", "a_n"):
                    s[key] *= decay
            hg, ag = float(row.home_goals), float(row.away_goals)
            hs["h_for"] += hg; hs["h_against"] += ag; hs["h_n"] += 1.0
            aws["a_for"] += ag; aws["a_against"] += hg; aws["a_n"] += 1.0
            global_h_sum += hg; global_a_sum += ag; global_n += 1.0
    return pd.DataFrame(output)


def metric_row(pred: pd.DataFrame, name: str) -> dict:
    y = pred["target"].to_numpy(int)
    p = np.clip(pred[["p_1", "p_X", "p_2"]].to_numpy(float), 1e-12, 1)
    return {
        "temporada": str(pred["season"].iloc[0]), "modelo": name, "partidos": len(pred),
        "acierto_1x2": float((p.argmax(axis=1) == y).mean()),
        "log_loss": float(-np.log(p[np.arange(len(y)), y]).mean()),
        "brier": float(np.square(p - np.eye(3)[y]).sum(axis=1).mean()),
        "marcador_modal_exacto": float((pred["scoreline_modal"].to_numpy() == (pred["_actual_score"]).to_numpy()).mean()),
    }


def prepare(matches: pd.DataFrame) -> pd.DataFrame:
    # The live season can contain scheduled, not-yet-played fixtures.
    f = matches[matches["season"].le(HOLDOUT)].dropna(subset=["home_goals", "away_goals"]).copy()
    f["_actual_score"] = f["home_goals"].astype(int).astype(str) + "-" + f["away_goals"].astype(int).astype(str)
    return f


def evaluate_cards(pred: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for rid, group in pred.groupby("official_round_id", sort=False):
        if len(group) != 14:
            continue
        group = group.sort_values("match_number")
        p = group[["p_1", "p_X", "p_2"]].to_numpy(float)
        y = group["target"].to_numpy(int)
        row = {"official_round_id": rid, "season": group["season"].iloc[0]}
        for budget in base.BUDGETS:
            cap = int(budget // base.PRICE_PER_COLUMN)
            signs, sys_lines, _ = base.choose_system_13plus(p, cap)
            columns = base.expand_system(signs)
            extras, _ = base.greedy_additional_columns_13plus(p, cap - sys_lines, set(columns))
            columns += extras
            hits = np.array([sum(a == b for a, b in zip(y, c)) for c in columns])
            row[f"max_{budget}"] = int(hits.max())
            row[f"13plus_{budget}"] = int((hits >= 13).any())
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    matches = prepare(base.load_matches())
    scored_candidates = []
    all_preds: dict[tuple[float, float, float], pd.DataFrame] = {}
    for decay, prior_n, strength in product(DECAYS, PRIORS, STRENGTHS):
        pred = run_model(matches, decay, prior_n, strength)
        all_preds[(decay, prior_n, strength)] = pred
        dev_frames = [pred[pred["season"].eq(s)] for s in DEV]
        dev = pd.concat(dev_frames, ignore_index=True)
        y = dev["target"].to_numpy(int)
        p = np.clip(dev[["p_1", "p_X", "p_2"]].to_numpy(float), 1e-12, 1)
        scored_candidates.append({
            "decay": decay, "prior_matches": prior_n, "team_strength": strength,
            "development_log_loss": float(-np.log(p[np.arange(len(y)), y]).mean()),
            "development_brier": float(np.square(p - np.eye(3)[y]).sum(axis=1).mean()),
        })
    tuning = pd.DataFrame(scored_candidates).sort_values(["development_log_loss", "development_brier"])
    best = tuning.iloc[0]
    key = (float(best.decay), float(best.prior_matches), float(best.team_strength))
    best_pred = all_preds[key]
    rows = []
    for season in (*DEV, HOLDOUT):
        group = best_pred[best_pred["season"].eq(season)].copy()
        rows.append(metric_row(group, "Poisson scoreline Quiniela"))

    # Compare against the direct-sign Elo+goals/form model on the same seasons.
    direct = pd.read_csv(ROOT / "data/quiniela/evaluacion_mejoras_modelo_quiniela.csv")
    comparison = pd.concat([pd.DataFrame(rows), direct[direct["season"].astype(str).isin((*DEV, HOLDOUT))].rename(columns={
        "season": "temporada", "modelo": "modelo", "partidos": "partidos", "acierto_1x2": "acierto_1x2", "log_loss": "log_loss", "brier": "brier",
    })[["temporada", "modelo", "partidos", "acierto_1x2", "log_loss", "brier"]]], ignore_index=True, sort=False)
    cards = evaluate_cards(best_pred[best_pred["season"].isin((*DEV, HOLDOUT))])
    cards.to_csv(OUT.with_name("evaluacion_scoreline_quiniela_tarjetas.csv"), index=False)
    best_pred[best_pred["season"].eq(HOLDOUT)].to_csv(OUT.with_name("predicciones_scoreline_quiniela_2025-26.csv"), index=False)
    tuning.to_csv(OUT.with_name("ajuste_scoreline_quiniela.csv"), index=False)
    comparison.to_csv(OUT, index=False)
    lines = [
        "# Modelo de marcadores para La Quiniela",
        "",
        "## Método",
        "",
        "Este modelo estima goles esperados para local y visitante a partir de promedios exponenciales de goles marcados/encajados por equipo y condición local/visitante. Para cada partido calcula la matriz de probabilidades Poisson de marcadores 0–10, obtiene el marcador modal y suma las celdas para derivar P(1), P(X) y P(2). No usa cuotas. El estado de cada equipo se actualiza solo después de predecir los 14 partidos de la tarjeta.",
        "",
        f"Los parámetros se seleccionaron minimizando log loss en 2023/24 y 2024/25; 2025/26 queda como prueba final. Parámetros seleccionados: decay={key[0]}, prior={key[1]} apariciones y fuerza={key[2]}.",
        "",
        "La fuente no identifica competición para los partidos (los etiqueta UNKNOWN), así que se usa un promedio global de la Quiniela con estadísticas por equipo; esto mezcla Primera, Segunda y otras competiciones y limita la interpretación de las tasas de gol.",
        "",
        "## Probabilidades 1-X-2 fuera de muestra",
        "",
        "| Temporada | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Marcador modal exacto |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(f"| {r['temporada']} | {r['modelo']} | {r['partidos']} | {r['acierto_1x2']:.1%} | {r['log_loss']:.4f} | {r['brier']:.4f} | {r['marcador_modal_exacto']:.1%} |")
    lines += ["", "## Comparación directa en 2025/26", "", "| Modelo | Acierto | Log loss ↓ | Brier ↓ |", "|---|---:|---:|---:|"]
    for r in comparison[comparison["temporada"].astype(str).eq(HOLDOUT)].itertuples(index=False):
        lines.append(f"| {r.modelo} | {r.acierto_1x2:.1%} | {r.log_loss:.4f} | {r.brier:.4f} |")
    lines += ["", "## Límite del resultado", "", "Una mejora en 1-X-2 no garantiza que mejoren las columnas ni los premios. La selección de dobles/triples mantiene el método de cobertura de los 14 signos y la hipótesis de independencia. Esta prueba responde si conviene modelar primero goles, pero no demuestra rentabilidad. La ausencia de categoría/competición por partido y el pequeño número de tarjetas de prueba son limitaciones importantes.", "", "Archivos: `data/quiniela/evaluacion_scoreline_quiniela.csv`, `data/quiniela/evaluacion_scoreline_quiniela_tarjetas.csv`, `data/quiniela/ajuste_scoreline_quiniela.csv`, y las predicciones de la temporada de prueba en `data/quiniela/predicciones_scoreline_quiniela_2025-26.csv`."]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Parámetros elegidos:", key)
    print(comparison.to_string(index=False))
    cards["season"] = cards["season"].astype(str)
    print("\nBoletos por temporada:")
    print(cards.groupby("season").agg(jornadas=("max_10", "size"), media_max_10=("max_10", "mean"), media_max_100=("max_100", "mean"), media_max_1000=("max_1000", "mean"), trece_10=("13plus_10", "sum"), trece_100=("13plus_100", "sum"), trece_1000=("13plus_1000", "sum")).to_string())
    print("Informe:", REPORT)


if __name__ == "__main__":
    main()
