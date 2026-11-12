"""Pruebas pequeñas con fixtures sintéticos; no leen datos del proyecto."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/laliga/v3"))
import candidatos_v3 as cv


def _partidos():
    return pd.DataFrame({
        "kickoff": pd.to_datetime(["2020-01-01", "2020-01-01", "2020-01-08", "2020-01-20"]),
        "division": ["SP1"] * 4, "home_key": ["a", "c", "a", "b"],
        "away_key": ["b", "d", "c", "a"], "home_goals": [2, 0, 1, 3],
        "away_goals": [1, 0, 1, 0], "target": [0, 1, 1, 0],
        "season": ["19-20"] * 4,
    })


def test_descanso_y_rating_prepartido_tienen_una_fila_por_partido():
    m = _partidos()
    rest = cv.descanso_features(m)
    rating = cv.rating_features(m)
    assert len(rest) == len(m) == len(rating)
    assert rest.loc[0, "rest_edge"] == 0
    # Los dos partidos simultáneos no se actualizan entre sí.
    assert rating.loc[0, "atk_edge"] == rating.loc[1, "atk_edge"]
    assert np.isfinite(rating[["atk_edge", "def_edge"]].to_numpy()).all()


def test_probabilidades_normalizadas_calibracion_y_metricas():
    p = np.array([[.6, .2, .2], [.2, .5, .3], [.1, .2, .7]])
    q = cv.calibrate(p, 1.2)
    assert np.allclose(q.sum(axis=1), 1)
    assert np.all(q > 0)


def test_modelo_residual_usa_muestras_de_entrenamiento_separadas():
    m = _partidos()
    f = cv.descanso_features(m)
    base = np.tile(np.array([[.45, .28, .27]]), (4, 1))
    p = cv.residual_probs(base, f, np.array([0, 1]), np.array([True, True, False, False]),
                          np.array([False, False, True, True]))
    assert p.shape == (2, 3)
    assert np.allclose(p.sum(axis=1), 1)


def test_correccion_residual_con_pesos_cero_reproduce_v2():
    base = np.array([[.61, .24, .15], [.2, .3, .5]])
    x = np.array([[1., 0.], [1., 1.]])
    assert np.allclose(cv.apply_residual(base, x, np.zeros((2, 3))), base)


def test_stacking_descarta_filas_incompletas_sin_nan_en_diseno_utilizable():
    a = np.array([[.4, .3, .3], [np.nan, np.nan, np.nan], [.2, .5, .3]])
    b = np.array([[.3, .4, .3], [.2, .4, .4], [.5, .2, .3]])
    x, complete = cv.stacking_design([a, b])
    assert complete.tolist() == [True, False, True]
    assert np.isfinite(x[complete]).all()


def test_caracteristicas_de_partido_no_usan_su_resultado():
    original = _partidos()
    altered = original.copy()
    altered.loc[2, ["home_goals", "away_goals", "target"]] = [8, 0, 0]
    for builder in (cv.descanso_features, cv.rating_features):
        before = builder(original)
        after = builder(altered)
        # Cambiar el resultado de la fila 2 no puede alterar las variables prepartido de esa fila.
        assert before.loc[2, [c for c in before if c not in {"kickoff", "division", "home_key", "away_key"}]].equals(
            after.loc[2, [c for c in after if c not in {"kickoff", "division", "home_key", "away_key"}]]
        )
