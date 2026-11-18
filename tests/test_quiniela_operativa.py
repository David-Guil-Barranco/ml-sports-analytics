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


FIX = ROOT / "tests/fixtures/quiniela"


@pytest.mark.parametrize("nombre, rec, aciertan, premio, bote, jornada", [
    ("11_10_26", 3500149.50, 0, None, None, 12),      # sin acertantes de Pleno al 15: BOTE sin importe publicado
    ("01_11_26", 3587550.00, 26, 83350.51, 0.0, 18),
    ("08_11_26", 3378712.50, 1, 1647986.55, 0.0, 20),
])
def test_parsea_notas_reales_selae(nombre, rec, aciertan, premio, bote, jornada):
    """Textos extraídos con pdfplumber de las notas reales de SELAE (descargadas el 13/11/2026)."""
    d = pj.extraer_datos_nota((FIX / f"nota_real_{nombre}.txt").read_text(encoding="utf-8"))
    assert d["recaudacion_eur"] == rec and d["pleno15_acertantes"] == aciertan
    assert d["pleno15_premio_unitario"] == premio and d["bote_eur"] == bote and d["jornada"] == jornada
    assert d["apuestas_estimadas"] == pytest.approx(rec / 0.75)


def test_parsea_nota_con_importe_antes_de_la_frase():
    """pypdf devolvió el importe delante de 'La recaudación...'; el parser debe seguir leyéndolo."""
    d = pj.extraer_datos_nota("3.378.712,50 .-eurosLa recaudación de esta jornada ascendió a  " + chr(10) + "1.647.986,55Pleno al 15 1")
    assert d["recaudacion_eur"] == 3378712.5


def test_ev_no_fiable_sin_bote_ni_apuestas(tmp_path, monkeypatch):
    import json
    import registro_prospectivo as registro
    import recolector_publico as rp
    monkeypatch.setattr(registro, "REGISTRO", tmp_path / "registro.csv")
    monkeypatch.setattr(pj, "SALIDA_JSON", tmp_path / "j.json")
    monkeypatch.setattr(pj, "SALIDA_CSV", tmp_path / "j.csv")
    monkeypatch.setattr(rp, "DIR", tmp_path / "pub")
    monkeypatch.setattr(rp, "F_PUB", tmp_path / "pub/p.csv")
    monkeypatch.setattr(rp, "F_PLE", tmp_path / "pub/pl.csv")
    code = pj.main(["--sin-red", "--proximos", str(FIX / "proximos.json"), "--fecha", str(FIX / "fecha.json"),
                    "--estadisticas", str(FIX / "estadisticas.json"), "--ahora", "2026-11-12T10:00:00", "--no-registrar"])
    ev = json.loads((tmp_path / "j.json").read_text(encoding="utf-8"))["propuesta_ev"]
    assert code == 0 and ev["fiable"] is False and ev["estado"] == "no_fiable" and ev["ev_por_euro"] is None


def test_descargar_datos_nota_descarta_jornada_ajena(tmp_path, monkeypatch):
    """Solo se acepta la nota de la jornada anterior a la abierta; una nota de otra jornada se salta."""
    import datetime as dt

    notas = {"NOTA_DE_PRENSA_LA_QUINIELA_15_11_26.pdf": 21, "NOTA_DE_PRENSA_LA_QUINIELA_12_11_26.pdf": 20}
    for nombre in notas:
        (tmp_path / nombre).write_bytes(nombre.encode())
    monkeypatch.setattr(pj, "texto_pdf", lambda c: c.decode())
    monkeypatch.setattr(pj, "extraer_datos_nota", lambda t: {"jornada": notas[t], "bote_eur": 0.0, "apuestas_estimadas": 1.0})
    f = dt.date(2026, 11, 20)
    assert pj.descargar_datos_nota(f, tmp_path)["jornada"] == 21          # sin filtro: la más reciente
    assert pj.descargar_datos_nota(f, tmp_path, jornada_esperada=20)["jornada"] == 20
    assert pj.descargar_datos_nota(f, tmp_path, jornada_esperada=19) is None
