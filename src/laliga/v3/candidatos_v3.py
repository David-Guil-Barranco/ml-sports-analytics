"""Candidatos experimentales con estados prepartido estrictamente temporales."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize, minimize_scalar


def normalizar(p: np.ndarray) -> np.ndarray:
    p = np.asarray(p, dtype=float)
    p = np.clip(p, 1e-9, None)
    return p / p.sum(axis=1, keepdims=True)


def logmean(*ps: np.ndarray) -> np.ndarray:
    z = np.mean([np.log(np.clip(p, 1e-9, 1.0)) for p in ps], axis=0)
    z -= z.max(axis=1, keepdims=True)
    return normalizar(np.exp(z))


def descanso_features(matches: pd.DataFrame) -> pd.DataFrame:
    """Descanso/carga, calculado antes de procesar simultáneamente cada kickoff."""
    state: dict[tuple[str, str], list[pd.Timestamp]] = {}
    rows = []
    for kick, group in matches.groupby("kickoff", sort=True):
        staged = []
        for r in group.itertuples():
            h = state.get((r.division, r.home_key), [])
            a = state.get((r.division, r.away_key), [])
            def vals(hist: list[pd.Timestamp]) -> tuple[float, float]:
                return (min((kick - hist[-1]).days, 90) if hist else 30.0,
                        float(sum((kick - d).days <= 14 for d in hist)))
            hd, hn = vals(h); ad, an = vals(a)
            day = pd.Timestamp(kick).dayofyear / 366.0
            rows.append({"kickoff": kick, "division": r.division, "home_key": r.home_key,
                         "away_key": r.away_key, "rest_edge": (hd-ad)/30,
                         "load14_edge": hn-an, "season_day": day})
            staged.append((r, h, a))
        for r, h, a in staged:
            state[(r.division, r.home_key)] = (h + [kick])[-12:]
            state[(r.division, r.away_key)] = (a + [kick])[-12:]
    return pd.DataFrame(rows)


def rating_features(matches: pd.DataFrame, shot_weight: bool = False, retention: float = 0.94,
                    summer_regression: float = 0.0) -> pd.DataFrame:
    """Ratings ataque/defensa exponenciales, local/visitante separados; sin resultado actual."""
    states: dict[tuple[str, str], tuple[np.ndarray, str]] = {}
    out = []
    for kick, group in matches.groupby("kickoff", sort=True):
        staged = []
        for r in group.itertuples():
            def get(team: str) -> np.ndarray:
                item = states.get((r.division, team))
                if item is None:
                    return np.ones(4, dtype=float)
                val, old_season = item
                return val * (1.0 - summer_regression) + summer_regression if old_season != r.season else val
            h, a = get(r.home_key), get(r.away_key)
            out.append({"kickoff": kick, "division": r.division, "home_key": r.home_key,
                        "away_key": r.away_key, "atk_edge": np.log(h[0]/a[1]),
                        "def_edge": np.log(a[3]/h[2])})
            if shot_weight:
                gh = getattr(r, "HST", np.nan); ga = getattr(r, "AST", np.nan)
                weight = 1.0
            else:
                gh, ga, weight = r.home_goals, r.away_goals, 1.0
            staged.append((r, h.copy(), a.copy(), float(gh) if pd.notna(gh) else r.home_goals,
                           float(ga) if pd.notna(ga) else r.away_goals, weight))
        for r, h, a, gh, ga, weight in staged:
            # Retención 0.94 por partido y actualización moderada del marcador/tiros a puerta.
            for x in (h, a): x *= retention
            h[0] += weight * (1-retention) * gh; h[2] += weight * (1-retention) * ga
            a[1] += weight * (1-retention) * gh; a[3] += weight * (1-retention) * ga
            states[(r.division, r.home_key)] = (np.maximum(h, 0.05), r.season)
            states[(r.division, r.away_key)] = (np.maximum(a, 0.05), r.season)
    return pd.DataFrame(out)


def residual_probs(p_v2: np.ndarray, features: pd.DataFrame, target: np.ndarray,
                   train: np.ndarray, test: np.ndarray, reg: float = 0.1) -> np.ndarray:
    """Ajusta logit(p_k)=logit_v2,k+x·W_k; clase 2 referencia, W=0 reproduce v2."""
    cols = [c for c in ("rest_edge", "load14_edge", "season_day", "atk_edge", "def_edge") if c in features]
    div = np.column_stack([(features.division == d).to_numpy(float) for d in ("SP1", "SP2")])
    x = np.column_stack([np.ones(len(features)), features[cols].fillna(0).to_numpy(float), div])
    y_train = np.asarray(target, dtype=int)
    base = normalizar(p_v2)
    x_train, x_test = x[train], x[test]
    lp = np.log(np.clip(base, 1e-9, 1.0))
    def loss(flat: np.ndarray) -> tuple[float, np.ndarray]:
        w = np.column_stack([flat.reshape(x.shape[1], 2), np.zeros(x.shape[1])])
        z=lp[train] + x_train @ w; z-=z.max(1,keepdims=True)
        q=np.exp(z); q/=q.sum(1,keepdims=True)
        diff=q.copy(); diff[np.arange(len(y_train)), y_train]-=1
        grad=x_train.T @ diff / len(y_train); grad[1:,:2]+=reg*w[1:,:2]
        return float(-np.log(np.clip(q[np.arange(len(y_train)),y_train],1e-12,1)).mean()+0.5*reg*(w[1:,:2]**2).sum()), grad[:,:2].ravel()
    fit=minimize(loss, np.zeros(x.shape[1]*2), jac=True, method="L-BFGS-B")
    w=np.column_stack([fit.x.reshape(x.shape[1],2), np.zeros(x.shape[1])])
    z=lp[test] + x_test @ w; z-=z.max(1,keepdims=True)
    return normalizar(np.exp(z))


def apply_residual(p_v2: np.ndarray, x: np.ndarray, weights: np.ndarray | None = None) -> np.ndarray:
    """Aplica correcciones logit; weights=None (W=0) devuelve exactamente p_v2 normalizada."""
    base = normalizar(p_v2)
    if weights is None or not np.any(weights):
        return base
    z = np.log(np.clip(base, 1e-9, 1.0)) + np.asarray(x) @ np.asarray(weights)
    z -= z.max(axis=1, keepdims=True)
    return normalizar(np.exp(z))


def stacking_design(sources: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """Log-probabilidades para meta-modelo y máscara de filas completamente disponibles."""
    blocks = [np.log(np.clip(np.asarray(p, dtype=float), 1e-8, 1.0)) for p in sources]
    x = np.concatenate(blocks, axis=1)
    return x, np.isfinite(x).all(axis=1)


def fit_temperature(p: np.ndarray, y: np.ndarray) -> float:
    lp=np.log(np.clip(p,1e-9,1))
    def loss(t: np.ndarray) -> float:
        z=lp/float(t[0]); z-=z.max(1,keepdims=True); q=normalizar(np.exp(z))
        return float(-np.log(np.clip(q[np.arange(len(y)),y],1e-12,1)).mean())
    return float(minimize(loss, [1.0], bounds=[(0.5,2.0)], method="L-BFGS-B").x[0])


def calibrate(p: np.ndarray, temperature: float) -> np.ndarray:
    z=np.log(np.clip(p,1e-9,1))/temperature; z-=z.max(1,keepdims=True)
    return normalizar(np.exp(z))


def bivariate_poisson_probs(home_rate: np.ndarray, away_rate: np.ndarray,
                            shared_rate: float = 0.0, max_goals: int = 12) -> np.ndarray:
    """1-X-2 de Poisson bivariado; cálculo vectorizado sobre partidos y marcadores."""
    from scipy.stats import poisson
    lh = np.clip(np.asarray(home_rate, dtype=float), 0.05, 5.0)
    la = np.clip(np.asarray(away_rate, dtype=float), 0.05, 5.0)
    shared = np.minimum(np.maximum(float(shared_rate), 0.0), np.minimum(lh, la) * 0.95)
    # El término compartido se cancela en la diferencia de goles; quedan X~Pois(lh-l3), Y~Pois(la-l3).
    xrate, yrate = lh-shared, la-shared
    k = np.arange(max_goals + 1)
    px, py = poisson.pmf(k[None, :], xrate[:, None]), poisson.pmf(k[None, :], yrate[:, None])
    joint = px[:, :, None] * py[:, None, :]
    lower = np.tril(np.ones((len(k), len(k)), dtype=bool), -1)
    upper = np.triu(np.ones((len(k), len(k)), dtype=bool), 1)
    out = np.column_stack([joint[:, lower].sum(1), np.diagonal(joint, axis1=1, axis2=2).sum(1), joint[:, upper].sum(1)])
    return normalizar(out)


def fit_bivariate_rates(train: pd.DataFrame, test: pd.DataFrame, train_y_home: np.ndarray,
                        train_y_away: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """GLM Poisson temporal para goles y lambda3 por verosimilitud exacta en datos previos."""
    from scipy.special import gammaln
    cols = ["atk_edge", "def_edge"]
    divtr = np.column_stack([(train.division == d).to_numpy(float) for d in ("SP1", "SP2")])
    divte = np.column_stack([(test.division == d).to_numpy(float) for d in ("SP1", "SP2")])
    xt = np.column_stack([np.ones(len(train)), train[cols].to_numpy(float), divtr])
    xe = np.column_stack([np.ones(len(test)), test[cols].to_numpy(float), divte])
    def fit_count(y: np.ndarray) -> np.ndarray:
        y = np.asarray(y, dtype=float)
        def objective(beta: np.ndarray) -> tuple[float, np.ndarray]:
            eta = np.clip(xt @ beta, -4, 3); rate = np.exp(eta)
            return float(np.mean(rate-y*eta+gammaln(y+1)) + 0.005*np.sum(beta[1:]**2)), xt.T @ (rate-y)/len(y) + np.r_[0., 0.01*beta[1:]]
        return minimize(objective, np.zeros(xt.shape[1]), jac=True, method="L-BFGS-B").x
    bh, ba = fit_count(train_y_home), fit_count(train_y_away)
    rh, ra = np.exp(np.clip(xe @ bh, -4, 3)), np.exp(np.clip(xe @ ba, -4, 3))
    # Selecciona el parámetro común solo con el bloque de entrenamiento temporal.
    # Para su verosimilitud usamos composición exacta de tres Poisson independientes.
    yh, ya = np.asarray(train_y_home, int), np.asarray(train_y_away, int)
    train_rh, train_ra = np.exp(np.clip(xt @ bh, -4, 3)), np.exp(np.clip(xt @ ba, -4, 3))
    upper = max(1e-4, float(min(train_rh.min(), train_ra.min()) * 0.95))
    def shared_loss(shared: float) -> float:
        lam = np.minimum(shared, np.minimum(train_rh, train_ra)*0.95)
        total = np.zeros(len(yh))
        for z in range(min(int(yh.max()), int(ya.max())) + 1):
            valid = (yh >= z) & (ya >= z)
            if valid.any():
                total[valid] += np.exp(-lam[valid]) * lam[valid]**z / np.exp(gammaln(z+1)) * poisson_pmf(yh[valid]-z, np.exp(np.clip(xt[valid]@bh,-4,3))-lam[valid]) * poisson_pmf(ya[valid]-z, np.exp(np.clip(xt[valid]@ba,-4,3))-lam[valid])
        return float(-np.log(np.clip(total, 1e-300, 1)).mean())
    fit_shared = minimize_scalar(shared_loss, bounds=(0.0, upper), method="bounded")
    return rh, ra, float(fit_shared.x)


def poisson_pmf(k: np.ndarray, rate: np.ndarray) -> np.ndarray:
    from scipy.special import gammaln
    return np.exp(-rate + k*np.log(np.clip(rate, 1e-12, None)) - gammaln(k+1))
