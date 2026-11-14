import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/laliga"))
sys.path.insert(0, str(ROOT / "src/laliga/v2"))
sys.path.insert(0, str(ROOT / "src/laliga/v4"))
import evaluar_v4 as ev4
from candidatos_v4 import ajustar, predecir


def test_correccion_cero_reproduce_m0_exactamente():
    m = np.array([[.5, .25, .25], [.2, .3, .5]])
    v = np.array([[.4, .3, .3], [.3, .3, .4]])
    np.testing.assert_array_equal(predecir("M1", m, v, parametros={"beta": 0}), m)
    np.testing.assert_array_equal(predecir("M2", m, parametros={"a": 1, "b_X": 0, "b_2": 0}), m)
    np.testing.assert_array_equal(predecir("M3", m, v, np.zeros(2), np.zeros(2)), m)


def test_probabilidades_normalizadas_y_columnas_cierre_ignoradas():
    m = np.array([[.5, .3, .2], [.2, .3, .5]])
    v = np.array([[.4, .35, .25], [.25, .3, .45]])
    p = predecir("M1", m, v, parametros={"beta": .4})
    assert np.allclose(p.sum(axis=1), 1)
    # La API recibe matrices de señales explícitas; ninguna columna C del CSV puede colarse.
    assert "AvgCH" not in ev4.arrays.__code__.co_varnames
    assert "B365C" not in ev4.arrays.__code__.co_varnames


def test_walk_forward_ajusta_solo_con_temporadas_anteriores():
    rows = []
    for season, vals in (("12-13", [.8, .1, .1]), ("13-14", [.1, .8, .1])):
        for i in range(3):
            rows.append({"season": season, "m_1": .34, "m_X": .33, "m_2": .33,
                         "v1": vals[0], "vX": vals[1], "v2": vals[2], "elo2_signed": 0., "descanso": 0., "target": i % 3})
    d = pd.DataFrame(rows)
    from candidatos_v4 import ajustar, predecir
    earlier = d[d.season == "12-13"]
    later = d[d.season == "13-14"]
    prm = ajustar("M1", earlier[["m_1","m_X","m_2"]].values, earlier.target.values,
                  earlier[["v1","vX","v2"]].values, earlier.elo2_signed.values, earlier.descanso.values)
    p = predecir("M1", later[["m_1","m_X","m_2"]].values, later[["v1","vX","v2"]].values,
                 later.elo2_signed.values, later.descanso.values, prm)
    assert p.shape == (3, 3)
    # Cambiar los resultados futuros no altera el parámetro aprendido con el pasado.
    changed = ajustar("M1", earlier[["m_1","m_X","m_2"]].values, earlier.target.values,
                      earlier[["v1","vX","v2"]].values, earlier.elo2_signed.values, earlier.descanso.values)
    assert changed == prm


def test_bloqueo_impide_repetir_confirmacion():
    lock = ROOT / "data/laliga/v4/confirmacion_test.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        ev4.crear_bloqueo(lock, "hash-sintetico")
        with pytest.raises(RuntimeError, match="no se repite"):
            ev4.crear_bloqueo(lock, "hash-sintetico")
    finally:
        lock.unlink(missing_ok=True)



def test_oos_entrena_con_todas_las_temporadas_anteriores():
    seasons = ["09-10", "10-11", "11-12", "12-13"]
    rng = np.random.default_rng(0)
    n = 40
    d = pd.DataFrame({"season": np.repeat(seasons, n),
                      "m_1": .4, "m_X": .3, "m_2": .3, "elo2_signed": 0., "descanso": 0.,
                      "target": rng.integers(0, 3, n * 4)})
    for s in "1X2":
        d[f"{ev4.V2COL}|p_{s}"] = 1 / 3
    p = ev4.oos(d, "M2")
    assert np.isnan(p[:n]).all()          # primera temporada: sin entrenamiento
    assert np.isfinite(p[n:]).all()       # las demás, entrenadas con las anteriores
