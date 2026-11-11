"""Backtest 1-X-2 walk-forward using only Spain's Primera and Segunda.

Uses Football-Data results from 2008/09 to 2025/26. No Quiniela cards or odds
are inputs. Each full season is predicted using only earlier seasons/results.
"""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
OUT_PRED = DATA / "predicciones_sp1_sp2_walk_forward.csv"
OUT_METRICS = DATA / "evaluacion_sp1_sp2_walk_forward.csv"
REPORT = ROOT / "docs/laliga/evaluacion_modelo_sp1_sp2.md"

sys.path.insert(0, str(ROOT / "src/laliga"))
import modelo_base as common  # noqa: E402

SEASONS = tuple(f"{year:02d}-{(year + 1) % 100:02d}" for year in range(8, 26))
CLASS = {"H": 0, "D": 1, "A": 2}
SIGNS = np.array(["1", "X", "2"])
FEATURES = ["elo_signed", "elo_abs", "goal_edge", "form_edge", "home_attack",
            "away_attack", "home_defence", "away_defence", "experience"]


def input_path(division: str, season: str) -> Path:
    start = int(season[:2])
    # Older files downloaded in this task use Football-Data's four-digit code;
    # the files already in the project use the readable 21-22 naming scheme.
    suffix = season if start >= 21 else season.replace("-", "")
    return DATA / f"{division}_{suffix}.csv"


def load_spain() -> pd.DataFrame:
    frames = []
    missing_files = []
    for season_index, season in enumerate(SEASONS):
        for division in ("SP1", "SP2"):
            path = input_path(division, season)
            if not path.exists():
                missing_files.append(str(path.relative_to(ROOT)))
                continue
            frame = pd.read_csv(path, usecols=lambda c: c in {
                "Date", "Time", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "HxG", "AxG"
            }, encoding="latin-1")
            frame = frame.dropna(subset=["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]).copy()
            dates = pd.to_datetime(frame["Date"], errors="coerce", dayfirst=True)
            time = frame.get("Time", pd.Series("12:00", index=frame.index)).fillna("12:00").astype(str).str.slice(0, 8)
            frame["kickoff"] = pd.to_datetime(dates.dt.strftime("%Y-%m-%d") + " " + time, errors="coerce")
            frame["home_goals"] = pd.to_numeric(frame.FTHG, errors="coerce")
            frame["away_goals"] = pd.to_numeric(frame.FTAG, errors="coerce")
            frame = frame.dropna(subset=["kickoff", "home_goals", "away_goals"])
            frame["target"] = np.select(
                [frame.home_goals > frame.away_goals, frame.home_goals == frame.away_goals],
                [0, 1], default=2,
            ).astype(int)
            frame["season"] = season
            frame["season_index"] = season_index
            frame["division"] = division
            frame["home_name_key"] = frame.HomeTeam.map(common.team_key)
            frame["away_name_key"] = frame.AwayTeam.map(common.team_key)
            frame["home_key"] = "spain:" + frame.home_name_key
            frame["away_key"] = "spain:" + frame.away_name_key
            frames.append(frame[["kickoff", "season", "season_index", "division", "HomeTeam", "AwayTeam",
                                 "home_key", "away_key", "home_name_key", "away_name_key",
                                 "home_goals", "away_goals", "target"] +
                                (["HxG", "AxG"] if {"HxG", "AxG"}.issubset(frame.columns) else [])])
    if missing_files:
        raise FileNotFoundError("Faltan archivos SP1/SP2: " + ", ".join(missing_files))
    matches = pd.concat(frames, ignore_index=True, sort=False)
    matches = matches.drop_duplicates(["kickoff", "division", "home_key", "away_key"]).sort_values(
        ["kickoff", "division", "home_key", "away_key"]
    ).reset_index(drop=True)
    sys.path.insert(0, str(ROOT / "src/laliga"))
    import xg  # noqa: E402
    return xg.attach_understat(matches)


def metrics_for(y: np.ndarray, probs: np.ndarray) -> dict:
    p = np.clip(probs, 1e-12, 1.0)
    return {
        "matches": len(y), "accuracy": float((p.argmax(axis=1) == y).mean()),
        "log_loss": float(-np.log(p[np.arange(len(y)), y]).mean()),
        "brier": float(np.square(p - np.eye(3)[y]).sum(axis=1).mean()),
    }


def fit_historical_bias(prior_probs: np.ndarray, prior_y: np.ndarray) -> np.ndarray:
    """Learn small class-logit corrections using only earlier OOS seasons."""
    if len(prior_y) < 300:
        return np.zeros(3)
    logp = np.log(np.clip(prior_probs, 1e-9, 1.0))
    bias = np.zeros(3)
    onehot = np.eye(3)[prior_y]
    for step in range(1200):
        logits = logp + bias
        probs = np.exp(logits - logits.max(axis=1, keepdims=True))
        probs /= probs.sum(axis=1, keepdims=True)
        grad = (probs - onehot).mean(axis=0) + 0.20 * bias
        bias -= (0.08 / (1 + step / 300)) * grad
        bias -= bias.mean()
    return np.clip(bias, -0.7, 0.7)


def apply_logit_bias(probs: np.ndarray, bias: np.ndarray) -> np.ndarray:
    logits = np.log(np.clip(probs, 1e-9, 1.0)) + bias
    logits -= logits.max(axis=1, keepdims=True)
    adjusted = np.exp(logits)
    return adjusted / adjusted.sum(axis=1, keepdims=True)


MARKET_COLUMNS = (("AvgH", "AvgD", "AvgA"), ("BbAvH", "BbAvD", "BbAvA"), ("B365H", "B365D", "B365A"))


def market_probabilities() -> pd.DataFrame:
    """Probabilidades implícitas del mercado (cuota media, margen quitado de forma proporcional).

    Solo se usan como referencia de evaluación, nunca como variables del modelo.
    Football-Data no guarda la hora de captura de la cuota media: es un benchmark
    orientativo, no estrictamente disponible al cierre de cada tarjeta.
    """
    rows = []
    for season in SEASONS[1:]:
        for division in ("SP1", "SP2"):
            frame = pd.read_csv(input_path(division, season), encoding="latin-1")
            columns = next((c for c in MARKET_COLUMNS if set(c).issubset(frame.columns)), None)
            if columns is None:
                continue
            odds = frame[list(columns)].apply(pd.to_numeric, errors="coerce").to_numpy(float)
            inverse = 1.0 / odds
            probs = inverse / inverse.sum(axis=1, keepdims=True)
            rows.append(pd.DataFrame({
                "season": season, "division": division,
                "home_team": frame.HomeTeam, "away_team": frame.AwayTeam,
                "m_1": probs[:, 0], "m_X": probs[:, 1], "m_2": probs[:, 2],
            }))
    market = pd.concat(rows, ignore_index=True).dropna(subset=["m_1", "m_X", "m_2"])
    return market.drop_duplicates(["season", "division", "home_team", "away_team"])


def market_blend_weights(frame: pd.DataFrame, model_columns: list[str]) -> list[tuple[str, float]]:
    """Peso del modelo en una mezcla log-lineal con el mercado, elegido solo con temporadas previas."""
    seasons = sorted(frame.season.unique())
    grid = np.linspace(0.0, 1.0, 21)
    out = []
    for index in range(3, len(seasons)):
        train = frame[frame.season.isin(seasons[:index])]
        y = train.target.to_numpy(int)
        log_model = np.log(np.clip(train[model_columns].to_numpy(float), 1e-12, 1.0))
        log_market = np.log(np.clip(train[["m_1", "m_X", "m_2"]].to_numpy(float), 1e-12, 1.0))
        losses = []
        for w in grid:
            logits = w * log_model + (1.0 - w) * log_market
            probs = np.exp(logits - logits.max(axis=1, keepdims=True))
            probs /= probs.sum(axis=1, keepdims=True)
            losses.append(-np.log(probs[np.arange(len(y)), y]).mean())
        out.append((seasons[index], float(grid[int(np.argmin(losses))])))
    return out


def main() -> None:
    matches = load_spain()
    features = common.build_features(matches)
    features["season_index"] = features.season.map({season: i for i, season in enumerate(SEASONS)})
    # build_features preserves the season/division and pre-match state columns.
    divisions = ["SP1", "SP2"]
    division_matrix = np.column_stack([(features.division == d).to_numpy(float) for d in divisions])
    x_full = np.column_stack([np.ones(len(features)), features[FEATURES].to_numpy(float), division_matrix])
    x_elo = np.column_stack([np.ones(len(features)), features[["elo_signed", "elo_abs"]].to_numpy(float), division_matrix])
    predictions = []
    prior_oos_probs = {division: [] for division in divisions}
    prior_oos_targets = {division: [] for division in divisions}

    # 2008/09 initializes historical team strength; every later complete season
    # is evaluated out of sample, with any earlier season available for fitting.
    for season_index, season in enumerate(SEASONS[1:], start=1):
        train = features.season_index.lt(season_index).to_numpy()
        test = features.season_index.eq(season_index).to_numpy()
        ytrain = features.loc[train, "target"].to_numpy(int)
        fit_full = common.fit_softmax(x_full[train], ytrain)
        fit_elo = common.fit_softmax(x_elo[train], ytrain)
        p_full = common.predict(x_full[test], fit_full)
        p_adaptive = np.zeros_like(p_full)
        biases = {}
        test_divisions = features.loc[test, "division"].to_numpy()
        y_test = features.loc[test, "target"].to_numpy(int)
        for division in divisions:
            mask = test_divisions == division
            past_p = (np.concatenate(prior_oos_probs[division])
                      if prior_oos_probs[division] else np.empty((0, 3)))
            past_y = (np.concatenate(prior_oos_targets[division])
                      if prior_oos_targets[division] else np.empty(0, dtype=int))
            bias = fit_historical_bias(past_p, past_y)
            biases[division] = bias
            p_adaptive[mask] = apply_logit_bias(p_full[mask], bias)
        p_elo = common.predict(x_elo[test], fit_elo)
        p_local = np.zeros_like(p_full)
        for division in divisions:
            train_div = train & features.division.eq(division).to_numpy()
            test_div = test & features.division.eq(division).to_numpy()
            fit = common.fit_softmax(
                np.column_stack([np.ones(train_div.sum()), features.loc[train_div, FEATURES].to_numpy(float)]),
                features.loc[train_div, "target"].to_numpy(int),
            )
            x_test_local = np.column_stack([np.ones(test_div.sum()), features.loc[test_div, FEATURES].to_numpy(float)])
            p_local[features.loc[test, "division"].eq(division).to_numpy()] = common.predict(x_test_local, fit)

        part = features.loc[test].copy().reset_index(drop=True)
        part[["p_1", "p_X", "p_2"]] = p_full
        part[["p_1_adaptive", "p_X_adaptive", "p_2_adaptive"]] = p_adaptive
        part["bias_1"] = [biases[d][0] for d in test_divisions]
        part["bias_X"] = [biases[d][1] for d in test_divisions]
        part["bias_2"] = [biases[d][2] for d in test_divisions]
        part[["p_1_elo", "p_X_elo", "p_2_elo"]] = p_elo
        part[["p_1_local", "p_X_local", "p_2_local"]] = p_local
        part["pick"] = SIGNS[p_full.argmax(axis=1)]
        part["pick_adaptive"] = SIGNS[p_adaptive.argmax(axis=1)]
        predictions.append(part)
        for division in divisions:
            mask = test_divisions == division
            prior_oos_probs[division].append(p_full[mask])
            prior_oos_targets[division].append(y_test[mask])
        print(f"{season}: {len(part):,} partidos; corrección SP1={biases['SP1'].round(3)}, SP2={biases['SP2'].round(3)}")

    pred = pd.concat(predictions, ignore_index=True)
    pred.to_csv(OUT_PRED, index=False, date_format="%Y-%m-%d %H:%M:%S")

    rows = []
    models = {
        "Elo + forma/goles (SP1+SP2)": ["p_1", "p_X", "p_2"],
        "Elo + forma/goles + corrección aprendida": ["p_1_adaptive", "p_X_adaptive", "p_2_adaptive"],
        "Elo (SP1+SP2)": ["p_1_elo", "p_X_elo", "p_2_elo"],
        "Elo + forma/goles (solo división)": ["p_1_local", "p_X_local", "p_2_local"],
    }
    for (season, division), group in pred.groupby(["season", "division"], sort=True):
        y = group.target.to_numpy(int)
        for name, columns in models.items():
            rows.append({"season": season, "division": division, "model": name,
                         **metrics_for(y, group[columns].to_numpy(float))})
        prior = features.loc[features.season_index.lt(group.season_index.iloc[0]) &
                             features.division.eq(division), "target"]
        frequency = prior.value_counts(normalize=True).reindex(range(3), fill_value=0).to_numpy()
        rows.append({"season": season, "division": division, "model": "Frecuencia histórica división",
                     **metrics_for(y, np.tile(frequency, (len(y), 1)))})
    metrics = pd.DataFrame(rows)
    metrics.to_csv(OUT_METRICS, index=False)

    overall = []
    for name, columns in models.items():
        overall.append({"model": name, **metrics_for(pred.target.to_numpy(int), pred[columns].to_numpy(float))})
    frequency_by_season_division = {}
    for season_index in sorted(pred.season_index.unique()):
        for division in divisions:
            prior = features.loc[features.season_index.lt(season_index) &
                                 features.division.eq(division), "target"]
            frequency_by_season_division[(season_index, division)] = prior.value_counts(
                normalize=True
            ).reindex(range(3), fill_value=0).to_numpy()
    p_frequency = np.vstack([
        frequency_by_season_division[(i, d)]
        for i, d in zip(pred.season_index, pred.division)
    ])
    overall.append({"model": "Frecuencia histórica división", **metrics_for(
        pred.target.to_numpy(int), p_frequency)})
    overall_df = pd.DataFrame(overall)

    market = market_probabilities()
    paired = pred.merge(market, on=["season", "division", "home_team", "away_team"], how="inner")
    y_paired = paired.target.to_numpy(int)
    market_rows = [
        {"model": "Mercado (cuota media sin margen)", **metrics_for(y_paired, paired[["m_1", "m_X", "m_2"]].to_numpy(float))},
        {"model": "Elo + forma/goles (SP1+SP2)", **metrics_for(y_paired, paired[["p_1", "p_X", "p_2"]].to_numpy(float))},
        {"model": "Elo (SP1+SP2)", **metrics_for(y_paired, paired[["p_1_elo", "p_X_elo", "p_2_elo"]].to_numpy(float))},
    ]
    blend = market_blend_weights(paired, ["p_1", "p_X", "p_2"])
    modal_x_market = float((paired[["m_1", "m_X", "m_2"]].to_numpy().argmax(axis=1) == 1).mean())
    modal_x_model = float((paired[["p_1", "p_X", "p_2"]].to_numpy().argmax(axis=1) == 1).mean())

    lines = ["# Backtest 1-X-2 de Primera y Segunda españolas", "",
             f"Fuente: {len(matches):,} partidos finalizados de los CSV Football-Data SP1/SP2, temporadas 2008/09–2025/26. No se lee el histórico Quiniela ni se usan cuotas como variables. La temporada 2008/09 se usa como historial inicial; se generan {len(pred):,} predicciones walk-forward para 2009/10–2025/26. Cada predicción se calcula antes de actualizar los ratings con el resultado del partido (y los partidos simultáneos se predicen juntos).", "",
             "## Resultado total fuera de muestra", "",
             "| Modelo | Partidos evaluados | Acierto 1-X-2 | Log loss ↓ | Brier ↓ |", "|---|---:|---:|---:|---:|"]
    for r in overall_df.itertuples(index=False):
        lines.append(f"| {r.model} | {r.matches:,} | {r.accuracy:.2%} | {r.log_loss:.4f} | {r.brier:.4f} |")
    lines += ["", "## Referencia de mercado (mismos partidos)", "",
              f"Partidos con cuota media disponible: {len(paired):,} de {len(pred):,}. Las cuotas solo se usan para evaluar, nunca como variables del modelo; Football-Data no guarda la hora de captura de la cuota media, así que es una referencia orientativa.", "",
              "| Predictor | Partidos | Acierto 1-X-2 | Log loss ↓ | Brier ↓ |", "|---|---:|---:|---:|---:|"]
    for r in market_rows:
        lines.append(f"| {r['model']} | {r['matches']:,} | {r['accuracy']:.2%} | {r['log_loss']:.4f} | {r['brier']:.4f} |")
    lines += ["", "Peso óptimo del modelo en una mezcla log-lineal con el mercado, elegido solo con temporadas anteriores (0 = el modelo no añade información al mercado):", "",
              ", ".join(f"{season}: {weight:.2f}" for season, weight in blend), "",
              f"Signo X como más probable: mercado {modal_x_market:.2%}, modelo {modal_x_model:.2%}, frente a una tasa real de empates de {(y_paired == 1).mean():.2%}. Que la X casi nunca sea el signo modal es lo esperable también para el mercado, no un defecto del modelo."]
    lines += ["", "## Resultados por temporada y división", "",
              "| Temporada | División | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ |", "|---|---|---|---:|---:|---:|---:|"]
    for r in metrics.itertuples(index=False):
        lines.append(f"| {r.season} | {r.division} | {r.model} | {r.matches:,} | {r.accuracy:.2%} | {r.log_loss:.4f} | {r.brier:.4f} |")
    lines += ["", "## Ajuste adaptativo por errores históricos", "",
              "Se añade un experimento que aprende tres correcciones pequeñas de logit por división a partir de las probabilidades y resultados fuera de muestra de temporadas ya cerradas. La corrección de una temporada nunca ve sus propios resultados; solo se aplica a la siguiente. Se contrae hacia cero para evitar reaccionar en exceso al ruido. Se informa como candidato, no como reemplazo automático: compárese su acierto, log loss y Brier con el modelo base.", "",
              "## Alcance e interpretación", "",
              "La prueba responde al rendimiento 1-X-2 en partidos reales de Primera y Segunda, no a resultados de tarjetas de Quiniela ni a la rentabilidad de apuestas. Se incluyen todos los partidos con marcador disponible en esos dos archivos, aunque nunca aparecieran en la Quiniela. La referencia de frecuencia usa solo resultados previos de la división. Los porcentajes no garantizan el rendimiento futuro; las métricas de log loss y Brier evalúan además si las probabilidades asignadas son razonables.", "",
              f"Predicciones partido a partido: `{OUT_PRED.relative_to(ROOT)}`. Métricas por temporada/división: `{OUT_METRICS.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\nResultado total:")
    print(overall_df.to_string(index=False))
    print(f"\nEvaluación completa: {len(pred):,} partidos. Informe: {REPORT}")


if __name__ == "__main__":
    main()
