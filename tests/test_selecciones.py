"""Tests del Elo de selecciones (datos sintéticos; no necesitan el CSV real)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "selecciones"))
import elo_sel as es  # noqa: E402


def _partidos():
    f = pd.to_datetime(["2020-01-01", "2020-06-01", "2021-01-01"])
    d = pd.DataFrame({"date": f, "home_team": ["A", "A", "B"], "away_team": ["B", "B", "A"],
                      "home_score": [3, 2, 0], "away_score": [0, 0, 1], "tournament": ["Friendly"] * 3,
                      "neutral": [False, False, True]})
    d["y"] = [0, 0, 2]
    d["anio"] = d.date.dt.year
    return d


def test_k_por_torneo():
    assert es.k_base("FIFA World Cup") == 60 and es.k_base("FIFA World Cup qualification") == 40
    assert es.k_base("Friendly") == 20 and es.k_base("Torneo raro") == 30


def test_elo_usa_solo_el_pasado_y_premia_al_ganador():
    d = _partidos()
    dr, r = es.construir(d, es.ParamsElo())
    assert dr[0] == 100.0                 # primer partido: ratings iguales + ventaja local
    assert r["A"] > 1500 > r["B"]         # A gana todo
    dr2, _ = es.construir(d.iloc[:2], es.ParamsElo())
    assert np.allclose(dr2, dr[:2])       # cambiar el futuro no altera lo ya calculado


def test_ordinal_suma_uno_y_es_simetrico():
    P = es.probs_ordinal(np.array([-200.0, 0.0, 200.0]), 2.0, 0.6)
    assert np.allclose(P.sum(1), 1) and (P > 0).all()
    assert np.isclose(P[0, 0], P[2, 2]) and np.isclose(P[0, 2], P[2, 0])


def test_ajustar_ordinal_recupera_parametros():
    rng = np.random.default_rng(1)
    dr = rng.normal(0, 150, 20000)
    P = es.probs_ordinal(dr, 2.0, 0.6)
    y = np.array([rng.choice(3, p=p / p.sum()) for p in P])
    b, c = es.ajustar_ordinal(dr, y)
    assert abs(b - 2.0) < 0.15 and abs(c - 0.6) < 0.05
