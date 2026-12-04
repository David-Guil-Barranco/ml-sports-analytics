"""Tests del motor de EV pari-mutuel y de las reglas de premios."""
from pathlib import Path
import json
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/quiniela"))

import ev_quiniela as evq  # noqa: E402
import reglas_premios as rg  # noqa: E402


PREMIOS_TERCEROS = ROOT / "data/quiniela/premios_apuestaquiniela_2024_2026.csv"


@pytest.mark.skipif(not PREMIOS_TERCEROS.exists(), reason="archivo de premios de terceros: solo en local, no se publica")
def test_reglas_coinciden_con_el_archivo_de_premios():
    obs = rg.verificar_reglas(PREMIOS_TERCEROS)
    for k, s in rg.SHARE.items():
        assert abs(obs[k]["mediana_observada"] - s) < 1e-3, k
    assert abs(sum(rg.SHARE.values()) - rg.PORCENTAJE_ORDINARIAS) < 1e-12
    assert abs(rg.PORCENTAJE_ORDINARIAS + rg.PORCENTAJE_ESPECIAL - rg.PORCENTAJE_PREMIOS) < 1e-12


def test_esperanza_de_inverso_poisson():
    assert np.allclose(evq.g(np.array([1.0, 1.0]), np.array([0.0, 3.0])), evq.g1(np.array([0.0, 3.0])) , atol=1e-9)
    assert abs(evq.g(np.array([4.0]), np.array([0.0]))[0] - 0.25) < 1e-12
    # lambda grande: ~1/(m+lambda)
    assert abs(evq.g(np.array([2.0]), np.array([500.0]))[0] - 1 / 502) < 1e-5


def _modelo(seed=0, **kw):
    rng = np.random.default_rng(seed)
    p = rng.dirichlet([4, 2.5, 2.5], size=14)
    q = p ** 1.3 * rng.uniform(0.9, 1.1, (14, 3)); q /= q.sum(1, keepdims=True)
    return p, q, evq.ModeloEV(p, q, 3_000_000, **kw)


def test_modelo_ev_es_consistente():
    p, q, m = _modelo()
    assert abs(m.P.sum() - 1) < 1e-9
    col = tuple(int(x) for x in p.argmax(1))
    # una sola columna: el EV exacto coincide con el aditivo
    assert abs(m.ev_exacto([col]) - m.ev_columna(col)) < 1e-6 * max(1, m.ev_columna(col))
    # un bote mayor nunca baja el EV cuando hay Pleno
    pl = np.full(16, 1 / 16)
    _, _, m0 = _modelo(pleno_p=pl, pleno_q=pl, bote=0.0)
    _, _, m1 = _modelo(pleno_p=pl, pleno_q=pl, bote=5e6)
    assert m1.ev_columna(col) > m0.ev_columna(col)
    # el EV de una cartera máxima en EV no es menor que el de la de máxima probabilidad
    assert m.ev_exacto(evq.columnas_max_ev(m, 8)) >= m.ev_exacto(evq.columnas_max_prob(m, 8))


@pytest.mark.skipif(not evq.HAY_NUMBA, reason="sin numba")
def test_kernel_numpy_igual_que_numba():
    p, q, m = _modelo()
    P2 = np.empty(evq.NR); L2 = np.empty((5, evq.NR))
    evq._kernel_numpy(m.p, m.q, 3_000_000.0, P2, L2)
    assert np.allclose(P2, m.P) and np.allclose(L2[4], m.lam[4], rtol=1e-4)


def test_config_modelo_oficial():
    cfg = json.loads((ROOT / "src/quiniela/config_modelo.json").read_text(encoding="utf-8"))
    assert cfg["modelo_oficial"] in ("v1", "v2") and cfg["modelo_archivado"] in ("v1", "v2")
    assert cfg["modelo_oficial"] != cfg["modelo_archivado"]
