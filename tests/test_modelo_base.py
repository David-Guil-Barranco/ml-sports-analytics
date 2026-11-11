"""Tests del núcleo: sin fuga temporal y probabilidades válidas.

Ejecutar con: pytest tests/
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/laliga"))
sys.path.insert(0, str(ROOT / "src/quiniela"))

import modelo_base as mb  # noqa: E402
import cartera  # noqa: E402


def _partidos(resultados):
    filas = []
    for i, (local, visitante, gl, gv, dia) in enumerate(resultados):
        filas.append({
            "kickoff": pd.Timestamp("2025-08-01") + pd.Timedelta(days=dia),
            "season": "25-26", "division": "SP1",
            "HomeTeam": local, "AwayTeam": visitante,
            "home_key": local, "away_key": visitante,
            "home_name_key": local, "away_name_key": visitante,
            "home_goals": gl, "away_goals": gv,
            "target": 0 if gl > gv else 1 if gl == gv else 2,
        })
    return pd.DataFrame(filas)


def test_el_resultado_de_un_partido_no_entra_en_sus_propias_variables():
    base = [("A", "B", 1, 0, 0), ("C", "D", 0, 0, 7)]
    goleada = base + [("A", "C", 9, 0, 14)]
    normal = base + [("A", "C", 0, 1, 14)]
    f1 = mb.build_features(_partidos(goleada)).iloc[-1]
    f2 = mb.build_features(_partidos(normal)).iloc[-1]
    for col in ("elo_signed", "goal_edge", "form_edge", "home_attack", "away_defence"):
        assert f1[col] == f2[col], col


def test_partidos_simultaneos_no_se_ven_entre_si():
    # Mismo instante: el resultado de A-B no puede afectar a la predicción de B-C... ni al revés.
    a = mb.build_features(_partidos([("A", "B", 5, 0, 0), ("B", "C", 1, 1, 0)]))
    b = mb.build_features(_partidos([("A", "B", 0, 5, 0), ("B", "C", 1, 1, 0)]))
    assert a.loc[a.home_key == "B", "elo_signed"].item() == b.loc[b.home_key == "B", "elo_signed"].item()


def test_semana_quiniela_empieza_el_viernes():
    partidos = _partidos([("A", "B", 1, 0, 0)])
    partidos["kickoff"] = [pd.Timestamp("2026-11-08 18:30")]  # domingo
    semana = mb.add_week_card_dates(partidos)
    assert semana.kickoff.iloc[0] == pd.Timestamp("2026-11-06")  # viernes 00:00
    assert semana.actual_kickoff.iloc[0] == pd.Timestamp("2026-11-08 18:30")


def test_softmax_devuelve_probabilidades():
    rng = np.random.default_rng(0)
    x = np.column_stack([np.ones(300), rng.normal(size=(300, 2))])
    y = rng.integers(0, 3, size=300)
    p = mb.predict(x, mb.fit_softmax(x, y))
    assert np.allclose(p.sum(axis=1), 1.0) and (p > 0).all()


def test_cartera_respeta_presupuesto_y_cubre_13():
    rng = np.random.default_rng(1)
    probs = rng.dirichlet([3, 2, 2], size=14)
    marcas, lineas, _ = cartera.choose_system_13plus(probs, 128)
    columnas = cartera.expand_system(marcas)
    assert len(columnas) == lineas <= 128
    assert 0.0 < cartera.probability_13plus(probs, columnas) <= 1.0
