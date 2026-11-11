"""Derive 1X2 probabilities from Poisson scorelines and evaluate chronologically.

Train through 2024/25, hold out all of 2025/26, and also check 2026/27 MD1-7.
No odds are model inputs.
"""

from pathlib import Path
from math import exp, factorial

import numpy as np
import pandas as pd
from scipy.optimize import minimize


ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "data/laliga/dataset_entrenamiento_1x2.csv"
PREDICTIONS = ROOT / "data/laliga/predicciones_scoreline_1x2_jornadas_1-7.csv"
HOLDOUT_PREDICTIONS = ROOT / "data/laliga/predicciones_scoreline_1x2_2025-26_holdout.csv"
REPORT = ROOT / "docs/evaluacion_scoreline_1x2_2025-26_holdout.md"
TRAIN_SEASONS = ["21-22", "22-23", "23-24", "24-25"]
HOLDOUT_SEASON = "25-26"
CURRENT_SEASON = "26-27 jornadas 1-7"
CLASSES = [0, 1, 2]  # empate, local, visitante
LABEL = {0: "X", 1: "1", 2: "2"}
TARGET = {"H": 1, "D": 0, "A": 2}
TEAM_ALIASES = {"Racing Santander": "Santander", "Deportivo": "La Coruna"}
MAX_GOALS = 10
# Selected by forward validation on 2023/24 and 2024/25, before the 2025/26 holdout.
RIDGE_ALPHA = 0.0001


def poisson_pmf(k: int, rate: float) -> float:
    return exp(-rate) * rate**k / factorial(k)


def score_grid(lambda_home: float, lambda_away: float) -> np.ndarray:
    home = np.array([poisson_pmf(i, lambda_home) for i in range(MAX_GOALS + 1)])
    away = np.array([poisson_pmf(i, lambda_away) for i in range(MAX_GOALS + 1)])
    return np.outer(home, away)


def to_team_events(matches: pd.DataFrame, season_index: int) -> pd.DataFrame:
    home = pd.DataFrame({
        "AttackTeam": matches["HomeTeam"].map(lambda x: TEAM_ALIASES.get(x, x)),
        "DefenceTeam": matches["AwayTeam"].map(lambda x: TEAM_ALIASES.get(x, x)),
        "SeasonIndex": season_index,
        "IsHome": 1,
        "Goals": matches["FTHG"].astype(int),
    })
    away = pd.DataFrame({
        "AttackTeam": matches["AwayTeam"].map(lambda x: TEAM_ALIASES.get(x, x)),
        "DefenceTeam": matches["HomeTeam"].map(lambda x: TEAM_ALIASES.get(x, x)),
        "SeasonIndex": season_index,
        "IsHome": 0,
        "Goals": matches["FTAG"].astype(int),
    })
    return pd.concat([home, away], ignore_index=True)


def feature_row(attack: str, defence: str, is_home: int, season_index: int = 5) -> dict:
    return {
        "AttackTeam": TEAM_ALIASES.get(attack, attack),
        "DefenceTeam": TEAM_ALIASES.get(defence, defence),
        "SeasonIndex": season_index,
        "IsHome": is_home,
    }


def probs_metrics(y: np.ndarray, p: np.ndarray) -> dict:
    return {
        "Acierto": np.mean(y == p.argmax(axis=1)),
        "LogLoss": -np.mean(np.log(np.clip(p[np.arange(len(y)), y], 1e-15, 1))),
        "Brier": np.mean(np.sum((p - np.eye(3)[y]) ** 2, axis=1)),
    }


def predict_matches(matches: pd.DataFrame, model: "RegularizedPoisson", season_index: int) -> tuple[pd.DataFrame, dict]:
    scorelines, probs, goals = [], [], []
    for match in matches.itertuples(index=False):
        home = TEAM_ALIASES.get(match.HomeTeam, match.HomeTeam)
        away = TEAM_ALIASES.get(match.AwayTeam, match.AwayTeam)
        home_x = pd.DataFrame([feature_row(home, away, 1, season_index)])
        away_x = pd.DataFrame([feature_row(away, home, 0, season_index)])
        lambda_home = float(model.predict(home_x)[0])
        lambda_away = float(model.predict(away_x)[0])
        grid = score_grid(lambda_home, lambda_away)
        grid /= grid.sum()
        probs.append([float(np.trace(grid)), float(np.tril(grid, -1).sum()), float(np.triu(grid, 1).sum())])
        modal = np.unravel_index(np.argmax(grid), grid.shape)
        scorelines.append(f"{modal[0]}-{modal[1]}")
        goals.append((lambda_home, lambda_away))

    model_p = np.asarray(probs)
    y = matches["FTR"].map(TARGET).astype(int).to_numpy()
    odds_market = matches[["AvgH", "AvgD", "AvgA"]].astype(float).to_numpy()
    implied = 1 / odds_market
    market_p = implied / implied.sum(axis=1, keepdims=True)
    market_p = market_p[:, [1, 0, 2]]
    out = matches[["Matchday", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "B365H", "B365D", "B365A"]].copy()
    out["Lambda_local"] = [g[0] for g in goals]
    out["Lambda_visitante"] = [g[1] for g in goals]
    out["Marcador_mas_probable"] = scorelines
    out["Prob_1"], out["Prob_X"], out["Prob_2"] = model_p[:, 1], model_p[:, 0], model_p[:, 2]
    out["Pick_1X2"] = [LABEL[i] for i in model_p.argmax(axis=1)]
    out["Prob_mercado_1"], out["Prob_mercado_X"], out["Prob_mercado_2"] = market_p[:, 1], market_p[:, 0], market_p[:, 2]
    out["Acierto_1X2"] = model_p.argmax(axis=1) == y

    def settlement(picks: np.ndarray) -> tuple[float, float]:
        odds = matches[["B365D", "B365H", "B365A"]].astype(float).to_numpy()
        selected = odds[np.arange(len(y)), picks]
        pnl = np.where(picks == y, selected - 1, -1.0)
        return float(pnl.sum()), float(pnl.mean() * 100)

    model_pick = model_p.argmax(axis=1)
    market_pick = market_p.argmax(axis=1)
    model_profit, model_roi = settlement(model_pick)
    market_profit, market_roi = settlement(market_pick)
    exact_hits = sum(score == f"{h}-{a}" for score, h, a in zip(scorelines, matches["FTHG"], matches["FTAG"]))
    stats = {
        "Poisson": probs_metrics(y, model_p),
        "Mercado": probs_metrics(y, market_p),
        "Marcadores_exactos_acertados": exact_hits,
        "Beneficio_modelo": model_profit,
        "ROI_modelo": model_roi,
        "Beneficio_mercado": market_profit,
        "ROI_mercado": market_roi,
    }
    return out, stats


class RegularizedPoisson:
    """Poisson log-link model fitted with SciPy, without scikit-learn DLLs."""

    def fit(self, events: pd.DataFrame) -> "RegularizedPoisson":
        self.teams = sorted(set(events["AttackTeam"]) | set(events["DefenceTeam"]))
        self.team_ix = {team: i for i, team in enumerate(self.teams)}
        self.attack_start = 1
        self.defence_start = self.attack_start + len(self.teams)
        self.season_ix = self.defence_start + len(self.teams)
        self.home_ix = self.season_ix + 1
        self.n_features = self.home_ix + 1
        x = self._design(events)
        y = events["Goals"].to_numpy(dtype=float)
        penalty = np.zeros(self.n_features)
        penalty[self.attack_start:self.defence_start] = RIDGE_ALPHA
        penalty[self.defence_start:self.season_ix] = RIDGE_ALPHA

        def objective(beta: np.ndarray) -> tuple[float, np.ndarray]:
            eta = np.clip(x @ beta, -15, 15)
            mu = np.exp(eta)
            value = np.mean(mu - y * eta) + 0.5 * np.sum(penalty * beta**2)
            gradient = x.T @ (mu - y) / len(y) + penalty * beta
            return float(value), gradient

        initial = np.zeros(self.n_features)
        initial[0] = np.log(max(y.mean(), 0.1))
        result = minimize(objective, initial, jac=True, method="L-BFGS-B",
                          options={"maxiter": 2000, "ftol": 1e-12, "gtol": 1e-8})
        if not result.success and np.max(np.abs(result.jac)) > 1e-5:
            raise RuntimeError(f"No convergió el modelo Poisson: {result.message}")
        self.coef_ = result.x
        self.optimization_message_ = result.message
        return self

    def _design(self, frame: pd.DataFrame) -> np.ndarray:
        x = np.zeros((len(frame), self.n_features), dtype=float)
        x[:, 0] = 1.0
        for row, (attack, defence) in enumerate(zip(frame["AttackTeam"], frame["DefenceTeam"])):
            if attack in self.team_ix:
                x[row, self.attack_start + self.team_ix[attack]] = 1.0
            if defence in self.team_ix:
                x[row, self.defence_start + self.team_ix[defence]] = 1.0
        x[:, self.season_ix] = frame["SeasonIndex"].to_numpy(dtype=float) / 4.0
        x[:, self.home_ix] = frame["IsHome"].to_numpy(dtype=float)
        return x

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        return np.exp(np.clip(self._design(frame) @ self.coef_, -15, 15))


def main() -> None:
    dataset = pd.read_csv(DATASET)
    history = dataset[dataset["Season"].isin(TRAIN_SEASONS)].copy()
    holdout = dataset[dataset["Season"] == HOLDOUT_SEASON].copy()
    current = dataset[dataset["Season"] == CURRENT_SEASON].copy()
    if history.empty or holdout.empty or current.empty:
        raise ValueError("Faltan datos de entrenamiento, temporada holdout o jornadas actuales.")

    season_ix = {season: i for i, season in enumerate(TRAIN_SEASONS)}
    events = pd.concat(
        [to_team_events(history[history["Season"] == season], i)
         for season, i in season_ix.items()],
        ignore_index=True,
    )
    model = RegularizedPoisson().fit(events)
    holdout_out, holdout_stats = predict_matches(holdout, model, season_index=4)
    current_out, current_stats = predict_matches(current, model, season_index=5)
    holdout_out.to_csv(HOLDOUT_PREDICTIONS, index=False, date_format="%Y-%m-%d")
    current_out.to_csv(PREDICTIONS, index=False, date_format="%Y-%m-%d")

    unknown_teams = sorted(
        {TEAM_ALIASES.get(t, t) for t in pd.concat([holdout["HomeTeam"], holdout["AwayTeam"]]).unique()}
        - set(model.teams)
    )

    def table_row(name: str, stats: dict) -> str:
        return (
            f"| {name} | {stats['Poisson']['Acierto']:.1%} | {stats['Poisson']['LogLoss']:.4f} "
            f"| {stats['Poisson']['Brier']:.4f} | {stats['Marcadores_exactos_acertados']}/{len(holdout) if name.startswith('2025') else len(current)} "
            f"| {stats['Beneficio_modelo']:+.2f} | {stats['ROI_modelo']:+.2f}% |"
        )

    report = f"""# Modelo Poisson de marcadores para 1-X-2

## Método

Entrenamiento: temporadas 2021/22–2024/25 ({len(history)} partidos, {len(events)} observaciones de goles de equipo). Se dejó fuera toda la 2025/26 para usarla como temporada de prueba. El parámetro de regularización (alpha={RIDGE_ALPHA}) se seleccionó con validación cronológica previa, usando 2023/24 y 2024/25, sin mirar 2025/26. El modelo estima ataque, defensa rival, ventaja local y tendencia de temporada. No usa cuotas como entradas. Equipos sin historial en Primera se estiman cerca de la media por regularización.

Para cada partido estima `λ_local` y `λ_visitante`; calcula la probabilidad de los marcadores 0–0 hasta 10–10 como producto de dos Poisson independientes y suma la matriz en las zonas de victoria local, empate y victoria visitante. La cola por encima de 10 goles se renormaliza. Las cuotas solo se usan después, para la comparación y la liquidación hipotética.

La evaluación principal es toda la temporada 2025/26 ({len(holdout)} partidos), que no interviene en el ajuste. Como comprobación secundaria se incluyen las jornadas 1–7 de 2026/27 ({len(current)} partidos), también fuera del entrenamiento. En 2025/26 no tenían historial en el entrenamiento los equipos: {', '.join(unknown_teams) if unknown_teams else 'ninguno'}.

## Temporada completa 2025/26 (prueba fuera de muestra)

| Sistema | Acierto 1-X-2 | Log loss | Brier | Marcador modal exacto | Beneficio flat Bet365 | ROI |
|---|---:|---:|---:|---:|---:|---:|
| Poisson | {holdout_stats['Poisson']['Acierto']:.1%} | {holdout_stats['Poisson']['LogLoss']:.4f} | {holdout_stats['Poisson']['Brier']:.4f} | {holdout_stats['Marcadores_exactos_acertados']}/{len(holdout)} | {holdout_stats['Beneficio_modelo']:+.2f} | {holdout_stats['ROI_modelo']:+.2f}% |
| Mercado sin margen | {holdout_stats['Mercado']['Acierto']:.1%} | {holdout_stats['Mercado']['LogLoss']:.4f} | {holdout_stats['Mercado']['Brier']:.4f} | — | {holdout_stats['Beneficio_mercado']:+.2f} | {holdout_stats['ROI_mercado']:+.2f}% |

## Jornadas 1–7 de 2026/27 (comprobación secundaria)

| Sistema | Acierto 1-X-2 | Log loss | Brier | Marcador modal exacto | Beneficio flat Bet365 | ROI |
|---|---:|---:|---:|---:|---:|---:|
| Poisson | {current_stats['Poisson']['Acierto']:.1%} | {current_stats['Poisson']['LogLoss']:.4f} | {current_stats['Poisson']['Brier']:.4f} | {current_stats['Marcadores_exactos_acertados']}/{len(current)} | {current_stats['Beneficio_modelo']:+.2f} | {current_stats['ROI_modelo']:+.2f}% |
| Mercado sin margen | {current_stats['Mercado']['Acierto']:.1%} | {current_stats['Mercado']['LogLoss']:.4f} | {current_stats['Mercado']['Brier']:.4f} | — | {current_stats['Beneficio_mercado']:+.2f} | {current_stats['ROI_mercado']:+.2f}% |

La simulación asigna una unidad a cada pick 1-X-2 más probable: acierto = cuota Bet365 menos uno; fallo = menos una unidad. El ROI es beneficio neto dividido por el total de apuestas. Es retrospectiva y no representa apuestas reales. El marcador exacto modal puede ser distinto del resultado 1-X-2 más probable, porque este último suma muchos marcadores.

Predicciones partido a partido de la prueba principal: `data/laliga/predicciones_scoreline_1x2_2025-26_holdout.csv`. Comprobación 2026/27: `data/laliga/predicciones_scoreline_1x2_jornadas_1-7.csv`.
"""
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(report, encoding="utf-8")
    print(f"Entrenamiento 2021/22–2024/25: {len(history)} partidos / {len(events)} observaciones de gol")
    print(f"Holdout 2025/26: {len(holdout)} partidos; métricas Poisson {holdout_stats['Poisson']}; mercado {holdout_stats['Mercado']}")
    print(f"Marcador exacto modal: {holdout_stats['Marcadores_exactos_acertados']}/{len(holdout)}")
    print(f"ROI holdout: Poisson {holdout_stats['ROI_modelo']:+.2f}% ({holdout_stats['Beneficio_modelo']:+.2f} u); mercado {holdout_stats['ROI_mercado']:+.2f}% ({holdout_stats['Beneficio_mercado']:+.2f} u)")
    print(f"Comprobación 2026/27: {len(current)} partidos; métricas Poisson {current_stats['Poisson']}; mercado {current_stats['Mercado']}")
    print(f"ROI 2026/27: Poisson {current_stats['ROI_modelo']:+.2f}%; mercado {current_stats['ROI_mercado']:+.2f}%")
    print(HOLDOUT_PREDICTIONS)
    print(PREDICTIONS)
    print(REPORT)


if __name__ == "__main__":
    main()
