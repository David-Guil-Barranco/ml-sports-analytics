"""Entrena y evalúa un predictor walk-forward con todos los partidos disponibles.

Usa los libros all-euro-data de Football-Data (22 divisiones, 2021/22–2025/26).
Las cuotas se ignoran. Cada predicción usa solo resultados anteriores a la hora
de inicio; los partidos simultáneos se predicen antes de actualizar equipos.
"""
from __future__ import annotations

from pathlib import Path
import re
import unicodedata

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
BOOKS = ROOT / "data/quiniela/football_data"
MASTER = ROOT / "data/quiniela/historical_quiniela_master.csv"
PREDICTIONS = ROOT / "data/quiniela/predicciones_todos_partidos_walk_forward.csv"
METRICS = ROOT / "data/quiniela/evaluacion_todos_partidos.csv"
CARD_MATCHES = ROOT / "data/quiniela/cruce_quiniela_todos_partidos.csv"
COMPETITION_MAP = ROOT / "data/quiniela/mapeo_competiciones_verificado.csv"
ENRICHED_MASTER = ROOT / "data/quiniela/historical_quiniela_competition_enriched.csv"
REPORT = ROOT / "docs/quiniela/evaluacion_todos_partidos.md"
CLASS = {"H": 0, "D": 1, "A": 2}
SIGNS = np.array(["1", "X", "2"])
START_RATING = 1500.0
ELO_K = 20.0
GOAL_PRIOR = 1.35
FORM_HALF_LIFE_DAYS = 35.0
ELO_HALF_LIFE_DAYS = 365.0

# Normalización conservadora: no elimina sufijos B, U21, femenino o reservas.
ALIASES = {
    "man utd": "manchester united", "man united": "manchester united",
    "man city": "manchester city", "ath madrid": "atletico madrid",
    "ath bilbao": "athletic bilbao", "athletic club": "athletic bilbao",
    "la coruna": "deportivo la coruna",
    "racing santander": "racing santander", "racing de santander": "racing santander",
    "real oviedo": "real oviedo", "r oviedo": "real oviedo", "oviedo": "real oviedo",
    "alaves": "alaves", "espanyol": "espanyol", "espanol": "espanyol",
    "vallecano": "rayo vallecano",
}
COUNTRY_BY_DIVISION = {
    "E0": "england", "E1": "england", "E2": "england", "E3": "england", "EC": "england",
    "SC0": "scotland", "SC1": "scotland", "SC2": "scotland", "SC3": "scotland",
    "D1": "germany", "D2": "germany", "SP1": "spain", "SP2": "spain",
    "I1": "italy", "I2": "italy", "F1": "france", "F2": "france",
    "B1": "belgium", "N1": "netherlands", "P1": "portugal", "T1": "turkey", "G1": "greece",
}


def team_key(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    return ALIASES.get(text, text)


def quiniela_team_key(raw: object, canonical: object) -> str:
    """Use the curated senior-club name, but preserve reserve/youth/women teams."""
    raw_text = unicodedata.normalize("NFKD", str(raw)).encode("ascii", "ignore").decode().lower()
    raw_text = re.sub(r"[^a-z0-9]+", " ", raw_text).strip()
    distinct_team = re.search(
        r"(?:^|\s)(?:b|ii|iii|ath|femenino|fem|women|u\d{2}|juvenil|reserves?|academy)(?:$|\s)",
        raw_text,
    )
    if distinct_team:
        return team_key(raw)
    if pd.notna(canonical) and str(canonical).strip():
        return team_key(canonical)
    return team_key(raw)


def load_all_matches() -> pd.DataFrame:
    rows = []
    for path in sorted(BOOKS.glob("all-euro-data-*.xlsx")):
        season = path.stem.replace("all-euro-data-", "")
        book = pd.ExcelFile(path)
        for division in book.sheet_names:
            try:
                frame = pd.read_excel(path, sheet_name=division, usecols=lambda c: c in {
                    "Date", "Time", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"
                })
            except (ValueError, KeyError):
                continue
            required = {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"}
            if not required.issubset(frame.columns):
                continue
            frame = frame.dropna(subset=["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]).copy()
            if frame.empty:
                continue
            dates = pd.to_datetime(frame["Date"], errors="coerce", dayfirst=True)
            # Excel files use ISO dates in the recent archive; retry without dayfirst if needed.
            if dates.isna().any():
                dates = dates.fillna(pd.to_datetime(frame["Date"], errors="coerce"))
            if "Time" in frame:
                times = frame["Time"].fillna("12:00").astype(str).str.slice(0, 8)
                kickoff = pd.to_datetime(dates.dt.strftime("%Y-%m-%d") + " " + times, errors="coerce")
            else:
                kickoff = dates
            frame["kickoff"] = kickoff
            frame = frame.dropna(subset=["kickoff"])
            frame["home_goals"] = pd.to_numeric(frame["FTHG"], errors="coerce")
            frame["away_goals"] = pd.to_numeric(frame["FTAG"], errors="coerce")
            frame = frame.dropna(subset=["home_goals", "away_goals"])
            frame["target"] = np.select(
                [frame.home_goals > frame.away_goals, frame.home_goals == frame.away_goals],
                [0, 1], default=2,
            ).astype(int)
            for col in ("HomeTeam", "AwayTeam"):
                frame[col] = frame[col].astype(str).str.strip()
            frame["home_key"] = frame["HomeTeam"].map(team_key)
            frame["away_key"] = frame["AwayTeam"].map(team_key)
            frame["season"] = season
            frame["division"] = division.strip()
            country = COUNTRY_BY_DIVISION.get(division.strip(), division.strip().lower())
            frame["home_name_key"] = frame["home_key"]
            frame["away_name_key"] = frame["away_key"]
            # Prevent similarly named clubs in different countries from sharing state;
            # promoted/relegated clubs retain state across divisions in the same country.
            frame["home_key"] = country + ":" + frame["home_key"]
            frame["away_key"] = country + ":" + frame["away_key"]
            rows.append(frame[["kickoff", "season", "division", "HomeTeam", "AwayTeam",
                               "home_key", "away_key", "home_name_key", "away_name_key",
                               "home_goals", "away_goals", "target"]])
    if not rows:
        raise FileNotFoundError(f"No se encontraron partidos válidos en {BOOKS}")
    matches = pd.concat(rows, ignore_index=True)
    matches = matches.drop_duplicates(["kickoff", "division", "home_key", "away_key"])
    return matches.sort_values(["kickoff", "division", "home_key", "away_key"]).reset_index(drop=True)


def build_features(matches: pd.DataFrame) -> pd.DataFrame:
    """Feature snapshots before kickoff, with calendar-time decay and no same-time leakage."""
    matches = matches.copy()
    for col in ("home_xg", "away_xg"):
        if col not in matches:
            matches[col] = np.nan
        matches[col] = pd.to_numeric(matches[col], errors="coerce")
    teams: dict[str, dict[str, float]] = {}
    output = []

    def state(team: str, now: pd.Timestamp) -> dict[str, float]:
        s = teams.get(team)
        if s is None:
            return {"elo": START_RATING, "for": GOAL_PRIOR, "against": GOAL_PRIOR,
                    "points": 1.0, "n": 0.0, "last": now,
                    "xg_for": GOAL_PRIOR, "xg_against": GOAL_PRIOR, "xg_n": 0.0}
        days = max(0.0, (now - s["last"]).total_seconds() / 86400)
        decay = 0.5 ** (days / FORM_HALF_LIFE_DAYS)
        elo_decay = 0.5 ** (days / ELO_HALF_LIFE_DAYS)
        prior_n = 5.0
        xg_days = max(0.0, (now - s.get("xg_last", s["last"])).total_seconds() / 86400)
        xg_decay = 0.5 ** (xg_days / FORM_HALF_LIFE_DAYS)
        xg_n = s.get("xg_n", 0.0) * xg_decay
        return {
            "elo": START_RATING + (s["elo"] - START_RATING) * elo_decay,
            "for": (s["for"] * decay + prior_n * GOAL_PRIOR) / (s["n"] * decay + prior_n),
            "against": (s["against"] * decay + prior_n * GOAL_PRIOR) / (s["n"] * decay + prior_n),
            "points": (s["points"] * decay + prior_n) / (s["n"] * decay + prior_n),
            "n": s["n"] * decay,
            "xg_for": (s.get("xg_for", 0.0) * xg_decay + prior_n * GOAL_PRIOR) / (xg_n + prior_n),
            "xg_against": (s.get("xg_against", 0.0) * xg_decay + prior_n * GOAL_PRIOR) / (xg_n + prior_n),
            "xg_n": xg_n,
            "last": now,
        }

    # Predict every fixture at the same timestamp before updating any result at that timestamp.
    for kickoff, simultaneous in matches.groupby("kickoff", sort=True):
        staged = []
        for row in simultaneous.itertuples(index=False):
            hs, aws = state(row.home_key, kickoff), state(row.away_key, kickoff)
            elo_diff = hs["elo"] + 55.0 - aws["elo"]
            out = {
                "kickoff": kickoff, "season": row.season, "division": row.division,
                "home_team": row.HomeTeam, "away_team": row.AwayTeam,
                "home_key": row.home_key, "away_key": row.away_key,
                "home_name_key": row.home_name_key, "away_name_key": row.away_name_key,
                "target": row.target, "home_goals": row.home_goals, "away_goals": row.away_goals,
                "elo_signed": elo_diff / 400.0, "elo_abs": abs(elo_diff) / 400.0,
                "goal_edge": ((hs["for"] - aws["for"]) + (aws["against"] - hs["against"])) / 2.0,
                "form_edge": hs["points"] - aws["points"],
                "home_attack": hs["for"] - GOAL_PRIOR,
                "away_attack": aws["for"] - GOAL_PRIOR,
                "home_defence": hs["against"] - GOAL_PRIOR,
                "away_defence": aws["against"] - GOAL_PRIOR,
                "xg_edge": ((hs["xg_for"] - aws["xg_for"]) +
                            (aws["xg_against"] - hs["xg_against"])) / 2.0,
                "home_xg_attack": hs["xg_for"] - GOAL_PRIOR,
                "away_xg_attack": aws["xg_for"] - GOAL_PRIOR,
                "home_xg_defence": hs["xg_against"] - GOAL_PRIOR,
                "away_xg_defence": aws["xg_against"] - GOAL_PRIOR,
                "xg_experience": np.log1p(min(hs["xg_n"], aws["xg_n"])) / 3.0,
                "home_xg_appearances": hs["xg_n"], "away_xg_appearances": aws["xg_n"],
                "experience": np.log1p(min(hs["n"], aws["n"])) / 3.0,
                "home_team_appearances": hs["n"], "away_team_appearances": aws["n"],
            }
            output.append(out)
            staged.append(row)
        for row in staged:
            home, away = row.home_key, row.away_key
            hs = state(home, kickoff)
            aws = state(away, kickoff)
            expected = 1 / (1 + 10 ** (-(hs["elo"] + 55.0 - aws["elo"]) / 400.0))
            actual = 1.0 if row.target == 0 else 0.5 if row.target == 1 else 0.0
            change = ELO_K * (actual - expected)
            hp, ap = ((3.0, 0.0) if row.target == 0 else (0.0, 3.0) if row.target == 2 else (1.0, 1.0))
            # Store decayed sufficient statistics at this timestamp; the next state() applies elapsed-time shrinkage.
            for team, gf, ga, pts in ((home, row.home_goals, row.away_goals, hp),
                                      (away, row.away_goals, row.home_goals, ap)):
                old = teams.get(team)
                if old is None:
                    old = {"elo": START_RATING, "for": 0.0, "against": 0.0, "points": 0.0,
                           "n": 0.0, "last": kickoff, "xg_for": 0.0, "xg_against": 0.0,
                           "xg_n": 0.0, "xg_last": kickoff}
                days = max(0.0, (kickoff - old["last"]).total_seconds() / 86400)
                decay = 0.5 ** (days / FORM_HALF_LIFE_DAYS)
                elo_decay = 0.5 ** (days / ELO_HALF_LIFE_DAYS)
                rating = START_RATING + (old["elo"] - START_RATING) * elo_decay
                teams[team] = {
                    "elo": rating + (change if team == home else -change),
                    "for": old["for"] * decay + float(gf),
                    "against": old["against"] * decay + float(ga),
                    "points": old["points"] * decay + pts,
                    "n": old["n"] * decay + 1.0, "last": kickoff,
                    "xg_for": old.get("xg_for", 0.0),
                    "xg_against": old.get("xg_against", 0.0),
                    "xg_n": old.get("xg_n", 0.0),
                    "xg_last": old.get("xg_last", kickoff),
                }
            # xG is updated only after the fixture snapshot, so no same-match
            # xG can leak into its own pre-match features.
            if pd.notna(row.home_xg) and pd.notna(row.away_xg):
                for team, xgf, xga in ((home, row.home_xg, row.away_xg),
                                       (away, row.away_xg, row.home_xg)):
                    old = teams[team]
                    xg_days = max(0.0, (kickoff - old["xg_last"]).total_seconds() / 86400)
                    xg_decay = 0.5 ** (xg_days / FORM_HALF_LIFE_DAYS)
                    teams[team]["xg_for"] = old["xg_for"] * xg_decay + float(xgf)
                    teams[team]["xg_against"] = old["xg_against"] * xg_decay + float(xga)
                    teams[team]["xg_n"] = old["xg_n"] * xg_decay + 1.0
                    teams[team]["xg_last"] = kickoff
    return pd.DataFrame(output)


def fit_softmax(x: np.ndarray, y: np.ndarray, steps: int = 700) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mean = x[:, 1:].mean(axis=0)
    scale = x[:, 1:].std(axis=0)
    scale[scale < 1e-8] = 1.0
    z = np.column_stack([np.ones(len(x)), (x[:, 1:] - mean) / scale])
    weights = np.zeros((3, z.shape[1]))
    onehot = np.eye(3)[y]
    for step in range(steps):
        logits = np.clip(z @ weights.T, -30, 30)
        probs = np.exp(logits - logits.max(axis=1, keepdims=True))
        probs /= probs.sum(axis=1, keepdims=True)
        grad = (probs - onehot).T @ z / len(y)
        grad[:, 1:] += 0.015 * weights[:, 1:]
        weights -= (0.12 / (1 + step / 250)) * grad
    return weights, mean, scale


def predict(x: np.ndarray, fit: tuple[np.ndarray, np.ndarray, np.ndarray]) -> np.ndarray:
    w, mean, scale = fit
    z = np.column_stack([np.ones(len(x)), (x[:, 1:] - mean) / scale])
    logits = np.clip(z @ w.T, -30, 30)
    p = np.exp(logits - logits.max(axis=1, keepdims=True))
    return p / p.sum(axis=1, keepdims=True)


def main() -> None:
    matches = load_all_matches()
    features = build_features(matches)
    divisions = sorted(features.division.unique())
    # One-hot competition baselines; odds and post-match fields never enter X.
    div_matrix = np.column_stack([(features.division == d).to_numpy(float) for d in divisions])
    base_cols = ["elo_signed", "elo_abs", "goal_edge", "form_edge", "home_attack",
                 "away_attack", "home_defence", "away_defence", "experience"]
    X = np.column_stack([np.ones(len(features)), features[base_cols].to_numpy(float), div_matrix])
    seasons = sorted(features.season.unique())
    preds = []
    for season in seasons[1:]:
        train = features.season.lt(season).to_numpy()
        test = features.season.eq(season).to_numpy()
        if train.sum() < 500:
            continue
        y_train = features.loc[train, "target"].to_numpy(int)
        global_fit = fit_softmax(X[train], y_train)
        p_global = predict(X[test], global_fit)
        local_x = np.column_stack([np.ones(len(features)), features[base_cols].to_numpy(float)])
        p = np.zeros_like(p_global)
        test_positions = np.flatnonzero(test)
        test_divisions = features.loc[test, "division"].to_numpy()
        for division in np.unique(test_divisions):
            local_train = train & features.division.eq(division).to_numpy()
            local_test = test & features.division.eq(division).to_numpy()
            if int(local_train.sum()) >= 300:
                fitted = fit_softmax(local_x[local_train], features.loc[local_train, "target"].to_numpy(int))
                p[features.loc[test, "division"].to_numpy() == division] = predict(local_x[local_test], fitted)
            else:
                p[features.loc[test, "division"].to_numpy() == division] = p_global[
                    features.loc[test, "division"].to_numpy() == division
                ]
        part = features.loc[test].copy().reset_index(drop=True)
        # The global fit is the stronger all-match variant so far. Keep the
        # local estimate as a challenger, not as the default.
        part[["p_1", "p_X", "p_2"]] = p_global
        part[["p_1_competition", "p_X_competition", "p_2_competition"]] = p
        part["pick"] = SIGNS[p_global.argmax(axis=1)]
        preds.append(part)
        print(f"{season}: {len(part):,} predicciones walk-forward; ajuste local por competición cuando hay >=300 partidos previos")
    prediction_frame = pd.concat(preds, ignore_index=True)
    prediction_frame.to_csv(PREDICTIONS, index=False, date_format="%Y-%m-%d %H:%M:%S")

    results = []
    for season, group in prediction_frame.groupby("season", sort=True):
        y = group.target.to_numpy(int)
        p = np.clip(group[["p_1", "p_X", "p_2"]].to_numpy(float), 1e-12, 1)
        prior = features.loc[features.season.lt(season), "target"].value_counts(normalize=True).reindex(range(3), fill_value=0).to_numpy()
        prior = np.tile(prior, (len(y), 1))
        p_local = np.clip(group[["p_1_competition", "p_X_competition", "p_2_competition"]].to_numpy(float), 1e-12, 1)
        for name, q in (("Elo+forma temporal por competición", p),
                        ("Elo+forma temporal global", p),
                        ("frecuencias previas", prior)):
            if name == "Elo+forma temporal por competición":
                q = p_local
            results.append({"season": season, "model": name, "matches": len(y),
                            "accuracy": float((q.argmax(1) == y).mean()),
                            "log_loss": float(-np.log(np.clip(q[np.arange(len(y)), y], 1e-12, 1)).mean()),
                            "brier": float(np.square(q - np.eye(3)[y]).sum(1).mean())})
    metrics = pd.DataFrame(results)
    metrics.to_csv(METRICS, index=False)

    # Join Quiniela source games to the full results archive, then attach only
    # probabilities that were genuinely generated walk-forward.
    q = pd.read_csv(MASTER, encoding="utf-8-sig", low_memory=False)
    q = q[q.match_number.between(1, 14)].copy()
    q["date_key"] = pd.to_datetime(q.date, errors="coerce").dt.date
    q["home_name_key"] = [quiniela_team_key(raw, canon) for raw, canon in zip(q.home_team_raw, q.home_team_canonical)]
    q["away_name_key"] = [quiniela_team_key(raw, canon) for raw, canon in zip(q.away_team_raw, q.away_team_canonical)]
    ext = prediction_frame.copy()
    ext["date_key"] = pd.to_datetime(ext.kickoff).dt.date
    result_ix = matches.assign(date_key=pd.to_datetime(matches.kickoff).dt.date).set_index(
        ["date_key", "home_name_key", "away_name_key"]
    )[["division", "kickoff", "home_goals", "away_goals"]].rename(columns={
        "division": "competition_detected", "kickoff": "archive_kickoff",
        "home_goals": "archive_home_goals", "away_goals": "archive_away_goals",
    })
    joined = q.join(result_ix, on=["date_key", "home_name_key", "away_name_key"], how="left")
    prob_ix = ext.set_index(["date_key", "home_name_key", "away_name_key"])[
        ["target", "p_1", "p_X", "p_2", "p_1_competition", "p_X_competition", "p_2_competition", "pick"]
    ].rename(columns={"target": "external_target", "p_1": "external_p_1",
                      "p_X": "external_p_X", "p_2": "external_p_2", "pick": "external_pick",
                      "p_1_competition": "external_p_1_competition",
                      "p_X_competition": "external_p_X_competition",
                      "p_2_competition": "external_p_2_competition"})
    joined = joined.join(prob_ix, on=["date_key", "home_name_key", "away_name_key"], how="left")
    joined["matched_all_match_archive"] = joined["competition_detected"].notna()
    joined["result_agrees_archive"] = (
        joined["matched_all_match_archive"]
        & joined["home_goals"].eq(joined["archive_home_goals"])
        & joined["away_goals"].eq(joined["archive_away_goals"])
    )
    # A same-name/date collision with a conflicting score is not a verified match.
    joined["has_walk_forward_prediction"] = joined["external_p_1"].notna() & joined["result_agrees_archive"]
    joined.to_csv(CARD_MATCHES, index=False, date_format="%Y-%m-%d %H:%M:%S")
    verified_map = joined.loc[joined.result_agrees_archive, [
        "official_round_id", "season", "round_number", "match_number", "date",
        "home_team_raw", "away_team_raw", "home_team_canonical", "away_team_canonical",
        "official_sign", "home_goals", "away_goals", "competition_detected",
    ]].drop_duplicates()
    verified_map = verified_map.rename(columns={"competition_detected": "competition_inferred"})
    verified_map["mapping_basis"] = "fecha + nombres de equipo + marcador coincidente"
    verified_map.to_csv(COMPETITION_MAP, index=False, encoding="utf-8-sig")
    master_all = pd.read_csv(MASTER, encoding="utf-8-sig", low_memory=False)
    master_all["official_round_id"] = master_all["official_round_id"].astype(str)
    verified_map["official_round_id"] = verified_map["official_round_id"].astype(str)
    master_all = master_all.merge(
        verified_map[["official_round_id", "match_number", "competition_inferred"]],
        on=["official_round_id", "match_number"], how="left", validate="many_to_one",
    )
    master_all["competition_resolved"] = master_all["competition_inferred"].fillna(master_all["competition"])
    master_all.to_csv(ENRICHED_MASTER, index=False, encoding="utf-8-sig")

    summary = metrics[metrics.model.isin(("Elo+forma temporal por competición", "Elo+forma temporal global"))]
    n_cards = q.official_round_id.nunique()
    source_window = pd.to_datetime(q.date, errors="coerce").dt.year.ge(2021)
    in_window = joined.loc[source_window]
    covered_cards = int(in_window.groupby("official_round_id").has_walk_forward_prediction.sum().eq(14).sum())
    n_cards_window = int(in_window.official_round_id.nunique())
    coverage = float(in_window.matched_all_match_archive.mean())
    prediction_coverage = float(in_window.has_walk_forward_prediction.mean())
    legacy_path = ROOT / "data/quiniela/predicciones_walk_forward_14_signos.csv"
    legacy = pd.read_csv(legacy_path)
    joined["official_round_id"] = joined["official_round_id"].astype(str)
    legacy["official_round_id"] = legacy["official_round_id"].astype(str)
    overlap = joined[joined.has_walk_forward_prediction].merge(
        legacy[["official_round_id", "match_number", "p_1", "p_X", "p_2"]],
        on=["official_round_id", "match_number"], how="inner", suffixes=("_all", "_quiniela")
    )
    overlap_scores = []
    if len(overlap):
        y_overlap = overlap.external_target.astype(int).to_numpy()
        for name, cols in (
            ("Todos los partidos (global)", ["external_p_1", "external_p_X", "external_p_2"]),
            ("Todos los partidos (competición)", ["external_p_1_competition", "external_p_X_competition", "external_p_2_competition"]),
            ("Modelo Quiniela anterior", ["p_1", "p_X", "p_2"]),
        ):
            pp = np.clip(overlap[cols].to_numpy(float), 1e-12, 1)
            overlap_scores.append({
                "model": name, "matches": len(y_overlap),
                "accuracy": float((pp.argmax(1) == y_overlap).mean()),
                "log_loss": float(-np.log(pp[np.arange(len(y_overlap)), y_overlap]).mean()),
                "brier": float(np.square(pp - np.eye(3)[y_overlap]).sum(1).mean()),
            })
    overlap_metrics = pd.DataFrame(overlap_scores)
    lines = [
        "# Predicción walk-forward con todos los partidos disponibles", "",
        "## Qué se evaluó", "",
        f"Se leyeron {len(matches):,} partidos con marcador final de Football-Data en {len(seasons)} temporadas y {len(divisions)} divisiones (libros all-euro-data, 2021/22–2025/26). Se generaron {len(prediction_frame):,} predicciones fuera de muestra: cada temporada se predice con un modelo ajustado solo con temporadas anteriores. Las cuotas se excluyen de las variables.", "",
        "Las predicciones se hacen antes del inicio. Para partidos con el mismo día y hora, se calculan todas las probabilidades antes de actualizar cualquier equipo con esos resultados. Ataque, defensa y puntos recientes decaen por tiempo de calendario (vida media de 35 días); Elo vuelve gradualmente a 1500 con vida media de 365 días.", "",
        "## Resultados por temporada", "",
        "| Temporada | Variante | Partidos | Acierto | Log loss ↓ | Brier ↓ |", "|---|---|---:|---:|---:|---:|",
    ]
    for row in summary.itertuples():
        lines.append(f"| {row.season} | {row.model.replace('Elo+forma temporal ', '')} | {row.matches} | {row.accuracy:.1%} | {row.log_loss:.4f} | {row.brier:.4f} |")
    lines += ["", "## Comparación justa en partidos de Quiniela enlazados", "",
              "Para evitar comparar muestras distintas, se evaluaron las mismas filas enlazadas con probabilidades de este sistema y con el predictor anterior de Quiniela.", "",
              "| Modelo | Partidos comunes | Acierto | Log loss ↓ | Brier ↓ |", "|---|---:|---:|---:|---:|"]
    for row in overlap_metrics.itertuples(index=False):
        lines.append(f"| {row.model} | {row.matches} | {row.accuracy:.1%} | {row.log_loss:.4f} | {row.brier:.4f} |")
    lines += ["", "## Cruce con las tarjetas históricas", "",
        f"En las temporadas 2021/22–2025/26, el cruce conservador por fecha y nombres originales encuentra una competición del archivo europeo para {coverage:.1%} de las filas. Solo se consideran partidos verificados si los marcadores también coinciden; hay predicción walk-forward verificada para {prediction_coverage:.1%}; {covered_cards}/{n_cards_window} tarjetas completas quedan cubiertas por el archivo y la evaluación temporal. El porcentaje menor se explica porque La Quiniela incluye copas, selecciones, ligas y temporadas fuera del archivo local. No se fusionan automáticamente nombres que el maestro haya colapsado (por ejemplo, reservas o filiales); los no emparejados quedan explícitos para revisión.", "",
              "## Límites", "",
              "Los libros abarcan 22 divisiones de ligas nacionales, no todas las competiciones de Copa, selecciones, fútbol femenino o categorías inferiores. En partidos entre equipos de divisiones distintas, el rating global no tiene una escala interliga robusta; el log loss por separado de cada división y la cobertura del cruce deben guiar el siguiente ajuste. Este backtest demuestra capacidad de evaluación con partidos no incluidos en Quiniela, no rentabilidad ni un 13+ garantizado.", "",
              f"El mapa de competiciones verificadas, separado del CSV fuente, está en `{COMPETITION_MAP.relative_to(ROOT)}` y el maestro derivado que añade `competition_resolved` está en `{ENRICHED_MASTER.relative_to(ROOT)}`; no se sobrescribe el original. Archivos: `{PREDICTIONS.relative_to(ROOT)}`, `{METRICS.relative_to(ROOT)}`, `{CARD_MATCHES.relative_to(ROOT)}`."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(metrics.to_string(index=False))
    print("\nMisma muestra de partidos cruzados:")
    print(overlap_metrics.to_string(index=False))
    print(f"Cruce tarjetas: {coverage:.1%}; completas {covered_cards}/{n_cards}")
    print(f"Informe: {REPORT}")


if __name__ == "__main__":
    main()
