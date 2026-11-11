"""Walk-forward goal-model evaluation for Spain SP1/SP2, compared on same matches."""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.optimize import minimize, minimize_scalar
from scipy.special import gammaln

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
OUT = DATA / "predicciones_poisson_sp1_sp2_walk_forward.csv"
REPORT = ROOT / "docs/laliga/evaluacion_poisson_sp1_sp2_walk_forward.md"
BASE_PRED = DATA / "predicciones_sp1_sp2_walk_forward.csv"
SEASONS = tuple(f"{year:02d}-{(year + 1) % 100:02d}" for year in range(8, 26))
ALPHAS = (1e-6, 1e-5, 1e-4, 1e-3, 1e-2)
DEFAULT_ALPHA = 1e-4
MAX_GOALS = 10
SIGNS = np.array(["1", "X", "2"])

sys.path.insert(0, str(ROOT / "src/laliga"))
import evaluar_historico_sp1_sp2 as source  # noqa: E402


class GoalPoisson:
    def __init__(self, alpha: float):
        self.alpha = alpha

    def fit(self, events: pd.DataFrame) -> "GoalPoisson":
        self.teams = sorted(set(events.attack) | set(events.defence))
        self.team_ix = {team: i for i, team in enumerate(self.teams)}
        self.defence_start = 1 + len(self.teams)
        self.season_ix = self.defence_start + len(self.teams)
        self.home_ix = self.season_ix + 1
        n_features = self.home_ix + 1
        x = self.design(events.attack, events.defence, events.season_index, events.home)
        y = events.goals.to_numpy(float)
        penalty = np.zeros(n_features)
        penalty[1:self.season_ix] = self.alpha

        def objective(beta: np.ndarray) -> tuple[float, np.ndarray]:
            eta = np.clip(x @ beta, -12, 12)
            mu = np.exp(eta)
            value = np.mean(mu - y * eta) + 0.5 * np.sum(penalty * beta**2)
            grad = x.T @ (mu - y) / len(y) + penalty * beta
            return float(value), grad

        start = np.zeros(n_features)
        start[0] = np.log(max(y.mean(), 0.1))
        result = minimize(objective, start, jac=True, method="L-BFGS-B",
                          options={"maxiter": 1200, "ftol": 1e-10, "gtol": 1e-7})
        if not result.success and np.max(np.abs(result.jac)) > 1e-4:
            raise RuntimeError(f"Poisson no convergió: {result.message}")
        self.coef_ = result.x
        return self

    def design(self, attack, defence, season_index, home) -> np.ndarray:
        attack, defence = list(attack), list(defence)
        season_index, home = np.asarray(season_index), np.asarray(home)
        x = np.zeros((len(attack), self.home_ix + 1))
        x[:, 0] = 1.0
        for i, (a, d) in enumerate(zip(attack, defence)):
            if a in self.team_ix:
                x[i, 1 + self.team_ix[a]] = 1.0
            if d in self.team_ix:
                x[i, self.defence_start + self.team_ix[d]] = 1.0
        # Ten-year scale makes the trend stable across the 18-season archive.
        x[:, self.season_ix] = season_index / 10.0
        x[:, self.home_ix] = home
        return x

    def predict_rate(self, attack, defence, season_index, home) -> np.ndarray:
        x = self.design(attack, defence, season_index, home)
        return np.exp(np.clip(x @ self.coef_, -12, 12))


def make_events(matches: pd.DataFrame, value: str = "goals") -> pd.DataFrame:
    """Create attack/defence rows, optionally using fractional xG as the target."""
    home_value = "home_goals" if value == "goals" else "home_xg"
    away_value = "away_goals" if value == "goals" else "away_xg"
    home = pd.DataFrame({"attack": matches.home_name_key, "defence": matches.away_name_key,
                         "season_index": matches.season_index, "home": 1.0,
                         "goals": matches[home_value]})
    away = pd.DataFrame({"attack": matches.away_name_key, "defence": matches.home_name_key,
                         "season_index": matches.season_index, "home": 0.0,
                         "goals": matches[away_value]})
    return pd.concat([home, away], ignore_index=True)


def safe_rho_bounds(home_rates: np.ndarray, away_rates: np.ndarray) -> tuple[float, float]:
    max_rate = max(float(np.max(home_rates)), float(np.max(away_rates)), 1e-6)
    max_product = max(float(np.max(home_rates * away_rates)), 1e-6)
    return max(-0.5, -0.99 / max_rate), min(0.5, 0.99 / max_product, 0.99)


def learn_rho(prior: list[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]) -> float:
    """Fit rho only on earlier walk-forward score forecasts and observed scores."""
    if not prior:
        return 0.0
    home_rates, away_rates, home_goals, away_goals = [np.concatenate([row[i] for row in prior]) for i in range(4)]
    lower, upper = safe_rho_bounds(home_rates, away_rates)
    if upper - lower < 1e-8:
        return 0.0
    def nll(rho: float) -> float:
        tau = np.ones(len(home_goals))
        h, a = home_goals, away_goals
        m = (h == 0) & (a == 0); tau[m] = 1 - home_rates[m] * away_rates[m] * rho
        m = (h == 0) & (a == 1); tau[m] = 1 + home_rates[m] * rho
        m = (h == 1) & (a == 0); tau[m] = 1 + away_rates[m] * rho
        m = (h == 1) & (a == 1); tau[m] = 1 - rho
        if np.any(tau <= 0):
            return float("inf")
        return float(-np.log(tau).mean())
    fitted = minimize_scalar(nll, bounds=(lower, upper), method="bounded",
                             options={"xatol": 1e-8, "maxiter": 500})
    return float(np.clip(fitted.x, lower, upper)) if fitted.success else 0.0


def poisson_grid(home_rate: float, away_rate: float, rho: float = 0.0) -> np.ndarray:
    goals = np.arange(MAX_GOALS + 1)
    def pmf(k: np.ndarray, rate: float) -> np.ndarray:
        return np.exp(-rate + k * np.log(max(rate, 1e-8)) - gammaln(k + 1))
    grid = np.outer(pmf(goals, home_rate), pmf(goals, away_rate))
    if rho:
        grid[0, 0] *= 1 - home_rate * away_rate * rho
        grid[0, 1] *= 1 + home_rate * rho
        grid[1, 0] *= 1 + away_rate * rho
        grid[1, 1] *= 1 - rho
    return grid / grid.sum()


def predict(model: GoalPoisson, fixtures: pd.DataFrame, season_index: int, rho: float = 0.0) -> pd.DataFrame:
    home_rates = model.predict_rate(fixtures.home_name_key, fixtures.away_name_key,
                                    np.full(len(fixtures), season_index), np.ones(len(fixtures)))
    away_rates = model.predict_rate(fixtures.away_name_key, fixtures.home_name_key,
                                    np.full(len(fixtures), season_index), np.zeros(len(fixtures)))
    lower, upper = safe_rho_bounds(home_rates, away_rates)
    rho = float(np.clip(rho, lower, upper))
    rows = []
    for hr, ar in zip(home_rates, away_rates):
        grid = poisson_grid(float(hr), float(ar), rho)
        rows.append([grid[np.tril_indices(MAX_GOALS + 1, -1)].sum(),
                     np.trace(grid), grid[np.triu_indices(MAX_GOALS + 1, 1)].sum(),
                     *np.unravel_index(np.argmax(grid), grid.shape)])
    out = fixtures.copy().reset_index(drop=True)
    values = np.asarray(rows)
    out[["p_1", "p_X", "p_2", "modal_home_goals", "modal_away_goals"]] = values
    out["pick"] = SIGNS[values[:, :3].argmax(axis=1)]
    out["lambda_home"] = home_rates
    out["lambda_away"] = away_rates
    out["alpha"] = model.alpha
    out["rho"] = rho
    return out


def metrics(y: np.ndarray, p: np.ndarray) -> dict:
    p = np.clip(p, 1e-12, 1.0)
    return {"matches": len(y), "accuracy": float((p.argmax(1) == y).mean()),
            "log_loss": float(-np.log(p[np.arange(len(y)), y]).mean()),
            "brier": float(np.square(p - np.eye(3)[y]).sum(1).mean()),
            "draw_recall": float((p.argmax(1)[y == 1] == 1).mean()),
            "draw_pick_rate": float((p.argmax(1) == 1).mean())}


def fit_select_alpha(train_matches: pd.DataFrame, validation_matches: pd.DataFrame | None,
                     division: str) -> float:
    if validation_matches is None or train_matches.season.nunique() < 1:
        return DEFAULT_ALPHA
    events = make_events(train_matches)
    y = validation_matches.target.to_numpy(int)
    x_candidates = []
    for alpha in ALPHAS:
        model = GoalPoisson(alpha).fit(events)
        predicted = predict(model, validation_matches, int(validation_matches.season_index.iloc[0]))
        p = predicted[["p_1", "p_X", "p_2"]].to_numpy()
        x_candidates.append((float(-np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1)).mean()), alpha))
    return min(x_candidates)[1]


def main() -> None:
    matches = source.load_spain()
    matches["season_index"] = matches.season.map({s: i for i, s in enumerate(SEASONS)})
    predictions = []
    prior_oos_by_division = {d: [] for d in ("SP1", "SP2")}
    for season_index, season in enumerate(SEASONS[1:], start=1):
        for division in ("SP1", "SP2"):
            div_matches = matches[matches.division.eq(division)]
            train = div_matches[div_matches.season_index.lt(season_index)]
            test = div_matches[div_matches.season_index.eq(season_index)]
            if train.empty or test.empty:
                continue
            # Tune only on the immediately preceding season, using even earlier data.
            validation_index = season_index - 1
            validation = train[train.season_index.eq(validation_index)]
            alpha_train = train[train.season_index.lt(validation_index)]
            alpha = fit_select_alpha(alpha_train, validation if not alpha_train.empty else None, division)
            model = GoalPoisson(alpha).fit(make_events(train))
            rho = learn_rho(prior_oos_by_division[division])
            plain = predict(model, test, season_index, rho=0.0)
            corrected = predict(model, test, season_index, rho=rho)
            keys = ["kickoff", "season", "season_index", "division",
                    "home_key", "away_key", "home_name_key", "away_name_key", "target",
                    "home_goals", "away_goals"]
            part = plain[keys + ["lambda_home", "lambda_away", "alpha"]].copy()
            for sign in SIGNS:
                part[f"p_{sign}_poisson"] = plain[f"p_{sign}"].to_numpy()
                part[f"p_{sign}_dc"] = corrected[f"p_{sign}"].to_numpy()
            part["pick_poisson"] = plain.pick.to_numpy()
            part["pick_dc"] = corrected.pick.to_numpy()
            part["rho"] = corrected.rho.to_numpy()
            predictions.append(part)
            prior_oos_by_division[division].append((
                plain.lambda_home.to_numpy(), plain.lambda_away.to_numpy(),
                test.home_goals.to_numpy(float), test.away_goals.to_numpy(float),
            ))
            print(f"  {division}: alpha={alpha:g}, rho aprendido previamente={rho:.4f}")
        print(f"{season}: backtest Poisson terminado")

    pred = pd.concat(predictions, ignore_index=True)
    pred.to_csv(OUT, index=False, date_format="%Y-%m-%d %H:%M:%S")
    base = pd.read_csv(BASE_PRED)
    keys = ["kickoff", "season", "division", "home_name_key", "away_name_key"]
    pred["kickoff"] = pd.to_datetime(pred.kickoff)
    base["kickoff"] = pd.to_datetime(base.kickoff)
    base_compare = base[keys + ["target", "p_1", "p_X", "p_2"]].rename(
        columns={"p_1": "p_1_base", "p_X": "p_X_base", "p_2": "p_2_base"})
    joined = pred.merge(base_compare, on=keys, suffixes=("_poisson", "_base"), validate="one_to_one")
    if not joined.target_poisson.equals(joined.target_base):
        raise ValueError("Los resultados reales difieren entre las dos evaluaciones enlazadas")
    metrics_rows = []
    models = (("Poisson goles independiente", ["p_1_poisson", "p_X_poisson", "p_2_poisson"]),
              ("Poisson Dixon-Coles", ["p_1_dc", "p_X_dc", "p_2_dc"]),
              ("Elo + forma/goles actual", ["p_1_base", "p_X_base", "p_2_base"]))
    for name, columns in models:
        for (season, division), group in joined.groupby(["season", "division"], sort=True):
            metrics_rows.append({"model": name, "season": season, "division": division,
                                 **metrics(group.target_poisson.to_numpy(int), group[columns].to_numpy(float))})
    seasonal = pd.DataFrame(metrics_rows)
    overall_rows = []
    for name, columns in models:
        overall_rows.append({"model": name, **metrics(joined.target_poisson.to_numpy(int), joined[columns].to_numpy(float))})
    overall = pd.DataFrame(overall_rows)
    by_div_rows = []
    for division, group in joined.groupby("division"):
        for name, columns in models:
            by_div_rows.append({"division": division, "model": name,
                                **metrics(group.target_poisson.to_numpy(int), group[columns].to_numpy(float))})
    by_div = pd.DataFrame(by_div_rows)

    lines = ["# Backtest walk-forward de goles: Primera y Segunda", "",
             f"Se evaluaron {len(joined):,} partidos de 2009/10–2025/26. Para cada temporada, los modelos de goles se ajustaron solo con temporadas anteriores y predijeron la temporada completa siguiente. Se ajustaron por separado para SP1 y SP2. La regularización se eligió, cuando había historial suficiente, validando únicamente en la última temporada previa; el modelo final se reentrenó con todo el historial disponible antes del test. No se usaron cuotas.", "",
             "Los modelos estiman ataque y defensa de cada equipo, ventaja local y una tendencia temporal. El Poisson independiente supone independencia entre goles; Dixon-Coles multiplica por un factor rho las probabilidades de 0-0, 0-1, 1-0 y 1-1. rho se aprende exclusivamente de predicciones de marcador fuera de muestra de temporadas anteriores de la misma división. Ambos generan marcadores 0–10 y suman las probabilidades de victoria local, empate y victoria visitante. La comparación usa exactamente los mismos partidos y resultados que el modelo Elo + forma/goles.", "",
             "## Resultado total fuera de muestra", "",
             "| Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall de X | Pronóstico X |", "|---|---:|---:|---:|---:|---:|---:|"]
    for r in overall.itertuples(index=False):
        lines.append(f"| {r.model} | {r.matches:,} | {r.accuracy:.2%} | {r.log_loss:.4f} | {r.brier:.4f} | {r.draw_recall:.2%} | {r.draw_pick_rate:.2%} |")
    lines += ["", "## Resultado por división", "",
              "| División | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall de X | Pronóstico X |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in by_div.itertuples(index=False):
        lines.append(f"| {r.division} | {r.model} | {r.matches:,} | {r.accuracy:.2%} | {r.log_loss:.4f} | {r.brier:.4f} | {r.draw_recall:.2%} | {r.draw_pick_rate:.2%} |")
    lines += ["", "## Métricas por temporada y división", "",
              "| Temporada | División | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall de X | Pronóstico X |", "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in seasonal.itertuples(index=False):
        lines.append(f"| {r.season} | {r.division} | {r.model} | {r.matches:,} | {r.accuracy:.2%} | {r.log_loss:.4f} | {r.brier:.4f} | {r.draw_recall:.2%} | {r.draw_pick_rate:.2%} |")
    lines += ["", f"Predicciones comparables partido a partido: `{OUT.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\nComparación total:\n", overall.to_string(index=False))
    print("\nComparación por división:\n", by_div.to_string(index=False))
    print(f"\nInforme: {REPORT}")


if __name__ == "__main__":
    main()
