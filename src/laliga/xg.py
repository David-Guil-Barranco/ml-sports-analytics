"""Load and attach historical match xG without mixing providers silently.

The bundled Understat team-match archive covers La Liga from 2014/15 to
2019/20. Football-Data HxG/AxG columns are retained under their own source
label and are not substituted into Understat backtests.
"""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
UNDERSTAT_FILE = ROOT / "data/laliga/understat_xg_per_team_match_2014-2020.csv"

sys.path.insert(0, str(ROOT / "src/quiniela"))
import modelo_todos_partidos as common  # noqa: E402

XG_TEAM_ALIASES = {
    "celta": "celta vigo", "sociedad": "real sociedad",
    "la coruna": "deportivo la coruna", "valladolid": "real valladolid",
    "betis": "real betis", "sp gijon": "sporting gijon", "huesca": "sd huesca",
}


def xg_team_key(value: object) -> str:
    key = common.team_key(value)
    return XG_TEAM_ALIASES.get(key, key)


def attach_understat(matches: pd.DataFrame) -> pd.DataFrame:
    """Attach Understat xG to exact SP1 fixtures using date, team and score."""
    out = matches.copy()
    out["home_xg"] = np.nan
    out["away_xg"] = np.nan
    out["xg_source"] = ""
    if not UNDERSTAT_FILE.exists() or out.empty:
        return out

    raw = pd.read_csv(UNDERSTAT_FILE)
    raw = raw[raw.league.eq("La_liga")].copy()
    raw["match_day"] = pd.to_datetime(raw.date, errors="coerce").dt.normalize()
    raw["scored"] = pd.to_numeric(raw.scored, errors="coerce")
    raw["missed"] = pd.to_numeric(raw.missed, errors="coerce")
    raw["team_key"] = raw.team.map(xg_team_key)
    out["match_day"] = pd.to_datetime(out.kickoff, errors="coerce").dt.normalize()
    out["home_name_key"] = out.home_name_key.map(xg_team_key)
    out["away_name_key"] = out.away_name_key.map(xg_team_key)
    out["home_goals"] = pd.to_numeric(out.home_goals, errors="coerce")
    out["away_goals"] = pd.to_numeric(out.away_goals, errors="coerce")

    # Understat stores one row per team. Match by club, side and date with a
    # one-day tolerance (some archives use UTC while Football-Data uses local
    # dates). Exact score agreement breaks ties but never gates an otherwise
    # unique fixture match.
    for side, ha, team_col, gf_col, ga_col, xg_col in (
        ("home", "h", "home_name_key", "home_goals", "away_goals", "home_xg"),
        ("away", "a", "away_name_key", "away_goals", "home_goals", "away_xg"),
    ):
        team_rows = raw[raw.h_a.eq(ha)][["match_day", "team_key", "scored", "missed", "xG"]].copy()
        if team_rows.duplicated(["match_day", "team_key"]).any():
            raise ValueError("Understat contiene más de un registro por equipo y día; unión ambigua")
        candidates = out.index[out.division.eq("SP1")]
        left = out.loc[candidates, ["match_day", team_col, gf_col, ga_col]].reset_index(names="_match_index")
        options = []
        for offset in (-1, 0, 1):
            shifted = left.copy()
            shifted["lookup_day"] = shifted.match_day + pd.to_timedelta(offset, unit="D")
            found = shifted.merge(team_rows, left_on=["lookup_day", team_col],
                                  right_on=["match_day", "team_key"], how="inner")
            if not found.empty:
                found["date_distance"] = offset
                found["score_agrees"] = (found[gf_col].eq(found.scored) & found[ga_col].eq(found.missed)).astype(int)
                options.append(found)
        if not options:
            continue
        merged = pd.concat(options, ignore_index=True)
        merged["date_distance"] = merged.date_distance.abs()
        merged = merged.sort_values(["score_agrees", "date_distance"], ascending=[False, True])
        merged = merged.drop_duplicates("_match_index", keep="first")
        out.loc[merged["_match_index"].to_numpy(int), xg_col] = pd.to_numeric(merged["xG"], errors="coerce").to_numpy()

    paired = out.home_xg.notna() & out.away_xg.notna()
    out.loc[paired, "xg_source"] = "Understat"
    return out.drop(columns="match_day")


def attach_footballdata_xg(matches: pd.DataFrame) -> pd.DataFrame:
    """Use HxG/AxG only when present in fixture input and label the provider."""
    out = matches.copy()
    for col in ("home_xg", "away_xg"):
        if col not in out:
            out[col] = np.nan
    if "HxG" in out and "AxG" in out:
        h, a = pd.to_numeric(out.HxG, errors="coerce"), pd.to_numeric(out.AxG, errors="coerce")
        has = h.notna() & a.notna()
        out.loc[has, "home_xg"] = h[has]
        out.loc[has, "away_xg"] = a[has]
        out.loc[has, "xg_source"] = "Football-Data HxG/AxG"
    return out

