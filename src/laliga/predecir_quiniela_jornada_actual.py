"""Generate own-model 1-X-2 predictions and multiples for a 15-match Spanish card.

Model inputs are historical/current scores only; bookmaker odds from the downloaded
football-data files are explicitly ignored. Predictions are frozen before the
first fixture. A bounded beam search assigns doubles/triples to maximize modeled
P(13+ covered matches) for this 15-match synthetic card.
"""
from __future__ import annotations

from itertools import product
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/laliga"
OUT_PRED = DATA / "quiniela_jornada_2026-10-17_probabilidades.csv"
OUT_TICKETS = DATA / "quiniela_jornada_2026-10-17_sistemas.csv"
OUT_COLUMNS = DATA / "quiniela_jornada_2026-10-17_columnas.csv"
OUT_REPORT = ROOT / "docs/laliga/quiniela_jornada_2026-10-17.md"
PRICE = 0.75
BUDGETS = (10, 100, 1000)
SIGNS = np.array(["1", "X", "2"])
SEASON = "26-27"
SEASON_INDEX = 18
PREDICTION_TIME = pd.Timestamp("2026-10-17 11:30:00")

sys.path.insert(0, str(ROOT / "src/laliga"))
import evaluar_historico_sp1_sp2 as base  # noqa: E402
import evaluar_poisson_walk_forward as goal  # noqa: E402
import evaluar_detector_empates as detector  # noqa: E402


# Dataset-label aliases are deliberate: these are the names used by the
# historical SP1/SP2 files, so promoted clubs can retain known team effects.
FIXTURES = [
    ("Espanyol", "Atletico Madrid", "Espanol", "Ath Madrid", "SP1"),
    ("Villarreal", "Elche", "Villarreal", "Elche", "SP1"),
    ("Betis", "Barcelona", "Betis", "Barcelona", "SP1"),
    ("Valencia", "Athletic Club", "Valencia", "Ath Bilbao", "SP1"),
    ("Osasuna", "Racing Santander", "Osasuna", "Santander", "SP1"),
    ("Celta", "Alaves", "Celta", "Alaves", "SP1"),
    ("Malaga", "Real Sociedad", "Malaga", "Sociedad", "SP1"),
    ("Real Madrid", "Sevilla", "Real Madrid", "Sevilla", "SP1"),
    ("Getafe", "Rayo Vallecano", "Getafe", "Vallecano", "SP1"),
    ("Eibar", "Mallorca", "Eibar", "Mallorca", "SP2"),
    ("Sporting Gijon", "Albacete", "Sp Gijon", "Albacete", "SP2"),
    ("Las Palmas", "Castellon", "Las Palmas", "Castellon", "SP2"),
    ("Ceuta", "Real Oviedo", "Ceuta", "Oviedo", "SP2"),
    ("Granada", "Cadiz", "Granada", "Cadiz", "SP2"),
    ("Valladolid", "Eldense", "Valladolid", "Eldense", "SP2"),
]


def current_results() -> pd.DataFrame:
    rows = []
    for division in ("SP1", "SP2"):
        path = DATA / f"{division}_26-27_actualizado.csv"
        raw = pd.read_csv(path, encoding="latin-1")
        raw = raw.dropna(subset=["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]).copy()
        dates = pd.to_datetime(raw.Date, errors="coerce", dayfirst=True)
        times = raw.get("Time", pd.Series("12:00", index=raw.index)).fillna("12:00").astype(str).str.slice(0, 5)
        raw["kickoff"] = pd.to_datetime(dates.dt.strftime("%Y-%m-%d") + " " + times, errors="coerce")
        raw["home_goals"] = pd.to_numeric(raw.FTHG, errors="coerce")
        raw["away_goals"] = pd.to_numeric(raw.FTAG, errors="coerce")
        raw = raw.dropna(subset=["kickoff", "home_goals", "away_goals"])
        # Freeze all 15 predictions before the first match, and never use prices.
        raw = raw[raw.kickoff < PREDICTION_TIME].copy()
        raw["target"] = np.select(
            [raw.home_goals > raw.away_goals, raw.home_goals == raw.away_goals],
            [0, 1], default=2,
        ).astype(int)
        raw["season"] = SEASON
        raw["season_index"] = SEASON_INDEX
        raw["division"] = division
        raw["home_name_key"] = raw.HomeTeam.map(base.common.team_key)
        raw["away_name_key"] = raw.AwayTeam.map(base.common.team_key)
        raw["home_key"] = "spain:" + raw.home_name_key
        raw["away_key"] = "spain:" + raw.away_name_key
        rows.append(raw[["kickoff", "season", "season_index", "division", "HomeTeam", "AwayTeam",
                         "home_key", "away_key", "home_name_key", "away_name_key",
                         "home_goals", "away_goals", "target"]])
    return pd.concat(rows, ignore_index=True).sort_values(["kickoff", "division"]).reset_index(drop=True)


def fixture_frame() -> pd.DataFrame:
    rows = []
    for i, (home, away, home_data, away_data, division) in enumerate(FIXTURES, 1):
        hn, an = base.common.team_key(home_data), base.common.team_key(away_data)
        rows.append({
            "kickoff": PREDICTION_TIME, "season": SEASON,
            "season_index": SEASON_INDEX, "division": division,
            "HomeTeam": home, "AwayTeam": away,
            "home_key": "spain:" + hn, "away_key": "spain:" + an,
            "home_name_key": hn, "away_name_key": an,
            "home_goals": 0.0, "away_goals": 0.0, "target": 0,
        })
    return pd.DataFrame(rows)


def load_detector_features() -> tuple[list[str], pd.DataFrame]:
    frame = pd.read_csv(DATA / "predicciones_detector_empates_walk_forward.csv")
    frame["season_index"] = frame.season.map({s: i for i, s in enumerate(base.SEASONS)})
    frame["abs_p1_p2_gap"] = (frame.p_1 - frame.p_2).abs()
    frame["goal_total"] = frame.lambda_home + frame.lambda_away
    frame["goal_gap"] = (frame.lambda_home - frame.lambda_away).abs()
    for div in ("SP1", "SP2"):
        frame[f"division_{div}"] = frame.division.eq(div).astype(float)
    cols = detector.NUMERIC_FEATURES + ["abs_p1_p2_gap", "goal_total", "goal_gap",
                                        "division_SP1", "division_SP2"]
    # Season 09/10 seeds the detector; its own first test season is not used to fit it.
    return cols, frame[frame.season_index.ge(2)].copy()


def max_complete_lines(cap: int, n: int) -> tuple[int, int, int]:
    choices = [(2**d * 3**t, d, t) for d in range(n + 1) for t in range(n + 1 - d)
               if 2**d * 3**t <= cap]
    return max(choices)


def optimize_marks(probabilities: np.ndarray, cap: int, beam_width: int = 500):
    n = len(probabilities)
    lines, target_d, target_t = max_complete_lines(cap, n)
    ranked = [np.argsort(-row, kind="stable") for row in probabilities]
    q = [[float(row[ranked[i][:k]].sum()) for k in (1, 2, 3)]
         for i, row in enumerate(probabilities)]
    # State: (used doubles, used triples) -> beam of (Poisson-binomial PMF, choices).
    states = {(0, 0): [(np.array([1.0]), ())]}
    for i in range(n):
        next_states = {}
        remaining = n - i - 1
        for (used_d, used_t), candidates in states.items():
            for dist, choices in candidates:
                for k in (1, 2, 3):
                    d, t = used_d + (k == 2), used_t + (k == 3)
                    if d > target_d or t > target_t:
                        continue
                    if target_d - d + target_t - t > remaining:
                        continue
                    qi = q[i][k - 1]
                    new_dist = np.convolve(dist, np.array([1.0 - qi, qi]))
                    next_states.setdefault((d, t), []).append((new_dist, choices + (k,)))
        states = {}
        for key, candidates in next_states.items():
            # Optimistic bound assumes every remaining match is covered; tie-break on expected hits.
            def score(item):
                dist, _ = item
                threshold = max(0, 13 - (n - i - 1))
                upper = float(dist[threshold:].sum())
                mean = float(np.dot(np.arange(len(dist)), dist))
                return (upper, mean)
            candidates.sort(key=score, reverse=True)
            states[key] = candidates[:beam_width]
    candidates = states.get((target_d, target_t), [])
    if not candidates:
        raise RuntimeError("No hay asignación de dobles/triples que quepa en el presupuesto")
    dist, choices = max(candidates, key=lambda item: float(item[0][13:].sum()))
    marks = [ranked[i][:k].tolist() for i, k in enumerate(choices)]
    return marks, lines, float(dist[13:].sum()), target_d, target_t


def outcome_ball_13plus(column: tuple[int, ...]) -> set[tuple[int, ...]]:
    """Result vectors where this 15-sign column gets at least 13 correct."""
    n = len(column)
    covered = {column}
    for i in range(n):
        for a in range(3):
            if a != column[i]:
                covered.add(column[:i] + (a,) + column[i + 1:])
    for i in range(n):
        for j in range(i + 1, n):
            for a in range(3):
                if a == column[i]:
                    continue
                for b in range(3):
                    if b != column[j]:
                        row = list(column)
                        row[i], row[j] = a, b
                        covered.add(tuple(row))
    return covered


def best_joint_columns(probabilities: np.ndarray, count: int,
                       excluded: set[tuple[int, ...]]) -> list[tuple[int, ...]]:
    """Enumerate high-joint-probability simple columns using a k-best heap."""
    import heapq
    ranked = [np.argsort(-row, kind="stable") for row in probabilities]
    logp = np.log(np.clip(probabilities, 1e-15, 1.0))
    start = tuple(0 for _ in range(len(probabilities)))
    def score(state):
        return sum(logp[i, ranked[i][rank]] for i, rank in enumerate(state))
    heap = [(-score(start), start)]
    seen = {start}
    columns = []
    while heap and len(columns) < count:
        _, state = heapq.heappop(heap)
        column = tuple(int(ranked[i][rank]) for i, rank in enumerate(state))
        if column not in excluded:
            columns.append(column)
        for i, rank in enumerate(state):
            if rank < 2:
                nxt = state[:i] + (rank + 1,) + state[i + 1:]
                if nxt not in seen:
                    seen.add(nxt)
                    heapq.heappush(heap, (-score(nxt), nxt))
    return columns


def add_complementary_columns(probabilities: np.ndarray, system_columns: list[tuple[int, ...]],
                              count: int, base_coverage: float):
    """Greedily spend leftover lines on greatest new model P(13+) coverage."""
    if count <= 0:
        return [], base_coverage
    covered = set()
    for column in system_columns:
        covered.update(outcome_ball_13plus(column))
    pool = best_joint_columns(probabilities, min(300, count + 30), set(system_columns))
    balls = {column: outcome_ball_13plus(column) for column in pool}
    logs = np.log(np.clip(probabilities, 1e-15, 1.0))
    cache = {}
    def outcome_probability(outcome):
        if outcome not in cache:
            cache[outcome] = float(np.exp(sum(logs[i, sign] for i, sign in enumerate(outcome))))
        return cache[outcome]
    extras, added = [], 0.0
    for _ in range(min(count, len(pool))):
        best, gain = None, -1.0
        for column in pool:
            if column in extras:
                continue
            marginal = sum(outcome_probability(outcome) for outcome in balls[column]
                           if outcome not in covered)
            if marginal > gain:
                best, gain = column, marginal
        if best is None:
            break
        extras.append(best)
        added += max(0.0, gain)
        covered.update(balls[best])
    return extras, min(1.0, base_coverage + added)


def main() -> None:
    history = base.load_spain()
    current = current_results()
    fixtures = fixture_frame()
    all_rows = pd.concat([history, current, fixtures], ignore_index=True)
    feats = base.common.build_features(all_rows)
    feats["season_index"] = feats.season.map({s: i for i, s in enumerate(base.SEASONS)}).fillna(SEASON_INDEX).astype(int)
    # Match the target rows back using their unique scheduled timestamp and teams.
    target_rows = feats[feats.kickoff.eq(PREDICTION_TIME)].copy()
    order = {(home, away): i for i, (home, away, *_rest) in enumerate(FIXTURES)}
    target_rows["_card_order"] = [order[(h, a)] for h, a in zip(target_rows.home_team, target_rows.away_team)]
    target_rows = target_rows.sort_values("_card_order").reset_index(names="_source_index")
    if len(target_rows) != len(FIXTURES):
        raise RuntimeError(f"Se esperaban {len(FIXTURES)} fixtures, se generaron {len(target_rows)}")

    feature_cols = base.FEATURES
    div_matrix = np.column_stack([(feats.division == d).to_numpy(float) for d in ("SP1", "SP2")])
    x = np.column_stack([np.ones(len(feats)), feats[feature_cols].to_numpy(float), div_matrix])
    train = feats.season_index.lt(SEASON_INDEX).to_numpy()
    fitted_base = base.common.fit_softmax(x[train], feats.loc[train, "target"].to_numpy(int))
    target_positions = target_rows._source_index.to_numpy(int)
    p_base = base.common.predict(x[target_positions], fitted_base)

    # Goal-based models: train on all scores available before the card; odds are unused.
    fit_matches = pd.concat([history, current], ignore_index=True)
    goal_model = goal.GoalPoisson(goal.DEFAULT_ALPHA).fit(goal.make_events(fit_matches))
    target_for_goals = target_rows.copy()
    rho_by_div = {}
    historic_goal_preds = pd.read_csv(goal.OUT)
    for div in ("SP1", "SP2"):
        prior = historic_goal_preds[historic_goal_preds.division.eq(div)]
        rho_by_div[div] = goal.learn_rho([(
            prior.lambda_home.to_numpy(float), prior.lambda_away.to_numpy(float),
            prior.home_goals.to_numpy(float), prior.away_goals.to_numpy(float),
        )])
    p_poisson = np.zeros((len(FIXTURES), 3))
    p_dc = np.zeros_like(p_poisson)
    lambdas_h = np.zeros(len(FIXTURES))
    lambdas_a = np.zeros(len(FIXTURES))
    for div in ("SP1", "SP2"):
        mask = target_for_goals.division.eq(div).to_numpy()
        pred0 = goal.predict(goal_model, target_for_goals.loc[mask], SEASON_INDEX, rho=0.0)
        predc = goal.predict(goal_model, target_for_goals.loc[mask], SEASON_INDEX, rho=rho_by_div[div])
        p_plain = np.zeros((len(FIXTURES), 3)); p_corrected = np.zeros_like(p_plain)
        lh = np.zeros(len(FIXTURES)); la = np.zeros(len(FIXTURES))
        positions = np.flatnonzero(mask)
        p_plain[positions] = pred0[["p_1", "p_X", "p_2"]].to_numpy()
        p_corrected[positions] = predc[["p_1", "p_X", "p_2"]].to_numpy()
        lh[positions], la[positions] = predc.lambda_home, predc.lambda_away
        p_poisson[positions] = p_plain[positions]
        p_dc[positions] = p_corrected[positions]
        lambdas_h[positions], lambdas_a[positions] = lh[positions], la[positions]

    # Draw detector is fitted only on previous out-of-sample historical forecasts.
    detector_cols, detector_train = load_detector_features()
    detector_fit = detector.fit_logistic(detector_train[detector_cols].to_numpy(float),
                                         detector_train.target.eq(1).to_numpy(float))
    current_features = target_rows.copy().reset_index(drop=True)
    current_features["p_1"], current_features["p_X"], current_features["p_2"] = p_base.T
    current_features["p_1_dc"], current_features["p_X_dc"], current_features["p_2_dc"] = p_dc.T
    current_features["lambda_home"], current_features["lambda_away"] = lambdas_h, lambdas_a
    current_features["abs_p1_p2_gap"] = np.abs(p_base[:, 0] - p_base[:, 2])
    current_features["goal_total"] = lambdas_h + lambdas_a
    current_features["goal_gap"] = np.abs(lambdas_h - lambdas_a)
    current_features["division_SP1"] = current_features.division.eq("SP1").astype(float)
    current_features["division_SP2"] = current_features.division.eq("SP2").astype(float)
    p_draw = detector.predict_logistic(current_features[detector_cols].to_numpy(float), detector_fit)
    p_detector = p_base.copy()
    rest = np.maximum(p_base[:, 0] + p_base[:, 2], 1e-12)
    p_detector[:, 1] = p_draw
    p_detector[:, 0] = (1 - p_draw) * p_base[:, 0] / rest
    p_detector[:, 2] = (1 - p_draw) * p_base[:, 2] / rest

    models = {
        "Elo + forma/goles": p_base,
        "Poisson independiente": p_poisson,
        "Dixon-Coles": p_dc,
        "Detector de empates": p_detector,
    }
    rows = []
    for i, (home, away, _hd, _ad, div) in enumerate(FIXTURES):
        r = {"n": i + 1, "division": div, "local": home, "visitante": away,
             "lambda_local": lambdas_h[i], "lambda_visitante": lambdas_a[i],
             "marcador_modal_poisson": f"{int(goal.predict(goal_model, target_for_goals.iloc[[i]], SEASON_INDEX, rho=rho_by_div[div]).modal_home_goals.iloc[0])}-{int(goal.predict(goal_model, target_for_goals.iloc[[i]], SEASON_INDEX, rho=rho_by_div[div]).modal_away_goals.iloc[0])}"}
        for name, probs in models.items():
            slug = {"Elo + forma/goles":"elo", "Poisson independiente":"poisson",
                    "Dixon-Coles":"dc", "Detector de empates":"detector"}[name]
            r.update({f"{slug}_1": probs[i, 0], f"{slug}_X": probs[i, 1],
                      f"{slug}_2": probs[i, 2], f"{slug}_signo": SIGNS[probs[i].argmax()]})
        rows.append(r)
    predictions = pd.DataFrame(rows)
    predictions.to_csv(OUT_PRED, index=False)

    ticket_rows = []
    column_rows = []
    for name, probs in models.items():
        slug = {"Elo + forma/goles":"elo", "Poisson independiente":"poisson",
                "Dixon-Coles":"dc", "Detector de empates":"detector"}[name]
        for budget in BUDGETS:
            cap = int(budget // PRICE)
            marks, nlines, p13, doubles, triples = optimize_marks(probs, cap)
            system_columns = [tuple(c) for c in product(*marks)]
            extras, p13_total = add_complementary_columns(
                probs, system_columns, cap - nlines, p13)
            all_columns = system_columns + extras
            ticket_rows.append({"modelo": name, "presupuesto": budget, "max_columnas_completas": cap,
                                "columnas_sistema": nlines, "coste_sistema": nlines * PRICE,
                                "columnas_complementarias": len(extras), "columnas_totales": len(all_columns),
                                "coste_total": len(all_columns) * PRICE,
                                "dobles": doubles, "triples": triples,
                                "prob_modelo_13plus": p13_total,
                                "marcas": "; ".join(f"{i+1}:{''.join(SIGNS[s] for s in sorted(m))}"
                                                     for i, m in enumerate(marks) if len(m) > 1),
                                "marcas_por_partido": ",".join("".join(SIGNS[s] for s in sorted(m)) for m in marks),
                                "columnas_extra": ";".join("".join(SIGNS[s] for s in c) for c in extras)})
            for j, column in enumerate(all_columns, 1):
                column_rows.append({"modelo": name, "presupuesto": budget, "columna": j,
                                    "tipo": "multiple" if j <= nlines else "complementaria",
                                    "signos_1_a_15": "".join(SIGNS[s] for s in column),
                                    "probabilidad_conjunta": float(np.prod(probs[np.arange(len(column)), np.asarray(column)]))})
    tickets = pd.DataFrame(ticket_rows)
    tickets.to_csv(OUT_TICKETS, index=False)
    pd.DataFrame(column_rows).to_csv(OUT_COLUMNS, index=False)

    lines = ["# Quiniela simulada: jornada de 15 partidos, 17–19 octubre 2026", "",
             "Predicciones congeladas antes del Espanyol–Atlético, con los resultados disponibles hasta el 12 de octubre. Se excluye Deportivo–Levante tal como pidió el usuario. Los 15 partidos se tratan como 15 signos 1-X-2; no se estima aquí el marcador especial del Pleno al 15.", "",
             f"Datos actuales: {len(current):,} resultados con marcador de SP1/SP2, con corte previo a la jornada. Elo+forma conserva coeficientes entrenados con 2008/09–2025/26 y actualiza el estado de los equipos con esos marcadores; Poisson/Dixon-Coles ajustan ataque y defensa con ese historial más los resultados actuales; el detector de empates se entrena solo con predicciones históricas fuera de muestra. Las cuotas descargadas se excluyen de las variables.", "",
             "## Probabilidades 1-X-2", "",
             "| # | División | Partido | Elo+forma 1/X/2 | Poisson 1/X/2 | Dixon-Coles 1/X/2 | Detector X 1/X/2 | Marcador modal DC |", "|---:|---|---|---:|---:|---:|---:|:---:|"]
    for r in predictions.itertuples(index=False):
        fmt = lambda a,b,c: f"{a:.0%}/{b:.0%}/{c:.0%}"
        lines.append(f"| {r.n} | {r.division} | {r.local}–{r.visitante} | {fmt(r.elo_1,r.elo_X,r.elo_2)} | {fmt(r.poisson_1,r.poisson_X,r.poisson_2)} | {fmt(r.dc_1,r.dc_X,r.dc_2)} | {fmt(r.detector_1,r.detector_X,r.detector_2)} | {r.marcador_modal_poisson} |")
    lines += ["", "## Sistemas por presupuesto", "",
              "El múltiple principal asigna dobles y triples para maximizar P(modelo de 13 o más aciertos entre 15), mediante una búsqueda acotada. Las columnas complementarias restantes se eligen por su cobertura marginal adicional. La probabilidad estimada supone independencia entre partidos y no es una garantía. Coste aplicado: 0,75 € por columna.", "",
              "| Modelo | Presupuesto | Columnas totales | Coste | Dobles | Triples | P(modelo ≥13/15) | Marcas múltiples del sistema |", "|---|---:|---:|---:|---:|---:|---:|---|"]
    for r in tickets.itertuples(index=False):
        lines.append(f"| {r.modelo} | {r.presupuesto} € | {r.columnas_totales} | {r.coste_total:.2f} € | {r.dobles} | {r.triples} | {r.prob_modelo_13plus:.2%} | {r.marcas} |")
    lines += ["", "Secuencia completa de signos del sistema múltiple (1–15; una marca es sencillo, dos son doble, tres son triple):", ""]
    for r in tickets.itertuples(index=False):
        lines.append(f"- **{r.modelo}, {r.presupuesto} €:** `{r.marcas_por_partido}`. Incluye {r.columnas_complementarias} columnas sencillas complementarias.")
    lines += ["", "## Alcance", "",
              "La fila de signo más probable no equivale a una apuesta con valor esperado: para eso habría que contrastar probabilidades contra cuotas de la jornada. En Segunda, Ceuta es un equipo nuevo para el historial y el modelo lo acerca a la media por regularización; sus estimaciones son especialmente inciertas. Esta tabla usa 15 signos 1-X-2, no un boleto oficial de 14 signos más marcador exacto del Pleno.", "",
              f"CSV probabilidades: `{OUT_PRED.relative_to(ROOT)}`. Sistemas: `{OUT_TICKETS.relative_to(ROOT)}`. Todas las columnas: `{OUT_COLUMNS.relative_to(ROOT)}`."]
    OUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUT_REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(predictions.to_string(index=False))
    print(tickets[["modelo", "presupuesto", "columnas_totales", "coste_total", "dobles", "triples", "prob_modelo_13plus", "marcas", "marcas_por_partido"]].to_string(index=False))
    print(f"\nInforme: {OUT_REPORT}")


if __name__ == "__main__":
    main()
