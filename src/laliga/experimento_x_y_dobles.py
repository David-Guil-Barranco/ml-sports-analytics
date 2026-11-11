"""Compare draw forecasts and double-allocation rules out of sample.

All forecasts are generated walk-forward. The simple draw logistic is fitted
separately by division and season using only prior OOS matches. Double tests
use approximate reconstructed league rounds (10 SP1 / 11 SP2 matches), not
synthetic 14-match cards. This is a hit-gain diagnostic, not Quiniela ROI.
"""
from __future__ import annotations

from pathlib import Path
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
PRED = DATA / "predicciones_detector_empates_walk_forward.csv"
OUT_MODEL = DATA / "comparacion_modelos_empate.csv"
OUT_CAL = DATA / "calibracion_detector_x_division.csv"
OUT_DOUBLE = DATA / "hit_gain_dobles_jornadas_liga.csv"
OUT_RULE_DIFF = DATA / "comparacion_pareada_reglas_dobles.csv"
OUT_BIAS_SEASON = DATA / "sesgo_seleccion_dobles_por_temporada.csv"
OUT_BIAS_K = DATA / "sesgo_seleccion_dobles_por_k.csv"
OUT_ROUNDS = DATA / "cobertura_jornadas_reconstruidas.csv"
REPORT = ROOT / "docs/laliga/experimento_detector_y_dobles.md"
EXPOSED = {"21-22", "22-23", "23-24", "24-25", "25-26"}
DRAW_FEATURES = ["elo_abs", "goal_total"]
K_DOUBLES = (1, 2, 3)
X_NEAR_THRESHOLD = 0.06  # fixed from the existing development experiment

sys.path.insert(0, str(ROOT / "src/laliga"))
from evaluar_detector_empates import fit_logistic, predict_logistic  # noqa: E402


def ap_score(y: np.ndarray, p: np.ndarray) -> float:
    order = np.argsort(-p, kind="stable")
    ys = y[order]
    return float((np.cumsum(ys) / np.arange(1, len(ys)+1) * ys).sum() / max(ys.sum(), 1))


def ll_binary(y: np.ndarray, p: np.ndarray) -> float:
    p = np.clip(p, 1e-12, 1-1e-12)
    return float(-(y*np.log(p) + (1-y)*np.log(1-p)).mean())


def brier_binary(y: np.ndarray, p: np.ndarray) -> float:
    return float(np.square(y-p).mean())


def boot_season_metric(frame: pd.DataFrame, y_col: str, p_col: str,
                       reference_col: str | None = None, reps: int = 1200,
                       seed: int = 20261019) -> dict:
    seasons = frame.season.unique()
    if len(seasons) < 2:
        return {"delta_logloss_low": np.nan, "delta_logloss_high": np.nan,
                "delta_ap_low": np.nan, "delta_ap_high": np.nan,
                "delta_ap_gt0": np.nan}
    by_season = {s: g for s, g in frame.groupby("season", sort=False)}
    rng = np.random.default_rng(seed)
    deltas_ll, deltas_ap = [], []
    for _ in range(reps):
        draw = rng.choice(seasons, size=len(seasons), replace=True)
        sample = pd.concat([by_season[s] for s in draw], ignore_index=True)
        y = sample[y_col].to_numpy(int)
        p = sample[p_col].to_numpy(float)
        if reference_col:
            pr = sample[reference_col].to_numpy(float)
            deltas_ll.append(ll_binary(y, p)-ll_binary(y, pr))
            deltas_ap.append(ap_score(y, p)-ap_score(y, pr))
        else:
            deltas_ll.append(ll_binary(y, p)-ll_binary(y, np.full(len(y), y.mean())))
            deltas_ap.append(ap_score(y, p)-y.mean())
    return {
        "delta_logloss_low": float(np.quantile(deltas_ll, .025)),
        "delta_logloss_high": float(np.quantile(deltas_ll, .975)),
        "delta_ap_low": float(np.quantile(deltas_ap, .025)),
        "delta_ap_high": float(np.quantile(deltas_ap, .975)),
        "delta_ap_gt0": float(np.mean(np.asarray(deltas_ap) > 0)),
    }


def bootstrap_hit_gain_ci(frame: pd.DataFrame, reps: int = 1500,
                          seed: int = 20261019) -> tuple[float, float]:
    by_season = frame.groupby("season", sort=False).agg(
        hits=("hit_gain", "sum"), expected=("p_added", "sum"),
        n=("hit_gain", "size"))
    if len(by_season) < 2:
        return np.nan, np.nan
    hits, expected, n = (by_season[c].to_numpy(float) for c in ("hits", "expected", "n"))
    rng = np.random.default_rng(seed)
    ix = rng.integers(0, len(n), size=(reps, len(n)))
    diff = hits[ix].sum(1)/n[ix].sum(1) - expected[ix].sum(1)/n[ix].sum(1)
    return tuple(np.quantile(diff, [.025, .975]).tolist())


def bootstrap_round_diff_ci(rounds: pd.DataFrame, diff_col: str,
                            reps: int = 1500, seed: int = 20261019) -> tuple[float, float]:
    per_season = rounds.groupby("season", sort=False)[diff_col].agg(["sum", "count"])
    if len(per_season) < 2:
        return np.nan, np.nan
    value, count = per_season["sum"].to_numpy(float), per_season["count"].to_numpy(float)
    rng = np.random.default_rng(seed)
    ix = rng.integers(0, len(count), size=(reps, len(count)))
    sampled = value[ix].sum(1)/count[ix].sum(1)
    return tuple(np.quantile(sampled, [.025, .975]).tolist())


def add_sign_pair(row: np.ndarray, x_near: bool = False) -> tuple[int, int, float]:
    ranked = np.argsort(-row, kind="stable")
    best, second = int(ranked[0]), int(ranked[1])
    if x_near and best != 1 and second != 1 and row[1] >= row[second]-X_NEAR_THRESHOLD:
        second = 1
    return best, second, float(row[second])


def model_comparison(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    frame = frame.sort_values(["season_index", "kickoff", "division", "home_name_key"]).copy()
    frame["goal_total"] = frame.lambda_home + frame.lambda_away
    frame["is_draw"] = frame.target.eq(1).astype(int)
    frame["pX_minimal"] = np.nan

    # Strict expanding-window logistic per division on only the previous
    # seasons' OOS predictions. It sees |delta Elo| and expected total goals.
    for (division, season), test_idx in frame.groupby(["division", "season"]).groups.items():
        test = frame.loc[test_idx]
        train = frame[(frame.division == division) & (frame.season_index < test.season_index.iloc[0])]
        if len(train) < 250:
            frame.loc[test_idx, "pX_minimal"] = test.p_X.to_numpy()
            continue
        fit = fit_logistic(train[DRAW_FEATURES].to_numpy(float), train.is_draw.to_numpy(float))
        frame.loc[test_idx, "pX_minimal"] = predict_logistic(
            test[DRAW_FEATURES].to_numpy(float), fit)

    # Predictions for the first available season are intentionally excluded.
    frame = frame[frame.season_index > frame.season_index.min()].copy()
    rows = []
    detector_vs_minimal = []
    for division, group in frame.groupby("division", sort=True):
        for period, part in group.groupby("period", sort=True):
            direct_ci = boot_season_metric(
                part.assign(_y=part.is_draw.to_numpy(int)), "_y",
                "p_X_detector", "pX_minimal", seed=20261019+len(detector_vs_minimal))
            y_direct = part.is_draw.to_numpy(int)
            direct_delta_ll = ll_binary(y_direct, part.p_X_detector.to_numpy(float)) - ll_binary(
                y_direct, part.pX_minimal.to_numpy(float))
            direct_delta_ap = ap_score(y_direct, part.p_X_detector.to_numpy(float)) - ap_score(
                y_direct, part.pX_minimal.to_numpy(float))
            detector_vs_minimal.append({
                "division": division, "period": period, "n": len(part),
                "detector_minus_minimal_logloss": direct_delta_ll,
                "logloss_ci_low": direct_ci["delta_logloss_low"],
                "logloss_ci_high": direct_ci["delta_logloss_high"],
                "detector_minus_minimal_pr_auc": direct_delta_ap,
                "pr_auc_ci_low": direct_ci["delta_ap_low"],
                "pr_auc_ci_high": direct_ci["delta_ap_high"],
                "bootstrap_share_ap_detector_better": direct_ci["delta_ap_gt0"],
            })
            for model, col, ref in (
                ("P(X) Elo+forma", "p_X", None),
                ("Detector completo", "p_X_detector", "p_X"),
                ("Logística mínima Elo+goles", "pX_minimal", "p_X"),
            ):
                y, p = part.is_draw.to_numpy(int), part[col].to_numpy(float)
                refp = part[ref].to_numpy(float) if ref else p
                ci = (boot_season_metric(part.assign(_y=y), "_y", col, ref,
                                         seed=20261019+len(rows))
                      if ref else {"delta_logloss_low": np.nan, "delta_logloss_high": np.nan,
                                   "delta_ap_low": np.nan, "delta_ap_high": np.nan,
                                   "delta_ap_gt0": np.nan})
                rows.append({
                    "division": division, "period": period, "model": model, "n": len(part),
                    "draw_rate": y.mean(), "mean_pX": p.mean(), "logloss": ll_binary(y, p),
                    "brier": brier_binary(y, p), "pr_auc": ap_score(y, p),
                    "reference_logloss": ll_binary(y, refp),
                    "delta_logloss_vs_reference": ll_binary(y, p)-ll_binary(y, refp),
                    "delta_logloss_ci_low": ci["delta_logloss_low"],
                    "delta_logloss_ci_high": ci["delta_logloss_high"],
                    "delta_pr_auc_vs_reference": ap_score(y, p)-ap_score(y, refp),
                    "delta_pr_auc_ci_low": ci["delta_ap_low"],
                    "delta_pr_auc_ci_high": ci["delta_ap_high"],
                    "bootstrap_share_delta_ap_positive": ci["delta_ap_gt0"],
                    "exposed_recent_holdout": period != "hasta 20/21 (histórico)",
                })
    metrics = pd.DataFrame(rows)
    direct = pd.DataFrame(detector_vs_minimal)

    cal_rows = []
    for division, group in frame.groupby("division", sort=True):
        for model, col in (("P(X) Elo+forma", "p_X"),
                           ("Detector completo", "p_X_detector"),
                           ("Logística mínima Elo+goles", "pX_minimal")):
            g = group.copy()
            try:
                g["bin"] = pd.qcut(g[col], 5, duplicates="drop")
            except ValueError:
                g["bin"] = pd.cut(g[col], 5, duplicates="drop")
            for interval, part in g.groupby("bin", observed=False, sort=True):
                if part.empty:
                    continue
                cal_rows.append({
                    "division": division, "model": model, "bin": str(interval), "n": len(part),
                    "mean_pX": part[col].mean(), "draw_rate": part.is_draw.mean(),
                    "calibration_error": part.is_draw.mean()-part[col].mean(),
                })
    return metrics, pd.DataFrame(cal_rows), direct


def double_experiment(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    frame = frame.copy()
    # Reconstruct approximate league rounds from each team's chronological
    # appearance count. Postponed fixtures can make this estimate ambiguous;
    # we keep only complete groups with every team appearing exactly once.
    frame["round_est"] = -1
    for (_, _), idx in frame.groupby(["season", "division"], sort=False).groups.items():
        games = frame.loc[idx].sort_values("kickoff", kind="stable")
        appearances: dict[str, int] = defaultdict(int)
        for row_idx, match in games.iterrows():
            home_n = appearances[match.home_name_key]
            away_n = appearances[match.away_name_key]
            inferred = int(np.floor((home_n + away_n) / 2.0 + 0.5)) + 1
            frame.at[row_idx, "round_est"] = inferred
            appearances[match.home_name_key] += 1
            appearances[match.away_name_key] += 1
    season_sizes = frame.groupby(["division", "season", "season_index"]).size().reset_index(name="matches_in_season")
    season_sizes = season_sizes.sort_values(["division", "season_index"])
    season_sizes["train_matches_before_season"] = season_sizes.groupby("division").matches_in_season.cumsum() - season_sizes.matches_in_season
    train_lookup = {(r.division, r.season): int(r.train_matches_before_season) for r in season_sizes.itertuples()}
    # Do not score the first season: it has no prior OOS season to seed the
    # walk-forward model. Keep its matches only as historical context above.
    first_index = frame.season_index.min()
    frame = frame[frame.season_index > first_index].copy()
    frame["period"] = np.where(frame.season.isin(EXPOSED),
                               "21/22–25/26 (holdout ya examinado)",
                               "hasta 20/21 (histórico)")
    # A complete league round has 10 SP1 or 11 SP2 fixtures, each team once.
    expected_games = {"SP1": 10, "SP2": 11}
    rows = []
    round_counts = []
    for (season, division, round_est), games in frame.groupby(
            ["season", "division", "round_est"], sort=True):
        n_expected = expected_games.get(division)
        if len(games) != n_expected or games.home_name_key.nunique() != n_expected or \
                games.away_name_key.nunique() != n_expected or \
                games[["home_name_key", "away_name_key"]].stack().nunique() != 2*n_expected:
            continue
        round_counts.append({"season": season, "division": division, "round_est": int(round_est), "matches": len(games)})
        games = games.sort_values("kickoff", kind="stable").reset_index(drop=True)
        probs = games[["p_1", "p_X", "p_2"]].to_numpy(float)
        actual = games.target.to_numpy(int)
        p_sorted = np.sort(probs, axis=1)
        runner = p_sorted[:, -2]
        margin = p_sorted[:, -1]-p_sorted[:, -2]
        rules = {
            "A top-k por P2": np.argsort(-runner, kind="stable"),
            "B P2 + X cerca (6 pp)": np.argsort(-runner, kind="stable"),
            "C top-k por menor margen": np.argsort(margin, kind="stable"),
        }
        for k in K_DOUBLES:
            for rule, order in rules.items():
                chosen = order[:k]
                for idx in chosen:
                    _, add, p_add = add_sign_pair(probs[idx], x_near=rule.startswith("B"))
                    rows.append({
                        "season": season, "division": division, "round_est": round_est,
                        "train_matches_before_season": train_lookup.get((division, season), 0),
                        "period": games.period.iloc[0], "n_games_in_window": len(games),
                        "k_doubles": k, "rule": rule, "p_added": p_add,
                        "hit_gain": int(actual[idx] == add),
                        "selected_probability_X": probs[idx, 1],
                        "selected_margin_top2": margin[idx],
                        "selected_actual": actual[idx], "added_sign": add,
                    })
    detail = pd.DataFrame(rows)
    if detail.empty:
        raise ValueError("No se reconstruyeron jornadas completas de liga.")
    summaries = []
    for (division, period, k, rule), g in detail.groupby(
            ["division", "period", "k_doubles", "rule"], sort=True):
        lo, hi = bootstrap_hit_gain_ci(g, seed=20261019+len(summaries))
        # Bootstrap the season-clustered observed gain minus predicted p2.
        summaries.append({
            "division": division, "period": period, "k_doubles": k, "rule": rule,
            "complete_rounds_approx": g[["season", "round_est"]].drop_duplicates().shape[0],
            "doubles": len(g), "mean_expected_gain": g.p_added.mean(),
            "observed_hit_gain_per_double": g.hit_gain.mean(),
            "observed_minus_expected_pp": 100*(g.hit_gain.mean()-g.p_added.mean()),
            "observed_minus_expected_ci_low_pp": 100*lo,
            "observed_minus_expected_ci_high_pp": 100*hi,
        })
    # Paired, same-window comparison of the alternatives with rule A.
    round_means = detail.groupby(
        ["season", "division", "period", "round_est", "k_doubles", "rule"],
        as_index=False, sort=True).agg(
            observed_gain=("hit_gain", "mean"), expected_gain=("p_added", "mean"))
    paired_rows = []
    for (division, period, k), g in round_means.groupby(
            ["division", "period", "k_doubles"], sort=True):
        obs_pivot = g.pivot(index=["season", "round_est"], columns="rule",
                            values="observed_gain")
        exp_pivot = g.pivot(index=["season", "round_est"], columns="rule",
                            values="expected_gain")
        for alternative in ("B P2 + X cerca (6 pp)", "C top-k por menor margen"):
            valid = obs_pivot[[alternative, "A top-k por P2"]].dropna().index
            delta_observed = (obs_pivot.loc[valid, alternative]
                              - obs_pivot.loc[valid, "A top-k por P2"]).to_numpy(float)
            delta_expected = (exp_pivot.loc[valid, alternative]
                              - exp_pivot.loc[valid, "A top-k por P2"]).to_numpy(float)
            part = pd.DataFrame({
                "season": valid.get_level_values("season").to_numpy(),
                "delta_observed": delta_observed,
            })
            lo, hi = bootstrap_round_diff_ci(part, "delta_observed",
                                             seed=20261019+len(paired_rows))
            paired_rows.append({
                "division": division, "period": period, "k_doubles": k,
                "comparison": f"{alternative} − A top-k por P2",
                "paired_windows": len(part),
                "delta_expected_gain_pp": 100*delta_expected.mean(),
                "delta_observed_gain_pp": 100*part.delta_observed.mean(),
                "delta_observed_ci_low_pp": 100*lo, "delta_observed_ci_high_pp": 100*hi,
            })
    season_detail = detail[detail.rule.eq("A top-k por P2")].groupby(
        ["division", "period", "season", "k_doubles", "train_matches_before_season"],
        as_index=False).agg(doubles=("hit_gain", "size"), expected=("p_added", "mean"), observed=("hit_gain", "mean"))
    season_detail["residual_pp"] = 100*(season_detail.observed-season_detail.expected)
    gap_rows = []
    for division, g in season_detail.groupby("division", sort=True):
        piv = g.pivot(index="season", columns="k_doubles", values="residual_pp").dropna(subset=[1, 3])
        if len(piv) >= 2:
            diffs = (piv[1]-piv[3]).to_numpy(float)
            rng = np.random.default_rng(20261019 + len(gap_rows))
            ix = rng.integers(0, len(diffs), size=(4000, len(diffs)))
            boot = diffs[ix].mean(axis=1)
            lo, hi = np.quantile(boot, [.025, .975])
            delta = float(diffs.mean())
        else:
            lo = hi = delta = np.nan
        for k, part in g.groupby("k_doubles", sort=True):
            gap_rows.append({"division": division, "k_doubles": int(k), "seasons": part.season.nunique(),
                "mean_residual_pp": part.residual_pp.mean(), "median_residual_pp": part.residual_pp.median(),
                "spearman_residual_vs_train_matches": part.residual_pp.corr(part.train_matches_before_season, method="spearman"),
                "k1_minus_k3_residual_pp": delta if k == 1 else np.nan,
                "k1_minus_k3_ci_low_pp": float(lo) if k == 1 else np.nan,
                "k1_minus_k3_ci_high_pp": float(hi) if k == 1 else np.nan})
    coverage = pd.DataFrame(round_counts).merge(season_sizes[["season", "division", "matches_in_season"]], on=["season", "division"], how="left")
    coverage = coverage.groupby(["season", "division", "matches_in_season"], as_index=False).agg(
        reconstructed_complete_rounds=("round_est", "nunique"), reconstructed_matches=("matches", "sum"))
    coverage["season_match_coverage"] = coverage.reconstructed_matches/coverage.matches_in_season
    return pd.DataFrame(summaries), pd.DataFrame(paired_rows), season_detail, pd.DataFrame(gap_rows), coverage


def main() -> None:
    frame = pd.read_csv(PRED, low_memory=False)
    frame["kickoff"] = pd.to_datetime(frame.kickoff, errors="coerce")
    if frame.kickoff.isna().any():
        raise ValueError("Hay fechas kickoff inválidas.")
    frame["goal_total"] = frame.lambda_home + frame.lambda_away
    frame["period"] = np.where(frame.season.isin(EXPOSED),
                               "21/22–25/26 (holdout ya examinado)",
                               "hasta 20/21 (histórico)")
    models, calibration, direct = model_comparison(frame)
    # First season seeds the minimal logistic but has no earlier data for an
    # OOS score, so omit it only from the double-allocation evaluation.
    doubles, paired, bias_season, bias_k, round_coverage = double_experiment(frame.copy())
    models.to_csv(OUT_MODEL, index=False)
    calibration.to_csv(OUT_CAL, index=False)
    direct.to_csv(DATA / "comparacion_detector_vs_logistica_minima.csv", index=False)
    doubles.to_csv(OUT_DOUBLE, index=False)
    paired.to_csv(OUT_RULE_DIFF, index=False)
    bias_season.to_csv(OUT_BIAS_SEASON, index=False)
    bias_k.to_csv(OUT_BIAS_K, index=False)
    round_coverage.to_csv(OUT_ROUNDS, index=False)

    lines = [
        "# Detector de empates y ganancia real de dobles",
        "",
        "Se comparan, en predicción walk-forward, el P(X) del modelo 1-X-2, el detector completo ya implementado y una logística mínima entrenada por división y temporada con solo diferencia absoluta de Elo y goles esperados. La logística usa exclusivamente partidos de temporadas anteriores. No hay cuotas como entrada.",
        "",
        "Los intervalos se calculan remuestreando temporadas completas. Las jornadas se reconstruyen aproximadamente por el número cronológico de apariciones de cada equipo; se conservan grupos completos con 10 partidos SP1 u 11 SP2 y cada equipo una sola vez. No son identificadores oficiales y los aplazamientos pueden desplazar partidos. Se mide el acierto adicional por doble frente a la sencilla principal; no se calcula 13+ porque estas jornadas contienen 10 u 11 partidos, no 14 signos.",
        "",
        "**Cautela:** el bloque 2021/22–2025/26 ya se usó en trabajos anteriores y no constituye test virgen. Úsese como comparación histórica; la confirmación definitiva requiere jornadas futuras congeladas de antemano.",
        "",
        "## Comparación predictiva por división",
        "",
        "Delta de log loss negativo favorece al modelo de la fila frente a su referencia (P(X) actual para los modelos alternativos). Los intervalos de delta y de AP son bootstrap por temporada.",
        "",
        "| División | Periodo | Modelo | N | X real | media P(X) | Log loss | Brier | PR-AUC | Δ log loss vs P(X) | IC95% | Δ PR-AUC vs P(X) | IC95% | P(Δ AP>0) bootstrap |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in models.itertuples(index=False):
        llci = "—" if pd.isna(r.delta_logloss_ci_low) else f"{r.delta_logloss_ci_low:+.4f}–{r.delta_logloss_ci_high:+.4f}"
        apci = "—" if pd.isna(r.delta_pr_auc_ci_low) else f"{r.delta_pr_auc_ci_low:+.3f}–{r.delta_pr_auc_ci_high:+.3f}"
        ppositive = f"{r.bootstrap_share_delta_ap_positive:.1%}" if pd.notna(r.bootstrap_share_delta_ap_positive) else "—"
        lines.append(f"| {r.division} | {r.period} | {r.model} | {r.n:,} | {r.draw_rate:.2%} | {r.mean_pX:.2%} | {r.logloss:.4f} | {r.brier:.4f} | {r.pr_auc:.3f} | {r.delta_logloss_vs_reference:+.4f} | {llci} | {r.delta_pr_auc_vs_reference:+.3f} | {apci} | {ppositive} |")
    lines += ["", "## Detector completo frente a logística mínima", "",
              "Delta negativo de log loss favorece al detector. Bootstrap emparejado por temporada.",
              "", "| División | Periodo | N | Δ log loss detector−mínimo (IC95%) | Δ PR-AUC detector−mínimo (IC95%) | P(Δ AP>0) |",
              "|---|---|---:|---:|---:|---:|"]
    for r in direct.itertuples(index=False):
        lines.append(f"| {r.division} | {r.period} | {r.n:,} | {r.detector_minus_minimal_logloss:+.4f} ({r.logloss_ci_low:+.4f}–{r.logloss_ci_high:+.4f}) | {r.detector_minus_minimal_pr_auc:+.3f} ({r.pr_auc_ci_low:+.3f}–{r.pr_auc_ci_high:+.3f}) | {r.bootstrap_share_ap_detector_better:.1%} |")
    lines += ["", "## Calibración por tramos de P(X)", "",
              "| División | Modelo | Tramo cuantílico | N | media P(X) | X real | Error real−predicho |",
              "|---|---|---|---:|---:|---:|---:|"]
    for r in calibration.itertuples(index=False):
        lines.append(f"| {r.division} | {r.model} | {r.bin} | {r.n:,} | {r.mean_pX:.2%} | {r.draw_rate:.2%} | {r.calibration_error:+.2%} |")
    lines += ["", "## Aciertos adicionales por doble en jornadas reconstruidas", "",
              "Cada estrategia coloca el mismo k dobles por ventana. A y C cubren los dos signos con mayor probabilidad; B parte de A y sustituye el segundo signo por X si X queda a ≤6 puntos porcentuales. Ganancia observada = frecuencia con la que el signo añadido fue el resultado real; ganancia esperada = su probabilidad prevista.", "",
              "| División | Periodo | Dobles/jornada | Regla | Jornadas aprox. | Dobles | Esperada | Real | Real−esperada (pp, IC95% por temporada) |",
              "|---|---|---:|---|---:|---:|---:|---:|---:|"]
    for r in doubles.itertuples(index=False):
        ci = "—" if pd.isna(r.observed_minus_expected_ci_low_pp) else f"{r.observed_minus_expected_ci_low_pp:+.2f}–{r.observed_minus_expected_ci_high_pp:+.2f}"
        lines.append(f"| {r.division} | {r.period} | {r.k_doubles} | {r.rule} | {r.complete_rounds_approx} | {r.doubles:,} | {r.mean_expected_gain:.2%} | {r.observed_hit_gain_per_double:.2%} | {r.observed_minus_expected_pp:+.2f} ({ci}) |")
    lines += ["", "### Diferencia pareada respecto a top-k por P2", "",
              "Se comparan reglas sobre las mismas ventanas, con el mismo número de dobles. Un valor positivo favorece la alternativa en aciertos adicionales por doble.",
              "", "| División | Periodo | Dobles/jornada | Comparación | Ventanas emparejadas | Δ esperado (pp) | Δ observado (pp, IC95% por temporada) |",
              "|---|---|---:|---|---:|---:|---:|"]
    for r in paired.itertuples(index=False):
        ci = "—" if pd.isna(r.delta_observed_ci_low_pp) else f"{r.delta_observed_ci_low_pp:+.2f}–{r.delta_observed_ci_high_pp:+.2f}"
        lines.append(f"| {r.division} | {r.period} | {r.k_doubles} | {r.comparison} | {r.paired_windows} | {r.delta_expected_gain_pp:+.2f} | {r.delta_observed_gain_pp:+.2f} ({ci}) |")
    lines += ["", "## Sesgo de selección: k y tamaño del entrenamiento", "",
              "Residual = acierto real del segundo signo menos su probabilidad prevista; valores negativos indican sobreestimación. k=1−k=3 es una comparación emparejada por temporada; el IC remuestrea temporadas. Spearman contra partidos previos es descriptivo, con pocas temporadas independientes.", "",
              "| División | k | Temporadas | Residual medio (pp) | Mediana (pp) | Spearman vs partidos previos | k1−k3 (IC95%, en k=1) |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for r in bias_k.itertuples(index=False):
        gap = f"{r.k1_minus_k3_residual_pp:+.2f} ({r.k1_minus_k3_ci_low_pp:+.2f}–{r.k1_minus_k3_ci_high_pp:+.2f})" if pd.notna(r.k1_minus_k3_residual_pp) else "—"
        rho = f"{r.spearman_residual_vs_train_matches:+.2f}" if pd.notna(r.spearman_residual_vs_train_matches) else "—"
        lines.append(f"| {r.division} | {r.k_doubles} | {r.seasons} | {r.mean_residual_pp:+.2f} | {r.median_residual_pp:+.2f} | {rho} | {gap} |")
    lines += ["", "## Cobertura de jornadas reconstruidas", "",
              "| Temporada | División | Partidos disponibles | Jornadas aprox. completas | Partidos cubiertos | Cobertura |",
              "|---|---|---:|---:|---:|---:|"]
    for r in round_coverage.itertuples(index=False):
        lines.append(f"| {r.season} | {r.division} | {r.matches_in_season:,} | {r.reconstructed_complete_rounds} | {r.reconstructed_matches:,} | {r.season_match_coverage:.1%} |")
    lines += ["", "## Lectura", "",
              "El top-k por segunda probabilidad mide directamente la cantidad esperada de aciertos añadidos. El margen pequeño es otra regla para localizar partidos disputados, pero no necesariamente maximiza la probabilidad del signo que se añade. La regla que fuerza X debe juzgarse por la ganancia observada frente a su P añadida y por las diferencias emparejadas de jornada; no basta con que marque más empates.",
              "",
              "La decisión siguiente depende de estos resultados: si el detector completo no mejora log loss/Brier frente a P(X) base ni a la logística mínima, se simplifica el predictor de empates; si A, B o C no mejora la ganancia adicional por doble de forma estable entre temporadas, se conserva A/top-k por P2 como regla simple.",
              "",
              f"Datos: `{OUT_MODEL.relative_to(ROOT)}`, `{OUT_CAL.relative_to(ROOT)}`, `data/laliga/comparacion_detector_vs_logistica_minima.csv`, `{OUT_DOUBLE.relative_to(ROOT)}`, `{OUT_RULE_DIFF.relative_to(ROOT)}`, `{OUT_BIAS_SEASON.relative_to(ROOT)}`, `{OUT_BIAS_K.relative_to(ROOT)}`, `{OUT_ROUNDS.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines)+"\n", encoding="utf-8")
    print("Comparación detector/logística por división y periodo:")
    print(models[["division", "period", "model", "n", "logloss", "pr_auc",
                  "delta_logloss_vs_reference", "delta_pr_auc_vs_reference",
                  "delta_logloss_ci_low", "delta_logloss_ci_high"]].to_string(index=False))
    print("\nGanancia por doble en jornadas reconstruidas:")
    print(doubles[["division", "period", "k_doubles", "rule", "doubles",
                   "mean_expected_gain", "observed_hit_gain_per_double",
                   "observed_minus_expected_pp", "observed_minus_expected_ci_low_pp",
                   "observed_minus_expected_ci_high_pp"]].to_string(index=False))
    print(f"\nInforme: {REPORT}")


if __name__ == "__main__":
    main()
