"""Reglas de cuándo se guardan las predicciones (champions y ligas) y coherencia de la tabla por puntos."""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from champions import modelo_partido as M  # noqa: E402
from champions import torneo as TO  # noqa: E402
from champions.instantaneas import jornada_a_guardar, por_puntos  # noqa: E402
from simulador.instantaneas import semana_a_guardar  # noqa: E402


def _df(*filas):
    return pd.DataFrame([{"jornada": j, "fecha": pd.Timestamp(f), "jugado": jug} for j, f, jug in filas])


def test_sin_partidos_jugados():
    assert jornada_a_guardar(_df((1, "2026-09-08", False)), dt.date(2026, 9, 1))[0] is None


def test_jornada_completa():
    df = _df((5, "2026-11-24", True), (5, "2026-11-25", True), (6, "2026-12-08", False))
    assert jornada_a_guardar(df, dt.date(2026, 11, 26))[0] == 5


def test_a_mitad_de_jornada_no_guarda():
    df = _df((6, "2026-12-08", True), (6, "2026-12-09", False))
    assert jornada_a_guardar(df, dt.date(2026, 12, 9))[0] is None      # la mañana del segundo día
    assert jornada_a_guardar(df, dt.date(2026, 12, 10))[0] is None     # resultado aún sin publicar


def test_primer_dia_de_la_siguiente_antes_de_jugarse():
    df = _df((5, "2026-11-25", True), (6, "2026-12-08", False))
    assert jornada_a_guardar(df, dt.date(2026, 12, 8))[0] == 5


def test_aplazado_a_fecha_futura_no_bloquea():
    df = _df((6, "2026-12-08", True), (6, "2027-01-05", False))
    assert jornada_a_guardar(df, dt.date(2026, 12, 10))[0] == 6


def test_por_puntos_cuadra():
    rng = np.random.default_rng(0)
    theta = M.ajustar(rng.uniform(-1, 1, 400), rng.integers(0, 3, 400))
    t = TO.preparar([f"c{i}" for i in range(36)], np.linspace(1600, 2000, 36), theta,
                    [[0, 1, 2, 0]], [[i, (i + 1) % 36] for i in range(36)], rho=0.0)
    r = por_puntos(t, 1, lotes=2, lote=500)
    for clave in t.clubes:
        assert sum(f["casos"] for f in r["equipos"][clave]) == 1000
    assert sum(f["en_top24"] for f in r["global"]) == 24 * 1000
    assert sum(f["en_top8"] for f in r["global"]) == 8 * 1000
    assert abs(sum(r["corte_24"].values()) - 1) < 1e-9


def test_copia_semanal_de_ligas():
    jueves = dt.date(2026, 11, 26)
    assert semana_a_guardar(jueves, jueves)[0] == "2026-S48"
    assert semana_a_guardar(dt.date(2026, 11, 23), dt.date(2026, 11, 23))[0] is None   # lunes
    assert semana_a_guardar(dt.date(2026, 11, 25), jueves)[0] is None                  # simulación antigua
    assert semana_a_guardar(dt.date(2027, 1, 1), dt.date(2027, 1, 1))[0] == "2026-S53"
