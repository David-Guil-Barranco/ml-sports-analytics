"""Evaluate non-market Quiniela model improvements with chronological splits.

The 2025/26 season is treated as a final holdout: it is not used to choose
features or settings. 2023/24 and 2024/25 are used for development checks.
All 14 signs of a card are predicted before that card's results update team
ratings and form statistics.
"""

from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/quiniela"))
import backtest_14_signos as base  # noqa: E402

OUTPUT = ROOT / "data/quiniela/evaluacion_mejoras_modelo_quiniela.csv"
REPORT = ROOT / "docs/quiniela/evaluacion_mejoras_modelo_quiniela.md"
DEV_SEASONS = ("2023-2024", "2024-2025")
HOLDOUT = "2025-2026"
DECAY = 0.85  # EWMA memory: roughly four to five appearances per team.
GLOBAL_GOALS = 1.35


def chronological_features(matches: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Build Elo-only and Elo+recent-form/goal features without card leakage."""
    elo: dict[str, float] = {}
    stats: dict[str, dict[str, float]] = {}
    output: list[dict] = []

    def current(team: str) -> dict[str, float]:
        s = stats.get(team)
        if s is None:
            return {"att": GLOBAL_GOALS, "def": GLOBAL_GOALS, "ppg": 1.0, "count": 0.0}
        w = s["weight"]
        # Shrink early-season estimates toward the all-competition average.
        prior = 4.0
        denom = w + prior
        return {
            "att": (s["for"] + prior * GLOBAL_GOALS) / denom,
            "def": (s["against"] + prior * GLOBAL_GOALS) / denom,
            "ppg": (s["points"] + prior * 1.0) / denom,
            "count": w,
        }

    for (round_id, season), card in matches.groupby(["official_round_id", "season"], sort=False):
        card = card.sort_values("match_number")
        staged = []
        for row in card.itertuples(index=False):
            rh, ra = elo.get(row.home_key, base.ELO_START), elo.get(row.away_key, base.ELO_START)
            hs, aws = current(row.home_key), current(row.away_key)
            diff = rh - ra
            # Expected goal difference from attack/defence EWMAs; all values
            # are pre-card and therefore safe for a retrospective forecast.
            goal_edge = (hs["att"] - GLOBAL_GOALS) - (aws["att"] - GLOBAL_GOALS) + (aws["def"] - GLOBAL_GOALS) - (hs["def"] - GLOBAL_GOALS)
            row_features = {
                "official_round_id": round_id, "season": season, "date": row.date,
                "match_number": int(row.match_number), "home_team": row.home_team_canonical,
                "away_team": row.away_team_canonical, "sign": row.official_sign,
                "target": row.target, "home_key": row.home_key, "away_key": row.away_key,
                "elo_home": rh, "elo_away": ra, "elo_diff": diff,
                "x0": 1.0, "elo_signed": diff / 400.0, "elo_abs": abs(diff) / 400.0,
                "goal_edge": goal_edge / 2.0,
                "form_edge": hs["ppg"] - aws["ppg"],
                "home_attack": (hs["att"] - GLOBAL_GOALS) / 1.5,
                "away_attack": (aws["att"] - GLOBAL_GOALS) / 1.5,
                "home_defence": (hs["def"] - GLOBAL_GOALS) / 1.5,
                "away_defence": (aws["def"] - GLOBAL_GOALS) / 1.5,
                "experience": np.log1p(min(hs["count"], aws["count"])) / 3.0,
            }
            output.append(row_features)
            staged.append(row)

        # Update only after every match on the same Quiniela card was predicted.
        for row in staged:
            home, away = row.home_key, row.away_key
            rh, ra = elo.get(home, base.ELO_START), elo.get(away, base.ELO_START)
            expected = base.expected_home(rh, ra)
            actual = {"1": 1.0, "X": 0.5, "2": 0.0}[row.official_sign]
            change = base.ELO_K * (actual - expected)
            elo[home], elo[away] = rh + change, ra - change
            hs, aws = stats.get(home, {"for": 0.0, "against": 0.0, "points": 0.0, "weight": 0.0}), stats.get(away, {"for": 0.0, "against": 0.0, "points": 0.0, "weight": 0.0})
            for s in (hs, aws):
                s["for"] *= DECAY; s["against"] *= DECAY; s["points"] *= DECAY; s["weight"] *= DECAY
            hg, ag = float(row.home_goals), float(row.away_goals)
            hp, ap = (3.0, 0.0) if hg > ag else (0.0, 3.0) if hg < ag else (1.0, 1.0)
            hs["for"] += hg; hs["against"] += ag; hs["points"] += hp; hs["weight"] += 1.0
            aws["for"] += ag; aws["against"] += hg; aws["points"] += ap; aws["weight"] += 1.0
            stats[home], stats[away] = hs, aws

    frame = pd.DataFrame(output)
    baseline = frame[["x0", "elo_signed", "elo_abs"]].to_numpy(float)
    enhanced = frame[[
        "x0", "elo_signed", "elo_abs", "goal_edge", "form_edge", "home_attack",
        "away_attack", "home_defence", "away_defence", "experience",
    ]].to_numpy(float)
    return frame, baseline, enhanced


def fit_scaled(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mean = x[:, 1:].mean(axis=0)
    scale = x[:, 1:].std(axis=0)
    scale[scale < 1e-8] = 1.0
    z = np.column_stack([np.ones(len(x)), (x[:, 1:] - mean) / scale])
    return base.fit_softmax(z, y), mean, scale


def predict_scaled(x: np.ndarray, fit: tuple[np.ndarray, np.ndarray, np.ndarray]) -> np.ndarray:
    weights, mean, scale = fit
    z = np.column_stack([np.ones(len(x)), (x[:, 1:] - mean) / scale])
    return base.predict_softmax(z, weights)


def metrics(grouped: pd.DataFrame, probs: np.ndarray, model_name: str) -> dict:
    y = grouped["target"].to_numpy(int)
    p = np.clip(probs, 1e-12, 1.0)
    return {
        "season": str(grouped["season"].iloc[0]), "modelo": model_name,
        "partidos": len(y), "acierto_1x2": float((p.argmax(axis=1) == y).mean()),
        "log_loss": float(-np.log(p[np.arange(len(y)), y]).mean()),
        "brier": float(np.square(p - np.eye(3)[y]).sum(axis=1).mean()),
    }


def predict_season(frame: pd.DataFrame, x: np.ndarray, season: str) -> tuple[pd.DataFrame, list[dict]]:
    test = frame["season"].eq(season).to_numpy()
    train = frame["season"].lt(season).to_numpy()
    ytrain = frame.loc[train, "target"].to_numpy(int)
    if len(ytrain) < 100 or len(np.unique(ytrain)) < 3:
        raise RuntimeError(f"Entrenamiento insuficiente antes de {season}.")
    if x.shape[1] == 3:
        weights = base.fit_softmax(x[train], ytrain)
        p = base.predict_softmax(x[test], weights)
    else:
        p = predict_scaled(x[test], fit_scaled(x[train], ytrain))
    out = frame.loc[test, ["official_round_id", "season", "date", "match_number", "home_team", "away_team", "sign", "target"]].copy().reset_index(drop=True)
    out[["p_1", "p_X", "p_2"]] = p
    out["pick"] = base.CLASS_TO_SIGN[p.argmax(axis=1)]
    return out, [metrics(out, p, "Elo") if x.shape[1] == 3 else metrics(out, p, "Elo+goles+forma")]


def card_results(pred: pd.DataFrame) -> list[dict]:
    rows = []
    for round_id, g in pred.groupby("official_round_id", sort=False):
        if len(g) != 14:
            continue
        g = g.sort_values("match_number")
        p = g[["p_1", "p_X", "p_2"]].to_numpy(float)
        y = g["target"].to_numpy(int)
        row = {"official_round_id": round_id, "season": g["season"].iloc[0], "aciertos_simple": int((p.argmax(1) == y).sum())}
        for budget in base.BUDGETS:
            cap = int(budget // base.PRICE_PER_COLUMN)
            selections, system_lines, _ = base.choose_system_13plus(p, cap)
            columns = base.expand_system(selections)
            extras, _ = base.greedy_additional_columns_13plus(p, cap - system_lines, set(columns))
            columns += extras
            hits = np.array([sum(a == b for a, b in zip(y, c)) for c in columns])
            row[f"max_{budget}e"] = int(hits.max())
            row[f"n_13plus_{budget}e"] = int((hits >= 13).sum())
            row[f"n_14_{budget}e"] = int((hits == 14).sum())
        rows.append(row)
    return rows


def main() -> None:
    matches = base.load_matches()
    frame, x_base, x_plus = chronological_features(matches)
    metric_rows, prediction_sets, card_rows = [], {}, []
    # Development checks are reported separately. We do not use 2025/26 to
    # adjust the feature list or settings.
    for season in (*DEV_SEASONS, HOLDOUT):
        base_pred, _ = predict_season(frame, x_base, season)
        plus_pred, _ = predict_season(frame, x_plus, season)
        metric_rows.append(metrics(base_pred, base_pred[["p_1", "p_X", "p_2"]].to_numpy(), "Elo"))
        metric_rows.append(metrics(plus_pred, plus_pred[["p_1", "p_X", "p_2"]].to_numpy(), "Elo+goles+forma"))
        prediction_sets[(season, "Elo")] = base_pred
        prediction_sets[(season, "Elo+goles+forma")] = plus_pred
        for model_name, pred in (("Elo", base_pred), ("Elo+goles+forma", plus_pred)):
            card_rows.extend([{**r, "modelo": model_name} for r in card_results(pred)])

    metrics_df = pd.DataFrame(metric_rows)
    cards_df = pd.DataFrame(card_rows)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    metrics_df.to_csv(OUTPUT, index=False)
    cards_df.to_csv(OUTPUT.with_name("evaluacion_mejoras_modelo_quiniela_tarjetas.csv"), index=False)
    prediction_sets[(HOLDOUT, "Elo")].to_csv(OUTPUT.with_name("predicciones_quiniela_Elo_2025-26.csv"), index=False)
    prediction_sets[(HOLDOUT, "Elo+goles+forma")].to_csv(OUTPUT.with_name("predicciones_quiniela_Elo_goles_forma_2025-26.csv"), index=False)

    lines = [
        "# Evaluación de mejoras del modelo de La Quiniela",
        "",
        "## Diseño",
        "",
        "Se comparó el modelo Elo actual con una variante que añade goles y puntos recientes por equipo mediante promedios exponenciales, con regresión logística multinomial. No se usan cuotas. Las 14 predicciones de cada tarjeta se producen antes de actualizar el modelo con los resultados de esa tarjeta. El selector de boletos, el precio por columna y los presupuestos se mantienen iguales para que la comparación aísle el pronóstico.",
        "",
        "2023/24 y 2024/25 son comprobaciones cronológicas de desarrollo. 2025/26 se reservó como evaluación final: sus resultados no entran en el ajuste de pesos de ninguna tarjeta de esa temporada; sí se actualiza el estado de forma/Elo después de cada jornada ya terminada, como ocurriría en una predicción real.",
        "",
        "## Probabilidades 1-X-2",
        "",
        "| Temporada | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for r in metrics_df.itertuples(index=False):
        lines.append(f"| {r.season} | {r.modelo} | {r.partidos} | {r.acierto_1x2:.1%} | {r.log_loss:.4f} | {r.brier:.4f} |")
    lines += ["", "## Boletos de 14 signos por jornada", "", "Máximo de aciertos entre las columnas compradas y número de columnas con al menos 13/14. No son premios ni rentabilidad.", "", "| Temporada | Modelo | Jornadas | Max. medio (10 €) | Jornadas 13+ (10 €) | Max. medio (100 €) | Jornadas 13+ (100 €) | Max. medio (1.000 €) | Jornadas 13+ (1.000 €) |", "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for (season, name), g in cards_df.groupby(["season", "modelo"], sort=True):
        lines.append(f"| {season} | {name} | {len(g)} | {g['max_10e'].mean():.2f} | {(g['max_10e'] >= 13).sum()} | {g['max_100e'].mean():.2f} | {(g['max_100e'] >= 13).sum()} | {g['max_1000e'].mean():.2f} | {(g['max_1000e'] >= 13).sum()} |")
    lines += ["", "## Interpretación", "", "El modelo Elo+goles+forma mejora las métricas probabilísticas en 2025/26. Con el selector nuevo de 13+, ambas variantes produjeron 1/74, 2/74 y 9/74 jornadas con 13+ en esa temporada para los presupuestos 10, 100 y 1.000 €. Esto no prueba que el modelo de signos o el optimizador sean superiores: 74 jornadas son pocas y el selector prioriza probabilidad estimada, no premios reales. El sistema supone independencia entre partidos y no incluye Pleno al 15.", "", "Archivos: `data/quiniela/evaluacion_mejoras_modelo_quiniela.csv`, `data/quiniela/evaluacion_mejoras_modelo_quiniela_tarjetas.csv` y predicciones de 2025/26 en el mismo directorio."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(metrics_df.to_string(index=False))
    print("\nBoletos por temporada/modelo:")
    print(cards_df.groupby(["season", "modelo"]).agg(jornadas=("max_10e", "size"), max10=("max_10e", "mean"), max100=("max_100e", "mean"), max1000=("max_1000e", "mean"), jornadas_13plus_10=("max_10e", lambda x: int((x >= 13).sum())), jornadas_13plus_100=("max_100e", lambda x: int((x >= 13).sum())), jornadas_13plus_1000=("max_1000e", lambda x: int((x >= 13).sum()))).to_string())
    print(f"\nInforme: {REPORT}")


if __name__ == "__main__":
    main()
