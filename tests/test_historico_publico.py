import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/quiniela"))
import historico_publico as hp

FIX = ROOT / "tests/fixtures/quiniela"


def test_leer_txt_oficial_real():
    d = hp.leer_txt((FIX / "selae_pronos_1X2_011-S.txt").read_text(encoding="utf-8"))
    assert sorted(d) == list(range(1, 15))
    assert d[1][1] == [6, 5, 89] and "LUXEMBURGO" in d[1][0]
    assert all(sum(v[1]) == 100 for v in d.values())


def test_normalizacion_de_equipos():
    assert hp._norm("Alavés (M)") == hp._norm("ALAVES") == "alaves"


def test_regla_de_validez():
    base = {"estado": "ok", "suma_ok": True, "foto_dias_antes_sorteo": 0, "txt_pct": "igual"}
    df = pd.DataFrame([base,
                       {**base, "suma_ok": False},
                       {**base, "foto_dias_antes_sorteo": -358},
                       {**base, "foto_dias_antes_sorteo": 2},
                       {**base, "txt_pct": "distinto"},
                       {"estado": "sin_datos_api"}])
    r = hp.marcar_validez(df)
    assert list(r.valida) == [True, False, False, True, False, False]
    assert list(r.motivo_exclusion) == ["", "suma_fuera_de_100", "foto_lejos_del_sorteo", "", "difiere_del_txt_oficial", "sin_datos"]
