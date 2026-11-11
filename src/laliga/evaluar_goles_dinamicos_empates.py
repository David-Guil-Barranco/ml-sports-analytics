"""Chronological test of an in-season, recency-weighted score model.

Unlike the existing Dixon-Coles goal model, this updates team home/away attack
and defence summaries after every completed match date. A matchday is forecast
before any result from that calendar date is applied.
"""
from __future__ import annotations

from itertools import product
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.special import gammaln

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
PRED_OUT = DATA / "predicciones_goles_dinamicos_empates.csv"
METRIC_OUT = DATA / "evaluacion_goles_dinamicos_empates.csv"
REPORT = ROOT / "docs/laliga/goles_dinamicos_empates.md"
BASELINE = DATA / "predicciones_detector_empates_walk_forward.csv"

sys.path.insert(0, str(ROOT / "src/laliga"))
import evaluar_historico_sp1_sp2 as source  # noqa: E402

TUNING_MAX = 6       # through 2014/15
VALIDATION_MIN = 7   # 2015/16–2020/21; choose hyperparameters here
VALIDATION_MAX = 12
HOLDOUT_MIN = 13     # 2021/22–2025/26; previously inspected diagnostic
HALF_LIVES = (180.0, 365.0, 730.0)
PRIOR_MATCHES = (4.0, 10.0, 20.0)
STRENGTH_EXPONENT = 0.70
MAX_GOALS = 10
SIGNS = ("1", "X", "2")


def poisson_probs(lam: float) -> np.ndarray:
    k = np.arange(MAX_GOALS + 1)
    logp = -lam + k * np.log(max(lam, 1e-8)) - gammaln(k + 1)
    p = np.exp(logp)
    return p / p.sum()


def outcome_probs(lam_home: float, lam_away: float) -> np.ndarray:
    ph, pa = poisson_probs(lam_home), poisson_probs(lam_away)
    grid = np.outer(ph, pa)
    # Outcome convention follows this project: 1=home win, X=draw, 2=away win.
    return np.array([grid[np.tril_indices(MAX_GOALS + 1, -1)].sum(),
                     np.trace(grid),
                     grid[np.triu_indices(MAX_GOALS + 1, 1)].sum()])


def decayed(state: dict, team: str, key: str, day: pd.Timestamp, half_life: float) -> tuple[float, float]:
    item = state.get((team, key))
    if item is None:
        return 0.0, 0.0
    total, count, last_day = item
    days = max(0.0, (day - last_day).total_seconds() / 86400.0)
    factor = 0.5 ** (days / half_life)
    return total * factor, count * factor


def forecast_stream(matches: pd.DataFrame, half_life: float, prior_matches: float) -> pd.DataFrame:
    output = []
    for division, div in matches.groupby("division", sort=False):
        div = div.sort_values(["kickoff", "home_name_key", "away_name_key"]).copy()
        state: dict[tuple[str, str], tuple[float, float, pd.Timestamp]] = {}
        cumulative_home = 0.0
        cumulative_away = 0.0
        cumulative_matches = 0
        for day, fixtures in div.groupby(div.kickoff.dt.normalize(), sort=True):
            league_home = (cumulative_home + prior_matches * 1.48) / (cumulative_matches + prior_matches)
            league_away = (cumulative_away + prior_matches * 1.18) / (cumulative_matches + prior_matches)
            daily = []
            for row in fixtures.itertuples(index=False):
                day = pd.Timestamp(day)
                h_for_sum, h_for_n = decayed(state, row.home_name_key, "home_for", day, half_life)
                h_against_sum, h_against_n = decayed(state, row.home_name_key, "home_against", day, half_life)
                a_for_sum, a_for_n = decayed(state, row.away_name_key, "away_for", day, half_life)
                a_against_sum, a_against_n = decayed(state, row.away_name_key, "away_against", day, half_life)
                h_attack = (h_for_sum + prior_matches * league_home) / (h_for_n + prior_matches) / league_home
                h_defence = (h_against_sum + prior_matches * league_away) / (h_against_n + prior_matches) / league_away
                a_attack = (a_for_sum + prior_matches * league_away) / (a_for_n + prior_matches) / league_away
                a_defence = (a_against_sum + prior_matches * league_home) / (a_against_n + prior_matches) / league_home
                lam_h = league_home * (max(h_attack, 0.05) * max(a_defence, 0.05)) ** STRENGTH_EXPONENT
                lam_a = league_away * (max(a_attack, 0.05) * max(h_defence, 0.05)) ** STRENGTH_EXPONENT
                lam_h, lam_a = float(np.clip(lam_h, 0.15, 4.5)), float(np.clip(lam_a, 0.15, 4.5))
                p = outcome_probs(lam_h, lam_a)
                daily.append({"kickoff": row.kickoff, "season": row.season, "season_index": row.season_index,
                              "division": division, "home_key": row.home_key, "away_key": row.away_key,
                              "home_name_key": row.home_name_key, "away_name_key": row.away_name_key,
                              "target": row.target, "lambda_home": lam_h, "lambda_away": lam_a,
                              "p_1_dynamic": p[0], "p_X_dynamic": p[1], "p_2_dynamic": p[2]})
            # Update only after all fixtures on the same date were predicted.
            output.extend(daily)
            for row in fixtures.itertuples(index=False):
                for key, goals in (("home_for", float(row.home_goals)),
                                   ("home_against", float(row.away_goals))):
                    total, count, last_day = state.get((row.home_name_key, key), (0.0, 0.0, pd.Timestamp(day)))
                    days = max(0.0, (pd.Timestamp(day) - last_day).total_seconds() / 86400.0)
                    factor = 0.5 ** (days / half_life)
                    state[(row.home_name_key, key)] = (total * factor + goals, count * factor + 1.0, pd.Timestamp(day))
                for key, goals in (("away_for", float(row.away_goals)),
                                   ("away_against", float(row.home_goals))):
                    total, count, last_day = state.get((row.away_name_key, key), (0.0, 0.0, pd.Timestamp(day)))
                    days = max(0.0, (pd.Timestamp(day) - last_day).total_seconds() / 86400.0)
                    factor = 0.5 ** (days / half_life)
                    state[(row.away_name_key, key)] = (total * factor + goals, count * factor + 1.0, pd.Timestamp(day))
                cumulative_home += float(row.home_goals)
                cumulative_away += float(row.away_goals)
                cumulative_matches += 1
    return pd.DataFrame(output)


def metrics(y: np.ndarray, p: np.ndarray) -> dict[str, float]:
    y = y.astype(int)
    p = np.clip(p, 1e-12, 1)
    pick = p.argmax(axis=1)
    draw = (y == 1)
    score = p[:, 1]
    order = np.argsort(-score, kind="stable")
    sorted_draw = draw[order]
    n20 = max(1, round(0.20 * len(y)))
    ap = (np.cumsum(sorted_draw) / np.arange(1, len(y)+1) * sorted_draw).sum() / max(draw.sum(), 1)
    return {
        "matches": len(y), "accuracy_1x2": float((pick == y).mean()),
        "log_loss_1x2": float(-np.log(p[np.arange(len(y)), y]).mean()),
        "brier_1x2": float(np.square(p - np.eye(3)[y]).sum(axis=1).mean()),
        "draw_rate": float(draw.mean()), "draw_probability_mean": float(score.mean()),
        "draw_pr_auc": float(ap),
        "draw_log_loss": float(-(draw*np.log(score)+(1-draw)*np.log(1-score)).mean()),
        "draw_brier": float(np.square(score-draw).mean()),
        "top20_precision": float(sorted_draw[:n20].mean()),
        "top20_recall": float(sorted_draw[:n20].sum()/max(draw.sum(),1)),
        "draw_pick_rate": float((pick == 1).mean()),
        "draw_pick_recall": float((pick[draw] == 1).mean()) if draw.any() else 0.0,
    }


def main() -> None:
    matches = source.load_spain()
    matches["kickoff"] = pd.to_datetime(matches.kickoff)
    matches["season_index"] = matches.season.map({s:i for i,s in enumerate(source.SEASONS)}).astype(int)
    matches = matches.sort_values(["kickoff", "division", "home_name_key", "away_name_key"]).reset_index(drop=True)
    baseline = pd.read_csv(BASELINE)
    baseline = baseline[["season", "division", "home_key", "away_key", "p_1_detector", "p_X_detector", "p_2_detector"]]
    baseline = baseline.rename(columns={"p_1_detector":"p_1_current", "p_X_detector":"p_X_current", "p_2_detector":"p_2_current"})

    predictions, metric_rows = [], []
    for half_life, prior_matches in product(HALF_LIVES, PRIOR_MATCHES):
        pred = forecast_stream(matches, half_life, prior_matches)
        pred["half_life_days"] = half_life
        pred["prior_matches"] = prior_matches
        predictions.append(pred)
        for period, mask in (("ajuste_2009_10_a_2014_15", pred.season_index.between(1,TUNING_MAX)),
                             ("validacion_2015_16_a_2020_21", pred.season_index.between(VALIDATION_MIN,VALIDATION_MAX)),
                             ("diagnostico_2021_22_a_2025_26", pred.season_index.ge(HOLDOUT_MIN))):
            g=pred.loc[mask]
            metric_rows.append({"period":period,"method":"Goles dinámicos", "half_life_days":half_life,
                                "prior_matches":prior_matches,**metrics(g.target.to_numpy(int),g[["p_1_dynamic","p_X_dynamic","p_2_dynamic"]].to_numpy(float))})
        print(f"Configuración terminada: vida media={half_life:.0f}d, prior={prior_matches:.0f}")
    all_pred = pd.concat(predictions, ignore_index=True)
    metric_df = pd.DataFrame(metric_rows)

    # Compare the incumbent detector on exactly the same fixtures/periods.
    ref = all_pred.drop_duplicates(["season","division","home_key","away_key"])[
        ["season","season_index","division","home_key","away_key","target"]].merge(
        baseline,on=["season","division","home_key","away_key"],validate="one_to_one")
    for period, mask in (("ajuste_2009_10_a_2014_15",ref.season_index.between(1,TUNING_MAX)),
                         ("validacion_2015_16_a_2020_21",ref.season_index.between(VALIDATION_MIN,VALIDATION_MAX)),
                         ("diagnostico_2021_22_a_2025_26",ref.season_index.ge(HOLDOUT_MIN))):
        g=ref.loc[mask]
        metric_df=pd.concat([metric_df,pd.DataFrame([{"period":period,"method":"Detector actual","half_life_days":np.nan,
            "prior_matches":np.nan,**metrics(g.target.to_numpy(int),g[["p_1_current","p_X_current","p_2_current"]].to_numpy(float))}])],ignore_index=True)

    validation=metric_df[metric_df.period.eq("validacion_2015_16_a_2020_21")]
    dyn=validation[validation.method.eq("Goles dinámicos")].sort_values(["top20_precision","draw_log_loss","log_loss_1x2"],ascending=[False,True,True])
    best=dyn.iloc[0]
    selected_pred=all_pred[(all_pred.half_life_days.eq(best.half_life_days))&(all_pred.prior_matches.eq(best.prior_matches))].copy()
    selected_pred=selected_pred.merge(baseline,on=["season","division","home_key","away_key"],validate="one_to_one")
    selected_pred.to_csv(PRED_OUT,index=False)
    metric_df.to_csv(METRIC_OUT,index=False)

    comparison=metric_df[((metric_df.period.eq("validacion_2015_16_a_2020_21"))|(metric_df.period.eq("diagnostico_2021_22_a_2025_26"))) &
                         ((metric_df.method.eq("Detector actual"))|(metric_df.method.eq("Goles dinámicos") & metric_df.half_life_days.eq(best.half_life_days) & metric_df.prior_matches.eq(best.prior_matches)))].copy()
    lines=["# Modelo de goles dinámico para detectar empates","",
           "Probé actualizar la fuerza atacante y defensiva local/visitante tras cada fecha, con ponderación temporal y regresión a la media. Todos los partidos de la misma fecha se pronostican antes de incorporar cualquiera de sus resultados. Las tasas generan una distribución Poisson de marcadores y de ella salen 1-X-2.","",
           "Probé 9 combinaciones predefinidas de vida media (180/365/730 días) y prior de fuerza (4/10/20 partidos). Seleccioné por precisión X en el 20% de mayor probabilidad, con log loss X y 1-X-2 como desempates, usando solo 2015/16–2020/21. 2021/22–2025/26 es diagnóstico retrospectivo porque ya fue inspeccionado antes.","",
           f"Configuración escogida: vida media **{best.half_life_days:.0f} días**, prior **{best.prior_matches:.0f} partidos**.","",
           "## Comparación del incumbente y candidato seleccionado","",
           "| Periodo | Modelo | Partidos | Precisión top 20% X | Recall top 20% X | PR-AUC X | Log loss X ↓ | Log loss 1-X-2 ↓ | Acierto 1-X-2 | Picks X |",
           "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in comparison.itertuples(index=False):
        lines.append(f"| {r.period} | {r.method} | {r.matches:,} | {r.top20_precision:.2%} | {r.top20_recall:.2%} | {r.draw_pr_auc:.4f} | {r.draw_log_loss:.4f} | {r.log_loss_1x2:.4f} | {r.accuracy_1x2:.2%} | {r.draw_pick_rate:.2%} |")
    lines += ["","## Resultado de la búsqueda","",
              "Se conservaron métricas de las nueve configuraciones para evitar ocultar la sensibilidad a vida media y prior. No debe interpretarse la configuración ganadora del periodo de validación como mejora confirmada hasta que sobreviva en un bloque futuro sin consultar.","",
              f"Métricas y configuración: `{METRIC_OUT.relative_to(ROOT)}`. Pronósticos del candidato: `{PRED_OUT.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True,exist_ok=True)
    REPORT.write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(f"Mejor configuración por validación: vida media {best.half_life_days:.0f}, prior {best.prior_matches:.0f}")
    print("Comparación seleccionada:\n",comparison[["period","method","matches","top20_precision","top20_recall","draw_pr_auc","draw_log_loss","log_loss_1x2","accuracy_1x2","draw_pick_rate"]].to_string(index=False))
    print(f"Informe: {REPORT}")


if __name__ == "__main__":
    main()
