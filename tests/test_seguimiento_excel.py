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


def _libro_resumen(jornada: int, signos: str, historial: dict):
    """Libro mínimo: Resumen con A8 y C10.., Historial con columnas G (mío) y H (real) en las filas 2-3."""
    import openpyxl
    wb = openpyxl.Workbook()
    res = wb.active
    res.title = se.HOJA_RESUMEN
    res["A8"] = f"PRONOSTICO BASE - JORNADA {jornada}"
    for n, sg in enumerate(signos, 1):
        res[f"C{9 + n}"] = sg
    hist = wb.create_sheet(se.HOJA_HIST)
    for r, (mio, real) in historial.items():
        hist[f"{se.C_MIO}{r}"], hist[f"{se.C_REAL}{r}"] = mio, real
    bloque = {"jornada": f"J{jornada}", "filas": {1: 2, 2: 3}}
    return wb, bloque


def test_resumen_cambia_historial_si_jornada_abierta(monkeypatch):
    wb, bloque = _libro_resumen(21, "X2", {2: ("1", None), 3: ("X", None)})
    monkeypatch.setattr(se, "numero_jornada", lambda t: 21)
    se.copiar_resumen_a_historial(wb, [bloque])
    assert [wb[se.HOJA_HIST][f"{se.C_MIO}{r}"].value for r in (2, 3)] == ["X", "2"]


def test_resumen_no_toca_historial_cerrado(monkeypatch):
    wb, bloque = _libro_resumen(21, "X2", {2: ("1", "1"), 3: ("X", "X")})
    monkeypatch.setattr(se, "numero_jornada", lambda t: 21)
    se.copiar_resumen_a_historial(wb, [bloque])
    assert [wb[se.HOJA_HIST][f"{se.C_MIO}{r}"].value for r in (2, 3)] == ["1", "X"]


def test_resumen_acepta_cambio_de_temporada_pero_no_respuesta_atrasada():
    datos = {"jornada": 1, "cierre": None, "partidos": {}, "pct": None, "pleno": None}
    wb, _ = _libro_resumen(40, "", {})
    se.actualizar_resumen(wb, datos)
    assert "JORNADA 1" in wb[se.HOJA_RESUMEN]["A8"].value
    wb, _ = _libro_resumen(40, "", {})
    se.actualizar_resumen(wb, {**datos, "jornada": 39})
    assert "JORNADA 40" in wb[se.HOJA_RESUMEN]["A8"].value
