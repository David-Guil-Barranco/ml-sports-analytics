"""Transformaciones y ajuste de los candidatos cerrados del protocolo v4."""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize, minimize_scalar


def _logits(p):
    lp = np.log(np.clip(np.asarray(p, float), 1e-12, 1.0))
    return lp - lp.mean(axis=1, keepdims=True)


def softmax(z):
    z = np.asarray(z, float)
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def diseno(m, v2, elo, descanso):
    """M3: logits mercado, delta v2-mercado, Elo firmado y descanso firmado."""
    lm, lv = _logits(m), _logits(v2)
    return lm, np.stack((lv - lm, np.asarray(elo, float), np.asarray(descanso, float)), axis=2)


def predecir(candidato, mercado, v2=None, elo=None, descanso=None, parametros=None):
    m = np.asarray(mercado, float)
    if candidato == "M0":
        return m.copy()
    if candidato == "M1":
        beta = float((parametros or {}).get("beta", 0.0))
        if beta == 0.0:
            return m.copy()
        return softmax(_logits(m) + beta * (_logits(v2) - _logits(m)))
    if candidato == "M2":
        q = parametros or {"a": 1.0, "b_X": 0.0, "b_2": 0.0}
        if float(q["a"]) == 1.0 and float(q["b_X"]) == 0.0 and float(q["b_2"]) == 0.0:
            return m.copy()
        z = _logits(m) * float(q["a"])
        z += np.array([0.0, float(q["b_X"]), float(q["b_2"])])
        return softmax(z)
    if candidato == "M3":
        q = parametros or {"C": 0.01, "coef": np.column_stack((np.eye(3), np.zeros((3, 5)))).tolist()}
        features = _features_m3(m, v2, elo, descanso)
        coef = np.asarray(q["coef"], float).reshape(3, 8)
        if np.array_equal(coef, np.column_stack((np.eye(3), np.zeros((3, 5))))):
            return m.copy()
        return softmax(features @ coef.T)
    raise ValueError(f"Candidato desconocido: {candidato}")


def logloss(p, y):
    return float(-np.log(np.clip(np.asarray(p)[np.arange(len(y)), np.asarray(y, int)], 1e-12, 1)).mean())


def _features_m3(m, v2, elo, descanso):
    lm = _logits(m)
    delta = _logits(v2) - lm
    return np.column_stack((lm, delta, np.asarray(elo, float), np.asarray(descanso, float)))


def ajustar(candidato, m, y, v2=None, elo=None, descanso=None, C=1.0):
    y = np.asarray(y, int)
    if candidato == "M0":
        return {}
    if candidato == "M1":
        lm, delta = _logits(m), _logits(v2) - _logits(m)
        res = minimize_scalar(lambda b: logloss(softmax(lm + b * delta), y), bounds=(0, 1), method="bounded")
        return {"beta": float(res.x)}
    if candidato == "M2":
        lm = _logits(m)
        def loss(t):
            return logloss(softmax(lm * t[0] + [0, t[1], t[2]]), y) + 0.01 * ((t[0]-1)**2 + t[1]**2 + t[2]**2)
        res = minimize(loss, [1, 0, 0], method="BFGS")
        return {"a": float(res.x[0]), "b_X": float(res.x[1]), "b_2": float(res.x[2])}
    if candidato == "M3":
        features = _features_m3(m, v2, elo, descanso)
        prior = np.column_stack((np.eye(3), np.zeros((3, 5))))
        def objective(w):
            coef = w.reshape(3, 8)
            z = features @ coef.T
            pp = softmax(z)
            penalty = np.square(coef-prior).sum()
            return -np.log(np.clip(pp[np.arange(len(y)), y], 1e-12, 1)).mean() + penalty / (2 * C * len(y))
        r = minimize(objective, prior.ravel(), method="L-BFGS-B")
        coef = r.x.reshape(3, 8)
        return {"C": float(C), "coef": coef.tolist()}
    raise ValueError(candidato)
