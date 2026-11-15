import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/quiniela"))
import backtest_ev_real as bt
import reglas_premios as rg


def test_liquidacion_reparto_y_minimos():
    result = np.zeros(14, dtype=np.int8)
    cols = np.tile(result, (2, 1))
    prize, max_hits = bt.liquidar(cols, result, 1000, {14: 3, 13: 0, 12: 0, 11: 0, 10: 0})
    assert prize == pytest.approx(rg.SHARE[14] * 1000 * 2 / 5)
    assert max_hits == 14
    # 10 aciertos con fondo por ganador inferior a 1,50 € no se paga.
    c10 = np.zeros(14, dtype=np.int8)
    c10[10:] = 1
    prize, _ = bt.liquidar([c10], result, 10, {10: 0})
    assert prize == 0


def test_ganadores_reales_y_apuestas_previas():
    g_real = {14: 7, 13: 12, 12: 20, 11: 40, 10: 60}
    assert g_real[13] == 12
    previas = [{"temporada": "21-22", "jornada": "1", "apuestas": 100},
               {"temporada": "21-22", "jornada": "2", "apuestas": 200}]
    assert bt.apuestas_previas(previas, "21-22", "2") == 100
    draw = {"escrutinio": [
        {"categoria": 2, "ganadores": "7"}, {"categoria": 3, "ganadores": "12"},
        {"categoria": 4, "ganadores": "20"}, {"categoria": 5, "ganadores": "40"},
        {"categoria": 6, "ganadores": "60"}]}
    assert bt._ganadores(draw) == g_real


def test_m2_walk_forward_excluye_temporada_actual_y_futura(monkeypatch):
    llamadas = []
    def ajustar(_method, m, y):
        llamadas.append((len(y), int(y[0])))
        return {"a": 1.0, "b_X": 0.0, "b_2": 0.0}
    monkeypatch.setattr("candidatos_v4.ajustar", ajustar, raising=False)
    # Stub import real: confirmar las filas de ajuste por cada corte temporal.
    import candidatos_v4
    monkeypatch.setattr(candidatos_v4, "ajustar", ajustar)
    rows = []
    for season, target in [("2019-2020", 0), ("2020-2021", 1), ("2021-2022", 2)]:
        rows.append({"season": season, "m_1": .6, "m_X": .2, "m_2": .2, "target": target})
    out = bt.parametros_walk_forward(pd.DataFrame(rows))
    assert np.isnan(out[0]).all()
    assert out[1:].shape == (2, 3)
    assert [n for n, _ in llamadas] == [1, 2]


def test_lock_bloquea_segunda_confirmacion(monkeypatch):
    existentes = set()
    class Archivo:
        def __init__(self, key): self.key = key
        def __enter__(self):
            if self.key in existentes: raise FileExistsError(self.key)
            existentes.add(self.key)
            return self
        def __exit__(self, *args): return False
        def write(self, _): pass
    class Ruta:
        parent = type("Parent", (), {"mkdir": lambda *a, **k: None})()
        def open(self, modo, **kwargs):
            assert modo == "x"
            return Archivo("bloqueo")
    monkeypatch.setattr(bt, "Path", lambda _p: Ruta())
    bt.crear_lock("lock", {"id": 1})
    with pytest.raises(FileExistsError):
        bt.crear_lock("lock", {"id": 2})


@pytest.mark.parametrize("nq,nm,expected", [(14, 10, True), (14, 9, False), (13, 14, False)])
def test_regla_muestra_principal(nq, nm, expected):
    assert bt.regla_muestra(nq, nm) is expected



def test_liquidar_sin_columnas_no_paga():
    import numpy as np
    import backtest_ev_real as b
    assert b.liquidar([], np.zeros(14, int), 1e6, {k: 0 for k in range(10, 15)}) == (0.0, 0)
