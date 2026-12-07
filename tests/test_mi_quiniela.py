import sys
from pathlib import Path

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "quiniela"))
import excel_mi_quiniela as mq  # noqa: E402


def _doc(jornada):
    partido = lambda n: {"n": n, "local": f"L{n}", "visitante": f"V{n}", "fuente_prob": "modelo", "v2": {"p": [0.5, 0.3, 0.2]}}
    return {"estado": "ok", "temporada": "26-27", "jornada": jornada, "modelo_oficial": "v2", "partidos": [partido(n) for n in range(1, 15)]}


def test_conserva_los_signos_solo_en_la_misma_jornada(tmp_path):
    ruta = tmp_path / "mi_quiniela.xlsx"
    mq.construir(_doc(3), ruta)
    wb = load_workbook(ruta)
    wb[mq.HOJA].cell(mq.F0, 7, "1X")
    wb.save(ruta)
    mq.construir(_doc(3), ruta)
    assert load_workbook(ruta)[mq.HOJA].cell(mq.F0, 7).value == "1X"
    mq.construir(_doc(4), ruta)
    assert load_workbook(ruta)[mq.HOJA].cell(mq.F0, 7).value is None
