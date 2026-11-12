"""Evaluación walk-forward del arnés v3. Ejecutar desde la raíz del proyecto."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src/laliga"))
sys.path.insert(0, str(ROOT / "src/laliga/v3"))
import evaluar_historico_sp1_sp2 as ev  # noqa: E402
import candidatos_v3 as cv  # noqa: E402
import modelo_base as common  # noqa: E402

OUT = ROOT / "data/laliga/v3"
KEYS = ["kickoff", "division", "home_key", "away_key"]
BASE = "Ensamble v1 + Elo2 + XGB + DC"
SELECTION = [f"{i:02d}-{i+1:02d}" for i in range(9, 21)]
CONFIRM = [f"{i:02d}-{i+1:02d}" for i in range(21, 26)]


def loss(p: np.ndarray, y: np.ndarray) -> float:
    return float(-np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1)).mean())


def bootstrap(delta: np.ndarray, n: int = 5000, seed: int = 20261112) -> tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    ix = rng.integers(0, len(delta), size=(n, len(delta)))
    vals = delta[ix].mean(axis=1)
    return float(delta.mean()), float(np.quantile(vals, .025)), float(np.quantile(vals, .975))


def bootstrap_partidos(p: np.ndarray, base: np.ndarray, y: np.ndarray, seasons: np.ndarray,
                       selected: list[str], n: int = 2000, seed: int = 20261113) -> tuple[float, float, float]:
    """Bootstrap pareado por temporada, remuestreando partidos dentro de cada temporada."""
    rng = np.random.default_rng(seed)
    groups = [np.flatnonzero(seasons == s) for s in selected if np.any(seasons == s)]
    observed = np.mean([loss(p[ix], y[ix])-loss(base[ix], y[ix]) for ix in groups])
    draws = np.empty(n)
    for b in range(n):
        ds = []
        for ix in groups:
            sample = rng.choice(ix, size=len(ix), replace=True)
            ds.append(loss(p[sample], y[sample])-loss(base[sample], y[sample]))
        draws[b] = np.mean(ds)
    return float(observed), float(np.quantile(draws,.025)), float(np.quantile(draws,.975))


def load() -> tuple[pd.DataFrame, dict[str, np.ndarray]]:
    pred = pd.read_csv(ROOT / "data/laliga/v2/predicciones_v2_walk_forward.csv", parse_dates=["kickoff"])
    matches = ev.load_spain()
    df = matches.merge(pred, on=KEYS + ["season", "target"], validate="one_to_one")
    # Football-Data: recuperar tiros explícitamente; ev.load_spain los omite de su usecols.
    shot_frames = []
    for season in ev.SEASONS:
        for division in ("SP1", "SP2"):
            path = ev.input_path(division, season)
            raw = pd.read_csv(path, encoding="latin-1", usecols=lambda c: c in {
                "Date", "Time", "HomeTeam", "AwayTeam", "HS", "AS", "HST", "AST"})
            if not {"Date", "HomeTeam", "AwayTeam"}.issubset(raw.columns):
                continue
            date = pd.to_datetime(raw["Date"], dayfirst=True, errors="coerce")
            time = raw["Time"].fillna("12:00").astype(str).str.slice(0, 8) if "Time" in raw else "12:00"
            raw["kickoff"] = pd.to_datetime(date.dt.strftime("%Y-%m-%d") + " " + time, errors="coerce")
            raw["division"] = division
            raw["home_key"] = "spain:" + raw.HomeTeam.map(common.team_key)
            raw["away_key"] = "spain:" + raw.AwayTeam.map(common.team_key)
            shot_frames.append(raw[KEYS + [c for c in ("HS", "AS", "HST", "AST") if c in raw]])
    if shot_frames:
        shots = pd.concat(shot_frames, ignore_index=True).drop_duplicates(KEYS)
        df = df.merge(shots, on=KEYS, how="left", validate="one_to_one")
    pcols = [c for c in pred if c.endswith("|p_1")]
    models = {}
    for col in pcols:
        name = col[:-4]
        cols = [f"{name}|p_{s}" for s in "1X2"]
        models[name] = cv.normalizar(df[cols].to_numpy(float))
    models["v2"] = models[BASE]
    return df, models


def run(candidates: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    # El stacking obtiene por sí mismo todas las fuentes posibles, con caché por candidato.
    if "stacking" in candidates:
        candidates = list(dict.fromkeys(["descanso", "rating", "proxy_xg", "todas_features", "bivar_poisson", "dc", "calibracion"] + candidates))
    elif any(c in candidates for c in ("proxy_xg", "todas_features")) and "rating" not in candidates:
        candidates = ["rating"] + candidates
    OUT.mkdir(parents=True, exist_ok=True)
    chosen_configs: dict[str, dict] = {}
    df, models = load()
    frames = {"descanso": cv.descanso_features(df), "rating": cv.rating_features(df),
              "proxy_xg": cv.rating_features(df, shot_weight=True)}
    frames["todas_features"] = frames["descanso"].merge(
        frames["rating"], on=KEYS, validate="one_to_one",
        suffixes=("", "_rating"))
    feats = {k: df[KEYS].merge(v, on=KEYS, validate="one_to_one") for k, v in frames.items()}
    all_preds: dict[str, np.ndarray] = {"v2": models["v2"]}
    y = df.target.to_numpy(int); si = df.season.map({s: i for i, s in enumerate(ev.SEASONS)}).to_numpy()
    for name in candidates:
        cache = OUT / f"predicciones_residuales_{name}.csv"
        if name not in ("stacking", "rating", "bivar_poisson") and cache.exists():
            saved = pd.read_csv(cache, parse_dates=["kickoff"])
            if len(saved) == len(df) and saved[KEYS].equals(df[KEYS].reset_index(drop=True)):
                all_preds[name] = cv.normalizar(saved[[f"p_{s}" for s in "1X2"]].to_numpy(float))
                continue
        p = np.full((len(df), 3), np.nan)
        if name == "dc":
            dc = pd.read_csv(ROOT / "data/laliga/predicciones_poisson_sp1_sp2_walk_forward.csv", parse_dates=["kickoff"])
            dc = df[KEYS].merge(dc, on=KEYS, validate="one_to_one")
            p = cv.normalizar(dc[["p_1_dc", "p_X_dc", "p_2_dc"]].to_numpy(float))
        elif name in ("descanso", "rating", "proxy_xg", "todas_features"):
            if name == "rating":
                # Selección temporal de retención y regresión estival usando solo 09/10–20/21.
                grid = [(r, s) for r in (0.90, 0.94, 0.97) for s in (0.0, 0.3, 0.5)]
                scores, pred_grid = [], []
                for retention, summer in grid:
                    ff = cv.rating_features(df, retention=retention, summer_regression=summer)
                    pp = np.full((len(df), 3), np.nan)
                    pp[si == 1] = models["v2"][si == 1]
                    for j in range(2, len(ev.SEASONS)):
                        trj, tej = (si >= 1) & (si < j), si == j
                        pp[tej] = cv.residual_probs(models["v2"], ff, y[trj], trj, tej)
                    sel = np.isin(df.season.to_numpy(), SELECTION)
                    scores.append(loss(pp[sel], y[sel])); pred_grid.append(pp)
                best_idx = int(np.argmin(scores)); best = grid[best_idx]
                p = pred_grid[best_idx]
                chosen_configs[name] = {"retention": best[0], "summer_regression": best[1], "rejilla": grid}
                frames["rating_tuned"] = ff
            else:
                if name in ("proxy_xg", "todas_features") and "rating" in chosen_configs:
                    prm = chosen_configs["rating"]
                    tuned = cv.rating_features(df, shot_weight=(name == "proxy_xg"),
                                               retention=prm["retention"], summer_regression=prm["summer_regression"])
                    if name == "todas_features":
                        ff = frames["descanso"].merge(tuned, on=KEYS, validate="one_to_one")
                    else:
                        ff = tuned
                    feats[name] = df[KEYS].merge(ff, on=KEYS, validate="one_to_one")
                p[si == 1] = models["v2"][si == 1]
                for i in range(2, len(ev.SEASONS)):
                    tr, te = (si >= 1) & (si < i), si == i
                    p[te] = cv.residual_probs(models["v2"], feats[name], y[tr], tr, te)
        elif name == "bivar_poisson":
            r = frames["rating"]
            p[si == 1] = models["v2"][si == 1]
            shared_values = []
            for i in range(2, len(ev.SEASONS)):
                tr, te = (si >= 1) & (si < i), si == i
                rh, ra, shared = cv.fit_bivariate_rates(r[tr], r[te],
                    df.loc[tr, "home_goals"].to_numpy(float), df.loc[tr, "away_goals"].to_numpy(float))
                p[te] = cv.bivariate_poisson_probs(rh, ra, shared)
                shared_values.append(shared)
            chosen_configs[name] = {"lambda3_por_temporada": shared_values, "n_configuraciones": len(shared_values),
                                    "tipo": "Poisson bivariado con tasas Poisson estimadas en temporadas previas"}
        elif name == "calibracion":
            p[si == 1] = models["v2"][si == 1]
            for i in range(2, len(ev.SEASONS)):
                tr, te = (si >= 1) & (si < i), si == i
                for div in ("SP1", "SP2"):
                    a, b = tr & (df.division.to_numpy() == div), te & (df.division.to_numpy() == div)
                    if a.sum() >= 100: p[b] = cv.calibrate(models["v2"][b], cv.fit_temperature(models["v2"][a], y[a]))
                    else: p[b] = models["v2"][b]
        elif name == "stacking":
            # Predicciones OOS previas de los candidatos; regularización fija y sin selección en confirmación.
            sources = [models["v2"]] + [v for k, v in all_preds.items() if k != "v2"]
            for i in range(3, len(ev.SEASONS)):
                tr, te = (si >= 1) & (si < i), si == i
                x, complete = cv.stacking_design(sources)
                tr = tr & complete
                if tr.sum() == 0:
                    p[te] = models["v2"][te]
                    continue
                mdl = LogisticRegression(C=0.1, max_iter=200, solver="lbfgs")
                mdl.fit(x[tr], y[tr]); p[te] = mdl.predict_proba(x[te])
            # Primeras temporadas sin meta-entrenamiento: v2 como respaldo.
            p[np.isnan(p).any(axis=1)] = models["v2"][np.isnan(p).any(axis=1)]
        else:
            raise ValueError(f"Candidato desconocido: {name}")
        all_preds[name] = cv.normalizar(p)
        if name not in ("stacking", "rating", "bivar_poisson"):
            cached = df[KEYS].reset_index(drop=True).copy()
            for j, sign in enumerate("1X2"): cached[f"p_{sign}"] = all_preds[name][:, j]
            cached.to_csv(cache, index=False)

    # Calibración disponible como candidato independiente.
    rows = []
    seasons = df.season.to_numpy()
    for name, p in all_preds.items():
        if name == "v2": continue
        for season in ev.SEASONS[1:]:
            m = seasons == season; yy=y[m]; q=p[m]
            rows.append({"candidato": name, "season": season, "n": int(m.sum()), "log_loss": loss(q, yy),
                         "brier": float(np.square(q-np.eye(3)[yy]).sum(1).mean()), "acierto": float((q.argmax(1)==yy).mean())})
    metrics = pd.DataFrame(rows)
    metrics.to_csv(OUT / "metricas_v3_por_temporada.csv", index=False)
    pred_save = df[KEYS + ["season", "target"]].copy()
    for name, p in all_preds.items():
        for j, sign in enumerate("1X2"): pred_save[f"{name}|p_{sign}"] = p[:, j]
    pred_save.to_csv(OUT / "predicciones_v3_walk_forward.csv", index=False)

    # Mercado solo para comparación, siempre extraído después de generar modelos.
    market = ev.market_probabilities()
    market = df[KEYS + ["season", "HomeTeam", "AwayTeam"]].merge(
        market, left_on=["season", "division", "HomeTeam", "AwayTeam"],
        right_on=["season", "division", "home_team", "away_team"], how="left")
    mcols = ["m_1", "m_X", "m_2"]
    pm = market[mcols].to_numpy(float).copy() if set(mcols).issubset(market.columns) else None
    if pm is not None:
        valid_market = np.isfinite(pm).all(axis=1)
        pm[valid_market] = cv.normalizar(pm[valid_market])
    total_configs = len(candidates) + sum(len(v.get("rejilla", [])) + v.get("n_configuraciones", 0) for v in chosen_configs.values())
    report = ["# Evaluación v3", "", "Selección: 2009/10–2020/21. Confirmación prefijada: 2021/22–2025/26.",
              "Cuotas usadas únicamente como comparación de mercado. Understat encontrado: `understat_xg_per_team_match_2014-2020.csv`; cobertura parcial, no incorporado por falta de validación de claves.",
              "Proxy_xg usa HST/AST como señal de ataque cuando existen; si faltan, cae a los goles observados.",
              "Poisson bivariado: tasas de goles ajustadas por máxima verosimilitud en temporadas previas y lambda3 ajustada por verosimilitud de marcadores; no usa constantes de tasas prefijadas.",
              f"Configuraciones/candidatos evaluados en esta ejecución: {total_configs} (incluye rejilla de rating: {len(chosen_configs.get('rating', {}).get('rejilla', []))}).", ""]
    for name in candidates:
        t=metrics[metrics.candidato==name].set_index("season")
        for label, ss in (("selección", SELECTION), ("confirmación", CONFIRM)):
            ss=[s for s in ss if s in t.index]
            # Baseline loss computed directly from frozen v2 predictions.
            base_by={s:loss(models["v2"][seasons==s],y[seasons==s]) for s in ss}
            delta=np.array([t.loc[s,"log_loss"]-base_by[s] for s in ss])
            mean, lo, hi=bootstrap(delta, n=5000)
            block = bootstrap_partidos(all_preds[name], models["v2"], y, seasons, ss)
            report.append(f"## {name} — {label}\nDelta log loss (candidato−v2): {mean:+.5f}; IC95% bootstrap temporadas [{lo:+.5f}, {hi:+.5f}]; temporadas mejores: {(delta<0).sum()}/{len(delta)}.\nBootstrap pareado de partidos dentro de cada temporada: delta={block[0]:+.5f}; IC95% [{block[1]:+.5f}, {block[2]:+.5f}].")
            if label == "confirmación":
                sel = np.array([t.loc[s,"log_loss"]-loss(models["v2"][seasons==s],y[seasons==s]) for s in SELECTION if s in t.index])
                verdict = mean < 0 and hi < 0 and (delta < 0).sum() >= 4 and sel.mean() <= 0
                report.append("Veredicto prefijado: **supera a v2**" if verdict else "Veredicto prefijado: no supera a v2.")
        if pm is not None:
            mm=np.isfinite(pm).all(axis=1)
            report.append(f"Comparación mercado en partidos con cuotas disponibles: log loss v2={loss(models['v2'][mm],y[mm]):.5f}; mercado={loss(pm[mm],y[mm]):.5f}.")
            for label, ss in (("selección", SELECTION), ("confirmación", CONFIRM)):
                ix = mm & np.isin(seasons, ss)
                if ix.any():
                    report.append(f"Mercado — {label}: delta candidato−mercado={loss(all_preds[name][ix],y[ix])-loss(pm[ix],y[ix]):+.5f} log loss en los mismos partidos disponibles.")
    if chosen_configs:
        report.insert(5, f"Hiperparámetros elegidos solo con selección: {chosen_configs}.")
    (OUT / "resumen_v3.md").write_text("\n\n".join(report), encoding="utf-8")
    return metrics, pred_save


def main() -> None:
    ap=argparse.ArgumentParser()
    ap.add_argument("--candidato", choices=["descanso","rating","proxy_xg","todas_features","bivar_poisson","dc","calibracion","stacking"])
    ap.add_argument("--todos", action="store_true")
    a=ap.parse_args()
    names=["descanso","rating","proxy_xg","todas_features","bivar_poisson","dc","calibracion","stacking"] if a.todos else ([a.candidato] if a.candidato else None)
    if not names: ap.error("indica --candidato X o --todos")
    run(names)


if __name__ == "__main__": main()
