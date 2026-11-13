"""Congelación de v1/v2 para la evaluación prospectiva 2026/27 y su efecto en el registro."""
from pathlib import Path
import datetime as dt
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/quiniela"))
import congelacion as cg  # noqa: E402
import registro_prospectivo as rp  # noqa: E402


def test_congelacion_real_intacta():
    """Guarda de la evaluación prospectiva: si falla, alguien ha cambiado código/parámetros/datos de v1 o v2."""
    e = cg.comprobar()
    assert e["existe"], "falta data/prospectivo_2026_27/congelacion_modelos.json"
    assert e["intacta"], e["cambios"]
    assert e["huellas"]["v1"] == e["huellas_congeladas"]["v1"] and e["huellas"]["v2"] == e["huellas_congeladas"]["v2"]


def _repo_falso(tmp_path, monkeypatch):
    for f in ("m1.py", "m2.py", "flujo.py", "data/laliga/SP1_0809.csv", "data/laliga/SP1_26-27_x.csv",
              "data/laliga/v2/params_elo_v2.json", "data/laliga/v2/rho_dc_v2.json"):
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / "m1.py").write_text("a = 1\n"); (tmp_path / "m2.py").write_text("b = 2\n")
    (tmp_path / "flujo.py").write_text("c = 3\n")
    (tmp_path / "data/laliga/SP1_0809.csv").write_text("x\n1\n")
    (tmp_path / "data/laliga/SP1_26-27_x.csv").write_text("x\n1\n")
    (tmp_path / "data/laliga/v2/params_elo_v2.json").write_text('{"k": 16}')
    (tmp_path / "data/laliga/v2/rho_dc_v2.json").write_text('{"rho": {"SP1": -0.02}}')
    monkeypatch.setattr(cg, "ROOT", tmp_path)
    monkeypatch.setattr(cg, "ARCHIVOS_MODELO", {"v1": ["m1.py"], "v2": ["m1.py", "m2.py"]})
    monkeypatch.setattr(cg, "ARCHIVOS_FLUJO", ["flujo.py"])
    return tmp_path / "man.json"


def test_crear_comprobar_y_detectar_cambios(tmp_path, monkeypatch):
    man = _repo_falso(tmp_path, monkeypatch)
    assert not cg.comprobar(man)["existe"]
    m = cg.crear(ruta=man)
    assert m["modelos"]["v1"]["huella"] != m["modelos"]["v2"]["huella"]
    assert "data/laliga/SP1_26-27_x.csv" not in m["datos_entrenamiento"]["archivos"]  # la temporada en curso no se congela
    with pytest.raises(FileExistsError):
        cg.crear(ruta=man)
    assert cg.comprobar(man)["intacta"]
    (tmp_path / "m1.py").write_bytes(b"a = 1\r\n")  # CRLF de Windows: misma huella
    assert cg.comprobar(man)["intacta"]
    (tmp_path / "data/laliga/SP1_26-27_x.csv").write_text("x\n1\n2\n")  # resultados nuevos de 26-27: no rompe
    (tmp_path / "flujo.py").write_text("c = 4\n")  # la herramienta cambia: aviso, no rompe
    e = cg.comprobar(man)
    assert e["intacta"] and e["flujo_cambiado"] == ["flujo.py"]
    (tmp_path / "m2.py").write_text("b = 3\n")
    e = cg.comprobar(man)
    assert not e["intacta"] and e["cambios"] == ["v2: m2.py"]
    (tmp_path / "data/laliga/SP1_0809.csv").write_text("x\n9\n")
    assert "datos: data/laliga/SP1_0809.csv" in cg.comprobar(man)["cambios"]
    m2 = cg.crear(ruta=man, forzar=True, motivo="prueba")
    assert m2["historial"][0]["huellas"]["v2"] == m["modelos"]["v2"]["huella"] and cg.comprobar(man)["intacta"]


def test_registro_se_niega_si_la_congelacion_no_coincide(tmp_path, monkeypatch):
    monkeypatch.setattr(rp, "estado_congelacion", lambda: {"intacta": False, "cambios": ["v2: src/laliga/v2/elo_v2.py"],
                                                           "huellas": {"v1": "a", "v2": "b", "flujo": "c"}})
    res = {"estado": "ok", "temporada": "26-27", "jornada": 1, "fecha_corte": "2026-11-13T00:00:00", "cierre": None,
           "partidos": []}
    with pytest.raises(ValueError, match="NO realizado"):
        rp.registrar(res, ruta=tmp_path / "r.csv", ahora=dt.datetime(2026, 11, 12, tzinfo=dt.timezone.utc))
    assert not (tmp_path / "r.csv").exists()


def test_registro_rechaza_archivo_con_otras_columnas(tmp_path, monkeypatch):
    ruta = tmp_path / "r.csv"
    ruta.write_text("reg_id,hash_prev,hash\n", encoding="utf-8")
    monkeypatch.setattr(rp, "estado_congelacion", lambda: {"intacta": True, "cambios": [], "huellas": {"v1": "a", "v2": "b", "flujo": "c"}})
    with pytest.raises(RuntimeError, match="otra versión"):
        rp.registrar({"estado": "ok", "jornada": 1, "temporada": "26-27", "partidos": []}, ruta=ruta)
