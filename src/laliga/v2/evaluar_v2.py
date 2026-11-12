"""Evaluación walk-forward de las variantes v2 frente al modelo v1 congelado.

Mismo protocolo que evaluar_historico_sp1_sp2.py: cada temporada 2009/10-2025/26 se predice con
modelos ajustados solo con temporadas anteriores. Sin cuotas. No modifica ningún artefacto de v1.

Uso (desde la raíz):  python src/laliga/v2/evaluar_v2.py [--tuning]
Los hiperparámetros del Elo v2 se eligen SOLO con temporadas 2009/10-2015/16 (índices 1-7); las
temporadas 2016/17-2025/26 son por tanto totalmente ciegas para esa elección.
"""
from __future__ import annotations

import json
import sys
import warnings
from dataclasses import asdict
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src/laliga"))
sys.path.insert(0, str(ROOT / "src/laliga/v2"))
import modelo_base as common  # noqa: E402
import evaluar_historico_sp1_sp2 as ev  # noqa: E402
import elo_v2  # noqa: E402

OUT = ROOT / "data/laliga/v2"
PARAMS_JSON = OUT / "params_elo_v2.json"
REPORT_DATA = OUT / "predicciones_v2_walk_forward.csv"
SEASONS = ev.SEASONS
V1_FEATURES = ev.FEATURES
TUNING_MAX_IDX = 7
KEYS = ["kickoff", "division", "home_key", "away_key"]


def v2_features(base_cols=V1_FEATURES):
    """Variables v1 con el Elo sustituido por el Elo v2, más la ventaja de local por equipo."""
    cols = [c for c in base_cols if c not in ("elo_signed", "elo_abs")]
    return ["elo2_signed", "elo2_abs", "hfa_edge"] + cols


def design(df, cols):
    div = np.column_stack([(df.division == d).to_numpy(float) for d in ("SP1", "SP2")])
    return np.column_stack([np.ones(len(df)), df[cols].to_numpy(float), div])


def wf_softmax(df, cols, idxs):
    """Softmax multinomial walk-forward (misma función de ajuste que v1)."""
    x = design(df, cols)
    out = np.full((len(df), 3), np.nan)
    for i in idxs:
        tr, te = (df.season_index < i).to_numpy(), (df.season_index == i).to_numpy()
        fit = common.fit_softmax(x[tr], df.target.to_numpy(int)[tr])
        out[te] = common.predict(x[te], fit)
    return out


def logloss(p, y):
    return float(-np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1)).mean())


def tuning(matches, max_new=None):
    """Búsqueda en rejilla reanudable: guarda cada configuración en tuning_elo_v2.csv."""
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "tuning_elo_v2.csv"
    rows = pd.read_csv(path).to_dict("records") if path.exists() else []
    hechos = {(int(r["k"]), float(r["lam"]), bool(r["margen"])) for r in rows}
    nuevos = 0
    for k, lam, margen in product((12, 16, 20, 28), (0.0, 0.1, 0.2, 0.35), (True,)):
        if (k, lam, margen) in hechos:
            continue
        if max_new is not None and nuevos >= max_new:
            return None
        prm = elo_v2.ParamsElo(k=k, lam=lam, margen=margen)
        e = elo_v2.build_elo_v2(matches, prm)
        df = matches.merge(e, on=KEYS)
        df = df.assign(season_index=df.season.map({s: i for i, s in enumerate(SEASONS)}))
        p = wf_softmax(df, ["elo2_signed", "elo2_abs"], range(1, TUNING_MAX_IDX + 1))
        m = df.season_index.between(1, TUNING_MAX_IDX).to_numpy()
        rows.append({**asdict(prm), "ll": logloss(p[m], df.target.to_numpy(int)[m])})
        pd.DataFrame(rows).to_csv(path, index=False)
        nuevos += 1
        print(rows[-1], flush=True)
    best = min(rows, key=lambda r: r["ll"])
    best = {k: (bool(v) if k == "margen" else v) for k, v in best.items() if k != "ll"}
    PARAMS_JSON.write_text(json.dumps(best, indent=1))
    return elo_v2.ParamsElo(**best)


# ---------- recalibración (temperatura + sesgo por clase, por división) ----------
def fit_recal(p, y):
    lp = np.log(np.clip(p, 1e-9, 1))

    def loss(th):
        z = lp * th[0] + np.array([0.0, th[1], th[2]])
        z = z - z.max(1, keepdims=True)
        q = np.exp(z)
        q /= q.sum(1, keepdims=True)
        return -np.log(q[np.arange(len(y)), y]).mean() + 0.01 * (th[1] ** 2 + th[2] ** 2 + (th[0] - 1) ** 2)

    return minimize(loss, [1.0, 0.0, 0.0], method="Nelder-Mead").x


def apply_recal(p, th):
    z = np.log(np.clip(p, 1e-9, 1)) * th[0] + np.array([0.0, th[1], th[2]])
    z -= z.max(1, keepdims=True)
    q = np.exp(z)
    return q / q.sum(1, keepdims=True)


def wf_recal(df, p, idxs, min_prior=3):
    out = p.copy()
    for i in idxs:
        te = (df.season_index == i).to_numpy()
        for d in ("SP1", "SP2"):
            tr = ((df.season_index < i) & (df.season_index >= 1) & (df.division == d)).to_numpy()
            if len(set(df.season_index[tr])) < min_prior:
                continue
            th = fit_recal(p[tr], df.target.to_numpy(int)[tr])
            m = te & (df.division == d).to_numpy()
            out[m] = apply_recal(p[m], th)
    return out


def wf_xgb(df, cols, idxs):
    from xgboost import XGBClassifier
    x = design(df, cols)[:, 1:]
    y = df.target.to_numpy(int)
    out = np.full((len(df), 3), np.nan)
    for i in idxs:
        tr, te = (df.season_index < i).to_numpy(), (df.season_index == i).to_numpy()
        mdl = XGBClassifier(n_estimators=150, max_depth=2, learning_rate=0.03, subsample=0.8,
                            colsample_bytree=0.8, min_child_weight=20, reg_lambda=5.0,
                            objective="multi:softprob", random_state=0, n_jobs=2)
        mdl.fit(x[tr], y[tr])
        out[te] = mdl.predict_proba(x[te])
    return out


def logmean(*ps, w=None):
    w = np.ones(len(ps)) / len(ps) if w is None else np.asarray(w)
    z = sum(wi * np.log(np.clip(p, 1e-9, 1)) for wi, p in zip(w, ps))
    z = z - z.max(1, keepdims=True)
    q = np.exp(z)
    return q / q.sum(1, keepdims=True)


def season_table(df, preds):
    rows = []
    y_all = df.target.to_numpy(int)
    for name, p in preds.items():
        for (s, d), g in df.groupby(["season", "division"]):
            idx = g.index.to_numpy()
            y = y_all[idx]
            q = p[idx]
            rows.append({"model": name, "season": s, "division": d, "n": len(idx),
                         "acc": float((q.argmax(1) == y).mean()), "ll": logloss(q, y),
                         "brier": float(np.square(q - np.eye(3)[y]).sum(1).mean())})
    return pd.DataFrame(rows)


def boot_diff(tab, model, base, division=None, seasons=None, n_boot=5000, seed=0):
    """Diferencia de log loss (modelo - base), bootstrap por temporada. Negativo = mejora."""
    t = tab if division is None else tab[tab.division == division]
    if seasons is not None:
        t = t[t.season.isin(seasons)]
    a = t[t.model == model].groupby("season").apply(lambda g: np.average(g.ll, weights=g.n))
    b = t[t.model == base].groupby("season").apply(lambda g: np.average(g.ll, weights=g.n))
    w = t[t.model == base].groupby("season").n.sum().to_numpy(float)
    d = (a - b).to_numpy()
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(n_boot):
        ix = rng.integers(0, len(d), len(d))
        bs.append(np.average(d[ix], weights=w[ix]))
    return float(np.average(d, weights=w)), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)), int((d < 0).sum()), len(d)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    matches = ev.load_spain()
    if "--tuning" in sys.argv:
        prm = tuning(matches, max_new=7)
        if prm is None:
            print("Tuning incompleto: vuelve a lanzar con --tuning hasta que termine.")
            return
    else:
        prm = elo_v2.ParamsElo(**json.loads(PARAMS_JSON.read_text()))
    print("Parámetros Elo v2:", prm)
    e = elo_v2.build_elo_v2(matches, prm)
    f1 = common.build_features(matches)
    df = f1.merge(e, on=KEYS)
    df["season_index"] = df.season.map({s: i for i, s in enumerate(SEASONS)})
    idxs = range(1, len(SEASONS))
    df = df.reset_index(drop=True)
    cols2 = v2_features()

    # v1 y Poisson/Dixon-Coles ya generados (artefactos congelados; solo lectura)
    v1 = pd.read_csv(ROOT / "data/laliga/predicciones_sp1_sp2_walk_forward.csv", parse_dates=["kickoff"])
    dc = pd.read_csv(ROOT / "data/laliga/predicciones_poisson_sp1_sp2_walk_forward.csv", parse_dates=["kickoff"])
    df = df.merge(v1[KEYS + ["p_1", "p_X", "p_2"]], on=KEYS, how="left")
    df = df.merge(dc[KEYS + ["p_1_dc", "p_X_dc", "p_2_dc"]], on=KEYS, how="left")
    assert df.loc[df.season_index >= 1, ["p_1", "p_1_dc"]].notna().all().all(), "no casan las claves con v1/DC"
    p_v1 = df[["p_1", "p_X", "p_2"]].to_numpy()
    p_dc = df[["p_1_dc", "p_X_dc", "p_2_dc"]].to_numpy()
    y = df.target.to_numpy(int)

    preds = {"v1 (congelado)": p_v1}
    p_v1_re = wf_softmax(df, V1_FEATURES, idxs)
    print("Control: |v1 recomputado - v1 CSV| máx =", np.nanmax(np.abs(p_v1_re - p_v1)))
    preds["Elo2 + forma/goles (softmax)"] = (pA := wf_softmax(df, cols2, idxs))
    preds["Elo2 solo Elo (softmax)"] = wf_softmax(df, ["elo2_signed", "elo2_abs"], idxs)
    preds["v1 + recalibración por división"] = wf_recal(df, p_v1, idxs)
    preds["Elo2 + recalibración por división"] = wf_recal(df, pA, idxs)
    preds["XGBoost (variables v2)"] = (pX := wf_xgb(df, cols2, idxs))
    preds["Ensamble v1 + DC"] = logmean(p_v1, p_dc)
    preds["Ensamble Elo2 + DC"] = logmean(pA, p_dc)
    preds["Ensamble Elo2 + XGB + DC"] = logmean(pA, pX, p_dc)
    preds["Ensamble v1 + Elo2 + XGB + DC"] = logmean(p_v1, pA, pX, p_dc)

    keep = (df.season_index >= 1).to_numpy()  # 2008/09 solo sirve de calentamiento
    df = df[keep].reset_index(drop=True)
    preds = {n: p[keep] for n, p in preds.items()}
    y = df.target.to_numpy(int)
    tab = season_table(df, preds)
    tab.to_csv(OUT / "metricas_v2_por_temporada.csv", index=False)
    save = df[KEYS + ["season", "division", "target"]].copy()
    for n, p in preds.items():
        for j, s in enumerate("1X2"):
            save[f"{n}|p_{s}"] = p[:, j]
    save.to_csv(REPORT_DATA, index=False)

    lines = []
    allseasons = SEASONS[1:]
    blind = [s for i, s in enumerate(SEASONS) if i > TUNING_MAX_IDX]
    last3 = SEASONS[-3:]
    for label, ss in (("Todas (2009/10-2025/26)", allseasons), ("Ciegas al ajuste del Elo (2016/17-2025/26)", blind),
                      ("Últimas 3 (2023/24-2025/26)", last3)):
        for div in (None, "SP1", "SP2"):
            sub = df[df.season.isin(ss) & (True if div is None else df.division == div)]
            lines.append(f"\n### {label} - {'Total' if div is None else div} ({len(sub):,} partidos)\n")
            lines.append("| Modelo | Acierto | Log loss | Brier | Δ log loss vs v1 [IC95% bootstrap temporadas] | Temporadas mejores |")
            lines.append("|---|---:|---:|---:|---:|---:|")
            for n, p in preds.items():
                q, yy = p[sub.index], y[sub.index]
                dd = boot_diff(tab, n, "v1 (congelado)", div, ss) if n != "v1 (congelado)" else None
                dtxt = "-" if dd is None else f"{dd[0]:+.4f} [{dd[1]:+.4f}, {dd[2]:+.4f}]"
                btxt = "-" if dd is None else f"{dd[3]}/{dd[4]}"
                lines.append(f"| {n} | {(q.argmax(1) == yy).mean():.2%} | {logloss(q, yy):.4f} | "
                             f"{np.square(q - np.eye(3)[yy]).sum(1).mean():.4f} | {dtxt} | {btxt} |")
    (OUT / "resumen_v2.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
