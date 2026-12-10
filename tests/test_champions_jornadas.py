"""Simulación por jornada de la Champions (hasta_fecha, cortes cerrados) y Excel con selector de situación."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from champions import config as C  # noqa: E402
from champions import jornadas as J  # noqa: E402


def _df(*filas):
    return pd.DataFrame([{"jornada": j, "fecha": pd.Timestamp(f), "jugado": jug} for j, f, jug in filas])


def test_cortes_cierran_solo_jornadas_completas_y_pasadas():
    df = _df((1, "2026-09-08", True), (1, "2026-09-10", True), (2, "2026-10-13", True), (2, "2026-10-14", False), (3, "2026-10-21", False))
    assert J.cortes_cerrados(df, dt.date(2026, 10, 20)) == [(0, "2026-09-07"), (1, "2026-09-10")]


def test_un_aplazado_a_fecha_futura_no_bloquea_la_jornada():
    df = _df((1, "2026-09-08", True), (1, "2026-09-10", True), (1, "2026-12-20", False), (2, "2026-10-13", False))
    assert J.cortes_cerrados(df, dt.date(2026, 9, 15)) == [(0, "2026-09-07"), (1, "2026-09-10")]


def test_el_ultimo_dia_de_la_jornada_no_cuenta_hasta_que_termina():
    df = _df((1, "2026-09-08", True), (1, "2026-09-10", True))
    assert J.cortes_cerrados(df, dt.date(2026, 9, 10)) == [(0, "2026-09-07")]


@pytest.fixture(scope="module")
def prod_y_res():
    from champions import produccion as P
    if not C.WIKI_JSON.exists() or not (RAIZ / "data" / "bd" / "futbol.sqlite").exists() or not C.ELO_PARAMS_JSON.exists():
        pytest.skip("falta la caché de Wikipedia, la BD o el ancla del Elo")
    prod = P.construir(sin_red=True)
    return prod, P.simular(prod, 300, 5)


def test_hasta_fecha_oculta_los_resultados_posteriores():
    from champions import produccion as P
    if not C.WIKI_JSON.exists() or not (RAIZ / "data" / "bd" / "futbol.sqlite").exists() or not C.ELO_PARAMS_JSON.exists():
        pytest.skip("falta la caché de Wikipedia, la BD o el ancla del Elo")
    hoy = P.construir(sin_red=True)
    antes = P.construir(sin_red=True, hasta_fecha="2026-09-10")
    assert antes["meta"]["jugados"] < hoy["meta"]["jugados"]
    assert antes["wiki_df"][antes["wiki_df"].jugado.astype(bool)].fecha.max() <= pd.Timestamp("2026-09-10")
    assert antes["meta"]["jugados"] + antes["meta"]["pendientes"] == hoy["meta"]["jugados"] + hoy["meta"]["pendientes"]


def test_excel_con_situaciones_se_construye_y_tiene_las_hojas(prod_y_res, tmp_path):
    from champions import excel as X
    from champions import instantaneas as INS
    from champions import salida as S
    prod, res = prod_y_res
    doc = S.documento(prod, res)
    foto0 = J.foto(prod, res, 0, "2026-09-07", 300, 5, None)
    ruta = X.construir(prod, res, doc, tmp_path / "c.xlsx", fotos={0: foto0}, pp=INS.por_puntos(prod["torneo"], lotes=1, lote=2000))
    from openpyxl import load_workbook
    nombres = load_workbook(ruta).sheetnames
    for n in ("Resumen", "Cambios", "Fase de liga", "Puntos necesarios", "Equipo", "Rendimiento", "Probabilidades", "Calculadora", "Datos_jornadas"):
        assert n in nombres
