"""Pruebas con datos sintéticos; no se consulta ni altera el registro real."""
from pathlib import Path
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/quiniela"))
import predecir_jornada as pj


def test_parsea_nota_sintetica_de_prensa():
    texto = """DOCUMENTO SINTÉTICO PARA TEST, NO ES UNA NOTA REAL.
    La recaudación de esta jornada ascendió a 1.234.567,50 .-euros
    En la próxima jornada se pone en juego un BOTE, donde un único acertante podría ganar 2.000.000,00 euros.
    """
    datos = pj.extraer_datos_nota(texto)
    assert datos["recaudacion_eur"] == 1234567.5
    assert datos["bote_eur"] == 2000000
    assert datos["apuestas_estimadas"] == pytest.approx(1234567.5 / 0.75)
    assert datos["fuente"] == "pdf"


def test_descarga_resultados_valida_y_respalda_archivos(tmp_path, monkeypatch):
    class Respuesta:
        def __enter__(self):
            return self
        def __exit__(self, *_):
            pass
        def read(self):
            return b"Date,HomeTeam,AwayTeam,FTHG,FTAG,FTR\n01/08/2026,A,B,2,0,H\n15/08/2026,C,D,,,\n"

    monkeypatch.setattr(pj, "ROOT", tmp_path)
    monkeypatch.setattr(pj.urllib.request, "urlopen", lambda *a, **k: Respuesta())
    data = tmp_path / "data/laliga"
    data.mkdir(parents=True)
    for div in ("SP1", "SP2"):
        (data / f"{div}_26-27_football-data.csv").write_text(
            "Date,HomeTeam,AwayTeam,FTHG,FTAG,FTR\n01/08/2026,A,B,1,0,H\n", encoding="utf-8")
    assert len(pj.descargar_resultados("26-27")) == 2
    assert all((data / f"{d}_26-27_football-data.csv.bak").exists() for d in ("SP1", "SP2"))
    assert all(pd.read_csv(data / f"{d}_26-27_football-data.csv").FTHG.iloc[0] == 2 for d in ("SP1", "SP2"))


def test_descarga_no_sobrescribe_resultado_invalido(tmp_path, monkeypatch):
    class Respuesta:
        def __enter__(self): return self
        def __exit__(self, *_): pass
        def read(self): return b"Date,HomeTeam,AwayTeam,FTHG,FTAG,FTR\n31/02/2026,A,B,1,0,H\n"
    monkeypatch.setattr(pj, "ROOT", tmp_path)
    monkeypatch.setattr(pj.urllib.request, "urlopen", lambda *a, **k: Respuesta())
    destino = tmp_path / "data/laliga/SP1_26-27_football-data.csv"
    destino.parent.mkdir(parents=True)
    original = b"local"
    destino.write_bytes(original)
    with pytest.raises(ValueError):
        pj.descargar_resultados("26-27")
    assert destino.read_bytes() == original
