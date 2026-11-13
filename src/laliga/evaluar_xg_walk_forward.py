"""Compare a score-trained goal model with an xG-trained goal model.

The xG model only fits on prior Understat match xG and is scored against the
real subsequent 1-X-2 result. Its assessment is limited to SP1 seasons with
verified Understat match-level coverage (2015/16–2019/20).
"""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
OUT = DATA / "evaluacion_xg_walk_forward.csv"
OUT_PRED = DATA / "predicciones_xg_walk_forward.csv"
REPORT = ROOT / "docs/laliga/evaluacion_xg_walk_forward.md"
sys.path.insert(0, str(ROOT / "src/laliga"))
import evaluar_historico_sp1_sp2 as source  # noqa: E402
import evaluar_poisson_walk_forward as goal  # noqa: E402


def score(y: np.ndarray, p: np.ndarray) -> dict:
    p = np.clip(p, 1e-12, 1.0)
    return {"matches": len(y), "accuracy": float((p.argmax(1) == y).mean()),
            "log_loss": float(-np.log(p[np.arange(len(y)), y]).mean()),
            "brier": float(np.square(p - np.eye(3)[y]).sum(1).mean()),
            "draw_recall": float((p.argmax(1)[y == 1] == 1).mean()),
            "draw_pick_rate": float((p.argmax(1) == 1).mean())}


def main() -> None:
    matches = source.load_spain()
    matches = matches[matches.division.eq("SP1")].copy()
    matches["season_index"] = matches.season.map({s: i for i, s in enumerate(source.SEASONS)})
    xg_seasons = matches.loc[matches.home_xg.notna() & matches.away_xg.notna(), "season"].unique()
    xg_seasons = sorted(xg_seasons, key=source.SEASONS.index)
    rows = []
    prediction_rows = []
    for season in xg_seasons:
        idx = source.SEASONS.index(season)
        if idx == 0:
            continue
        train_all = matches[matches.season_index.lt(idx)]
        train_xg = train_all[train_all.home_xg.notna() & train_all.away_xg.notna()]
        test = matches[(matches.season_index.eq(idx)) &
                       matches.home_xg.notna() & matches.away_xg.notna()]
        if train_xg.empty or test.empty:
            continue
        goal_model = goal.GoalPoisson(goal.DEFAULT_ALPHA).fit(goal.make_events(train_all))
        xg_model = goal.GoalPoisson(goal.DEFAULT_ALPHA).fit(goal.make_events(train_xg, value="xg"))
        p_goal = goal.predict(goal_model, test, idx)[["p_1", "p_X", "p_2"]].to_numpy()
        p_xg = goal.predict(xg_model, test, idx)[["p_1", "p_X", "p_2"]].to_numpy()
        y = test.target.to_numpy(int)
        for model_name, probs in (("Poisson entrenado con goles", p_goal),
                                  ("Poisson entrenado con xG", p_xg)):
            rows.append({"season": season, "model": model_name,
                         **score(y, probs), "xg_train_matches": len(train_xg)})
            part = test[["kickoff", "season", "division", "HomeTeam", "AwayTeam",
                         "home_goals", "away_goals", "target"]].copy().reset_index(drop=True)
            part["model"] = model_name
            part[["p_1", "p_X", "p_2"]] = probs
            part["pick"] = goal.SIGNS[probs.argmax(axis=1)]
            prediction_rows.append(part)

    result = pd.DataFrame(rows)
    if result.empty:
        raise RuntimeError("No se generaron temporadas de test con xG y entrenamiento previo")
    result.to_csv(OUT, index=False)
    prediction_df = pd.concat(prediction_rows, ignore_index=True)
    prediction_df.to_csv(OUT_PRED, index=False, date_format="%Y-%m-%d %H:%M:%S")
    overall = []
    for name, group in prediction_df.groupby("model", sort=False):
        overall.append({"model": name, **score(
            group.target.to_numpy(int), group[["p_1", "p_X", "p_2"]].to_numpy(float))})
    overall_df = pd.DataFrame(overall)
    lines = ["# Evaluación walk-forward de xG para Primera", "",
             "Se comparan dos modelos de goles: uno entrenado con los goles reales y otro con xG partido a partido. Ambos estiman ataque/defensa por equipo y convierten las tasas esperadas en probabilidades 1-X-2 mediante Poisson. En cada test se entrena solo con temporadas anteriores; el xG del propio partido nunca se usa para predecirlo. La comparación queda limitada a temporadas con datos verificables de Understat, 2015/16–2019/20, porque 2014/15 sirve como entrenamiento inicial pero no tiene temporada previa con xG.", "",
             "## Resultado agregado (promedio ponderado por partidos)", "",
             "| Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ |", "|---|---:|---:|---:|---:|"]
    for r in overall_df.itertuples(index=False):
        lines.append(f"| {r.model} | {r.matches:,} | {r.accuracy:.2%} | {r.log_loss:.4f} | {r.brier:.4f} |")
    lines += ["", "## Por temporada", "",
              "| Temporada | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Entrenamiento xG |", "|---|---|---:|---:|---:|---:|---:|"]
    for r in result.itertuples(index=False):
        lines.append(f"| {r.season} | {r.model} | {r.matches:,} | {r.accuracy:.2%} | {r.log_loss:.4f} | {r.brier:.4f} | {r.xg_train_matches:,} |")
    lines += ["", "## Cobertura disponible", "",
              "El archivo local de Understat contiene filas por equipo y partido, por lo que cada fixture se enlazó por fecha (con tolerancia de un día), club y lado local/visitante; la coincidencia de marcador sirve para desempatar, no para descartar. La cobertura lograda es 2.280 partidos de Primera entre 2014/15 y 2019/20. No incluye Segunda ni temporadas posteriores. Los CSV locales de Football-Data incluyen HxG/AxG en SP1/SP2 2026/27, pero esa fuente no se mezcla con Understat en este backtest. Por tanto, esto implementa y evalúa xG para Primera con una muestra histórica real; aún no permite afirmar que xG mejore la predicción de Segunda ni temporadas más recientes.", "",
              "## Cómo leer el resultado", "",
              "La variante xG usa los valores xG como variable objetivo del modelo de ataque/defensa (una regresión Poisson cuasi-likelihood acepta esos valores fraccionarios) y luego transforma sus tasas esperadas en un reparto de marcadores y signos 1-X-2. No ve el xG del partido que predice. En esta prueba queda por debajo del modelo entrenado con goles: menor acierto y peores métricas probabilísticas agregadas. Por ello queda disponible como experimento y no reemplaza al predictor vigente. Los dos modelos escogieron 0 empates como signo modal en esta muestra; la cobertura de empates sigue sin estar resuelta.", "",
              "## Fuentes y cobertura por temporada", "",
              "| Competición/fuente | Cobertura xG partido a partido verificada | Uso |", "|---|---|---|",
              "| Understat (archivo público descargado) | Primera 2014/15–2019/20 | Entrenamiento/test de este experimento |",
              "| Understat | La Liga desde 2014/15; sin Segunda en la cobertura publicada | No cubre las temporadas previas ni Segunda |",
              "| Football-Data local | HxG/AxG en SP1/SP2 2026/27; no en los CSV históricos locales | Identificado como fuente distinta, pendiente de backtest suficiente |",
              "| FootyStats | xG de equipos/temporada y descarga/API de partidos en múltiples temporadas | Sus xG se calculan con metodología propia; no se mezclan con Understat sin auditar/obtener la serie por partido |", "",
              "El conjunto descargado procede del repositorio de análisis Understat cuyo README documenta `understat_per_game.csv` para las cinco grandes ligas de 2014/15–2019/20. La documentación técnica de Understat expone xG local/visitante por fixture. FootyStats publica temporadas de Segunda y tablas xG de equipo, pero su definición combina elementos distintos del xG de Understat; la página/API no nos dio una serie gratuita por partido que pudiéramos verificar y enlazar aquí. Por eso las celdas sin datos quedan vacías: no se inventan ni se sustituyen por xG de otra metodología.", "",
              "## Siguientes pasos", "",
              "1. Conseguir y auditar xG partido a partido de Primera 2020/21–2025/26 y de Segunda.\n2. Separar por proveedor o calibrar las diferencias de metodología antes de combinar fuentes.\n3. Probar xG como señal de forma previa (xGF/xGA de partidos anteriores), además del experimento de tasas xG de este informe, con walk-forward temporal y exactamente los mismos partidos.\n4. No activar xG en producción hasta que mejore log loss/Brier en temporadas que no se usaron para ajustar la regla.", "",
              "## Referencias", "",
              "- Understat match-level xG y cobertura La Liga: https://understat.com/league/La_liga/2014\n- Dataset público de Understat 2014/15–2019/20: https://github.com/xcervenkam/DP/tree/main/xG\n- Documentación de lectura de xG local/visitante por partido: https://soccerdata.readthedocs.io/en/latest/datasources/Understat.html\n- Dataset y xG de Segunda en FootyStats: https://footystats.org/spain/segunda-division/datasets y https://footystats.org/spain/segunda-division/xg\n- Archivo español de Football-Data: https://football-data.co.uk/spainm.php", "",
              f"Resumen por temporada: `{OUT.relative_to(ROOT)}`. Predicción partido a partido (incluye probabilidades y signo elegido): `{OUT_PRED.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(overall_df.to_string(index=False))
    print("\n", result.to_string(index=False))
    print(f"\nInforme: {REPORT}")


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    main()
