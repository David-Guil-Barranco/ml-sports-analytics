import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/quiniela"))
import mercado_v4 as mv


def test_probs_mercado_suman_uno_y_rechazan_cuotas_invalidas():
    p = mv.probs_mercado(2.0, 3.0, 4.0)
    assert np.isclose(p.sum(), 1) and p[0] > p[1] > p[2]
    assert mv.probs_mercado(np.nan, 3.0, 4.0) is None
    assert mv.probs_mercado(1.0, 3.0, 4.0) is None


def test_calibrar_suma_uno():
    p = mv.calibrar(np.array([0.5, 0.27, 0.23]))
    assert np.isclose(p.sum(), 1) and (p > 0).all()


def test_cuotas_de_partidos_casa_por_nombre_de_football_data():
    hist = pd.DataFrame({"kickoff": [pd.Timestamp("2026-10-01")], "division": ["SP2"], "HomeTeam": ["Sp Gijon"],
                         "AwayTeam": ["Castellon"], "home_key": ["k_gij"], "away_key": ["k_cas"]})
    fix = pd.DataFrame([{"Div": "SP2", "HomeTeam": "Castellon", "AwayTeam": "Sp Gijon", "AvgH": 2.0, "AvgD": 3.0, "AvgA": 4.0,
                         "captura_utc": "2026-11-14T10:00:00Z"}])
    partidos = [{"n": 1, "en_modelo": True, "division": "SP2", "rl": {"key": "k_cas"}, "rv": {"key": "k_gij"}},
                {"n": 2, "en_modelo": False, "division": None, "rl": None, "rv": None}]
    out = mv.cuotas_de_partidos(partidos, fix, hist)
    assert list(out) == [1] and out[1]["captura_utc"] == "2026-11-14T10:00:00Z"


def _res(cierre="14/11/2026 14:00"):
    d = {"n": 1, "local": "A", "visitante": "B", "division": "SP2", "claves_v4": ["a", "b"], "en_modelo": True, "fuente_v4": "v4_mercado",
         "v4": {"p": [.4, .3, .3]}, "v2": {"p": [.4, .3, .3]},
         "cuota_v4": {"avg": [2.0, 3.0, 4.0], "captura_utc": "2026-11-14T10:00:00Z"}}
    return {"estado": "ok", "jornada": "21", "temporada": "26-27", "fecha_corte": "2026-11-13T00:00:00", "cierre": cierre,
            "generado_utc": "2026-11-14T10:00:00Z", "partidos": [d]}


def test_registro_encadenado_no_duplica_y_respeta_cierre(tmp_path, monkeypatch):
    monkeypatch.setattr(mv, "comprobar", lambda: (True, "abc123", "ok"))
    ruta = tmp_path / "reg.csv"
    assert "registrada" in mv.registrar(_res(), ruta=ruta)
    assert "no se duplica" in mv.registrar(_res(), ruta=ruta)
    assert mv.verificar(ruta)[0]
    with pytest.raises(ValueError, match="cierre"):
        mv.registrar(_res(), ruta=tmp_path / "otro.csv", ahora=dt.datetime(2026, 11, 14, 14, 0, tzinfo=dt.timezone.utc))
    texto = ruta.read_text(encoding="utf-8").replace("v4_mercado", "v2_respaldo")
    ruta.write_text(texto, encoding="utf-8")
    assert not mv.verificar(ruta)[0]  # manipular una fila rompe la cadena


def test_registro_se_niega_si_v4_cambia(tmp_path, monkeypatch):
    monkeypatch.setattr(mv, "comprobar", lambda: (False, "x", "v4 no coincide"))
    with pytest.raises(ValueError, match="NO realizado"):
        mv.registrar(_res(), ruta=tmp_path / "r.csv")


def test_segunda_ejecucion_solo_anade_partidos_que_ahora_tienen_cuota(tmp_path, monkeypatch):
    monkeypatch.setattr(mv, "comprobar", lambda: (True, "abc123", "ok"))
    ruta = tmp_path / "reg.csv"
    primera = _res()
    sin_cuota = {**primera["partidos"][0], "n": 2, "fuente_v4": "v2_respaldo", "cuota_v4": None}
    primera["partidos"].append(sin_cuota)
    assert "registrada" in mv.registrar(primera, ruta=ruta)
    # misma jornada, el partido 2 ya tiene cuota; el 1 no se repite
    segunda = _res()
    segunda["partidos"].append({**sin_cuota, "fuente_v4": "v4_mercado", "cuota_v4": {"avg": [2.0, 3.0, 4.0], "captura_utc": "2026-11-14T12:00:00Z"}})
    assert "R0002" in mv.registrar(segunda, ruta=ruta)
    df = pd.read_csv(ruta, dtype=str)
    assert list(df[df.reg_id == "R0002"].n) == ["2"]
    assert mv.verificar(ruta)[0]
    assert "no se duplica" in mv.registrar(segunda, ruta=ruta)      # tercera ejecución: nada nuevo
