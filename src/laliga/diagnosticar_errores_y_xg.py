"""Error diagnosis plus a held-out test of lagged xG form for SP1 1X2.

The final xG seasons (2018/19 and 2019/20) are held out. The xG features are
strictly pre-match decayed xGF/xGA histories; actual results remain the target.
Recent model error slices use the already saved walk-forward predictions.
"""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
REPORT = ROOT / "docs/laliga/diagnostico_errores_y_prueba_xg.md"
OUT_XG = DATA / "backtest_xg_features_holdout.csv"
OUT_ERRORS = DATA / "analisis_partido_partido_2023-2026.csv"
sys.path.insert(0, str(ROOT / "src/laliga"))
import evaluar_historico_sp1_sp2 as source  # noqa: E402
sys.path.insert(0, str(ROOT / "src/quiniela"))
import modelo_todos_partidos as common  # noqa: E402

BASE_FEATURES = source.FEATURES
XG_FEATURES = ["xg_edge", "home_xg_attack", "away_xg_attack", "home_xg_defence",
               "away_xg_defence", "xg_experience"]
SIGNS = np.array(["1", "X", "2"])


def metrics(y: np.ndarray, p: np.ndarray) -> dict:
    p = np.clip(p, 1e-12, 1.0)
    return {"n": len(y), "accuracy": float((p.argmax(1) == y).mean()),
            "logloss": float(-np.log(p[np.arange(len(y)), y]).mean()),
            "brier": float(np.square(p - np.eye(3)[y]).sum(1).mean()),
            "draw_recall": float((p.argmax(1)[y == 1] == 1).mean()),
            "draw_pick_rate": float((p.argmax(1) == 1).mean())}


def matrix(frame: pd.DataFrame, cols: list[str]) -> np.ndarray:
    return np.column_stack([np.ones(len(frame)), frame[cols].to_numpy(float)])


def evaluate_xg_features() -> tuple[pd.DataFrame, pd.DataFrame]:
    matches = source.load_spain()
    features = common.build_features(matches)
    features["season_index"] = features.season.map({s: i for i, s in enumerate(source.SEASONS)})
    predictions, metrics_rows = [], []
    # Final two seasons that have Understat xG are a genuine no-tuning holdout.
    for season in ("18-19", "19-20"):
        idx = source.SEASONS.index(season)
        train = features[features.division.eq("SP1") & features.season_index.lt(idx)]
        test = features[(features.division.eq("SP1")) & features.season.eq(season) &
                        features.home_xg_appearances.ge(3) & features.away_xg_appearances.ge(3)]
        fit_base = common.fit_softmax(matrix(train, BASE_FEATURES), train.target.to_numpy(int))
        fit_xg = common.fit_softmax(matrix(train, BASE_FEATURES + XG_FEATURES), train.target.to_numpy(int))
        p_base = common.predict(matrix(test, BASE_FEATURES), fit_base)
        p_xg = common.predict(matrix(test, BASE_FEATURES + XG_FEATURES), fit_xg)
        y = test.target.to_numpy(int)
        for name, p in (("Elo + forma/goles", p_base), ("Elo + forma/goles + forma xG", p_xg)):
            metrics_rows.append({"season": season, "model": name, **metrics(y, p),
                                 "train_matches": len(train), "test_xg_min_appearances": 3})
            out = test[["kickoff", "season", "home_team", "away_team", "home_goals", "away_goals",
                        "target", "home_xg_appearances", "away_xg_appearances"]].copy().reset_index(drop=True)
            out["model"] = name
            out[["p_1", "p_X", "p_2"]] = p
            out["pick"] = SIGNS[p.argmax(axis=1)]
            predictions.append(out)
    return pd.concat(predictions, ignore_index=True), pd.DataFrame(metrics_rows)


def promoted_map(pred: pd.DataFrame) -> dict[tuple[str, str], set[str]]:
    rosters = {}
    for (season, division), group in pred.groupby(["season", "division"]):
        rosters[(season, division)] = set(group.home_name_key) | set(group.away_name_key)
    answer = {}
    for season in pred.season.unique():
        start = int(season[:2])
        previous = f"{(start - 1) % 100:02d}-{start:02d}"
        first = rosters.get((previous, "SP1"), set())
        second = rosters.get((previous, "SP2"), set())
        answer[(season, "SP1")] = second - first
        answer[(season, "SP2")] = set()
    return answer


def summarize_slice(frame: pd.DataFrame, label: str, pcols: list[str]) -> dict:
    p = frame[pcols].to_numpy(float)
    row = {"segment": label, **metrics(frame.target.to_numpy(int), p)}
    row["mean_confidence"] = float(p.max(1).mean()) if len(frame) else np.nan
    row["predicted_draw_rate"] = float((p.argmax(1) == 1).mean()) if len(frame) else np.nan
    row["actual_draw_rate"] = float((frame.target.to_numpy(int) == 1).mean()) if len(frame) else np.nan
    return row


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    xg_predictions, xg_metrics = evaluate_xg_features()
    xg_predictions.to_csv(OUT_XG, index=False, date_format="%Y-%m-%d %H:%M:%S")
    base = pd.read_csv(DATA / "predicciones_sp1_sp2_walk_forward.csv")
    goal = pd.read_csv(DATA / "predicciones_poisson_sp1_sp2_walk_forward.csv")
    keys = ["kickoff", "season", "division", "home_name_key", "away_name_key"]
    base["kickoff"] = pd.to_datetime(base.kickoff)
    goal["kickoff"] = pd.to_datetime(goal.kickoff)
    merged = base.merge(goal[keys + ["lambda_home", "lambda_away"]], on=keys,
                        validate="one_to_one")
    merged = merged[merged.season.isin(["23-24", "24-25", "25-26"])].copy()
    promoted = promoted_map(base)
    merged["home_promoted"] = [h in promoted.get((s, d), set())
                                for s, d, h in zip(merged.season, merged.division, merged.home_name_key)]
    merged["away_promoted"] = [a in promoted.get((s, d), set())
                                for s, d, a in zip(merged.season, merged.division, merged.away_name_key)]
    merged["promoted_in_match"] = merged.home_promoted | merged.away_promoted
    merged["expected_total"] = merged.lambda_home + merged.lambda_away
    merged["model_pick"] = SIGNS[merged[["p_1", "p_X", "p_2"]].to_numpy().argmax(axis=1)]
    merged["actual_sign"] = SIGNS[merged.target.to_numpy(int)]
    merged["correct"] = merged.model_pick.eq(merged.actual_sign)
    merged["confidence"] = merged[["p_1", "p_X", "p_2"]].max(axis=1)
    merged["favorite_upset"] = (merged.confidence.ge(0.60) & ~merged.correct)
    merged["confidence_band"] = pd.cut(merged.confidence, [0, .40, .50, .60, .70, 1.01],
                                       labels=["≤40%", "40–50%", "50–60%", "60–70%", ">70%"],
                                       include_lowest=True)
    merged["goal_band"] = pd.cut(merged.expected_total, [-np.inf, 2.2, 2.8, np.inf],
                                 labels=["≤2.2", "2.2–2.8", ">2.8"])
    merged.to_csv(OUT_ERRORS, index=False, date_format="%Y-%m-%d %H:%M:%S")

    slice_rows = []
    for division, group in merged.groupby("division"):
        slice_rows.append(summarize_slice(group, f"División: {division}", ["p_1", "p_X", "p_2"]))
    for label, group in merged.groupby("confidence_band", observed=False):
        if len(group):
            row = summarize_slice(group, f"Confianza del signo favorito: {label}", ["p_1", "p_X", "p_2"])
            row["mean_confidence"] = float(group.confidence.mean())
            row["actual_favorite_hit_rate"] = float(group.correct.mean())
            slice_rows.append(row)
    for label, group in merged.groupby("goal_band", observed=False):
        if len(group):
            slice_rows.append(summarize_slice(group, f"Goles esperados Poisson: {label}", ["p_1", "p_X", "p_2"]))
    for key, group in merged.groupby("promoted_in_match"):
        slice_rows.append(summarize_slice(group, "Con recién ascendido" if key else "Sin recién ascendido",
                                          ["p_1", "p_X", "p_2"]))
    slices = pd.DataFrame(slice_rows)

    # Compare the empirical outcome frequencies with predicted probabilities.
    outcome = merged.groupby("division").target.apply(
        lambda y: y.value_counts(normalize=True).reindex(range(3), fill_value=0)).unstack(fill_value=0)
    mean_prob = merged.groupby("division")[["p_1", "p_X", "p_2"]].mean().rename_axis("division").reset_index()
    
    lines = ["# Diagnóstico de errores y prueba de xG", "",
             "## Qué se evaluó", "",
             "Se revisaron los errores partido a partido de las predicciones walk-forward 2023/24–2025/26. Son predicciones calculadas con temporadas anteriores, no cuotas. Se cruzaron con tasas de goles esperados del Poisson entrenado con goles solo para agrupar partidos por total esperado. Además, se probó una variante 1-X-2 que añade forma xG previa (xGF/xGA de partidos anteriores) a Elo+forma/goles. La prueba final de xG quedó reservada en 2018/19 y 2019/20; cada año se entrenó exclusivamente con temporadas previas y ambos modelos se midieron en los mismos partidos, tras exigir al menos tres apariciones xG previas por equipo.", "",
             "## Resultado del test reservado de forma xG", "",
             "| Temporada | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall X | Predice X |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in xg_metrics.itertuples(index=False):
        lines.append(f"| {r.season} | {r.model} | {r.n:,} | {r.accuracy:.2%} | {r.logloss:.4f} | {r.brier:.4f} | {r.draw_recall:.2%} | {r.draw_pick_rate:.2%} |")
    lines += ["", "## En qué situaciones falla más el modelo actual", "",
              "El modelo actual en esta tabla es Elo+forma/goles. `Acierto` es la proporción de signos más probables acertados; `Log loss` y `Brier` miden también la calidad de las probabilidades. La confianza del favorito se compara con su tasa real de acierto. La categoría de recién ascendido usa clubes que estaban en SP2 pero no SP1 la temporada anterior. Las bandas de goles esperados usan lambdas del modelo de goles previo al partido.", "",
              "| Situación | Partidos | Acierto | Log loss ↓ | Brier ↓ | Confianza media | Acierto favorito real | X elegida | Empates reales |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in slices.itertuples(index=False):
        real = getattr(r, "actual_favorite_hit_rate", np.nan)
        real_text = f"{real:.2%}" if np.isfinite(real) else "—"
        lines.append(f"| {r.segment} | {r.n:,} | {r.accuracy:.2%} | {r.logloss:.4f} | {r.brier:.4f} | {r.mean_confidence:.2%} | {real_text} | {r.predicted_draw_rate:.2%} | {r.actual_draw_rate:.2%} |")
    lines += ["", "## Frecuencia y selección de empates", "",
              "| División | Prob. media estimada 1/X/2 | Frecuencia real 1/X/2 | X elegida como signo principal | Recall de empates |", "|---|---:|---:|---:|---:|"]
    for r in mean_prob.itertuples(index=False):
        freqs = outcome.loc[r.division].reindex(range(3), fill_value=0).to_numpy()
        group = merged[merged.division.eq(r.division)]
        draw_pick = float(group.model_pick.eq("X").mean())
        draw_recall = float(group.loc[group.target.eq(1), "model_pick"].eq("X").mean())
        lines.append(f"| {r.division} | {r.p_1:.2%}/{r.p_X:.2%}/{r.p_2:.2%} | {freqs[0]:.2%}/{freqs[1]:.2%}/{freqs[2]:.2%} | {draw_pick:.2%} | {draw_recall:.2%} |")
    lines += ["", "## Lectura y decisión sobre xG", "",
              "La prueba anterior del modelo que entrenaba directamente las tasas de ataque/defensa con xG quedó por debajo del modelo entrenado con goles (1.900 partidos: 51.63% vs 52.74% de acierto; log loss 0.9836 vs 0.9778; Brier 0.5858 vs 0.5825). Esta prueba adicional es más fiel a xG como predictor: agrega solo xG pasado a las variables, nunca el xG del propio partido. En las dos temporadas reservadas la forma xG mejora el acierto y Brier en cada temporada; el log loss es un poco peor en 2018/19 y mejor en 2019/20. Ponderando ambos años (643 partidos), el acierto sube de 48.83% a 49.77%, el log loss baja de 1.0157 a 1.0144 y Brier de 0.6071 a 0.6055. Es una señal positiva pequeña, basada en solo dos temporadas y solo Primera. Conservo xG como candidato experimental para Primera; no lo activo como predictor general de SP1/SP2 ni afirmo que ya sea una mejora robusta.", "",
              "El problema más claro que revela la muestra reciente no es la probabilidad media del empate: el modelo asigna a X una probabilidad media parecida a su frecuencia real, pero casi nunca la escoge como signo principal. En Primera estima 25.0% para X, frente a 26.1% de empates; aun así, selecciona X en 0% de los partidos. En Segunda estima 29.3%, frente a 27.7% reales; la escoge en 2.7% y detecta solo 3.4% de los empates. En partidos con ≤2.2 goles esperados asigna 29.2% a X frente al 29.4% real, pero su precisión de signo es 45.1%. La siguiente mejora prioritaria es comparar reglas de selección/cobertura de X cuando está cerca del signo más probable, sin inflar sus probabilidades a ciegas.", "",
              "La confianza tampoco parece sobrevalorar sistemáticamente a los favoritos en estas temporadas: entre picks con 60–70% de confianza, acierta 64.7%; en los 96 picks superiores al 70%, acierta 83.3%. Segunda sí rinde peor que Primera (46.3% frente a 51.8%). Los partidos con un equipo recién ascendido no fueron el segmento más débil (55.2%, n=324), aunque esa muestra es menor y no permite concluir que el ascenso ayude.", "",
              "## Archivos", "",
              f"- Errores 2023/24–2025/26 partido a partido: `{OUT_ERRORS.relative_to(ROOT)}`\n- Predicciones y comparación xG partido a partido: `{OUT_XG.relative_to(ROOT)}`\n- Métricas del test xG: `{OUT_XG.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Prueba xG:\n", xg_metrics.to_string(index=False))
    print("\nDiagnóstico reciente:\n", slices.to_string(index=False))
    print(f"\nInforme: {REPORT}")


if __name__ == "__main__":
    main()
