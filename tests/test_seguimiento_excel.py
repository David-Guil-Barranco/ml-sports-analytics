"""Tests del seguimiento del Excel de La Quiniela (sin red)."""

import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "quiniela"))
import seguimiento_excel as se  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures" / "quiniela"


def test_matriz_reducida_es_codigo_de_hamming():
    cols = list(zip(*se.MATRIZ_7_DOBLES))
    assert len(set(cols)) == 16
    assert min(sum(a != b for a, b in zip(x, y)) for x, y in itertools.combinations(cols, 2)) == 3


def test_construir_jornada_abierta():
    leer = lambda n: json.loads((FIXTURES / n).read_text(encoding="utf-8"))  # noqa: E731
    d = se.construir_jornada_abierta(leer("proximos.json")[0], leer("fecha.json"), leer("estadisticas.json"))
    assert d["jornada"] == 21
    assert d["partidos"][1] == "R. Valladolid (M) - Castellón (M)"
    assert d["partidos"][15] == "España (M) - Inglaterra (M)"
    assert len(d["pct"]) == 14 and d["pct"][0] == [32, 24, 44]
    assert d["pleno"] == [[6, 22, 49, 23], [16, 51, 25, 8]]
    assert d["cierre"] == "14/11/2026 14:00"


def test_mismo_partido_tolera_abreviaturas():
    assert se.mismo_partido("Levante (M) - Atlético Madrid (M)",
                            {"local": "Levante (m)", "visitante": "At. Madrid (m)"})
    assert se.mismo_partido("Villarreal (M) - PSG (M)", {"local": "Villarreal (m)", "visitante": "Psg (m)"})
    assert not se.mismo_partido("Celta (M) - Levante (M)", {"local": "Getafe (m)", "visitante": "Sevilla (m)"})


def test_signos():
    assert se.signos("1-X") == {"1", "X"}
    assert se.signos("2") == {"2"}
    assert se.signos("1-X-2") == {"1", "X", "2"}
