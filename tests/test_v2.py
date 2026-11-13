"""Tests del modelo v2: sin fuga temporal en Elo v2 y predicción de extremo a extremo."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
for sub in ("src/laliga", "src/laliga/v2"):
    sys.path.insert(0, str(ROOT / sub))

import elo_v2  # noqa: E402


def _p(res):
    filas = []
    for local, vis, gl, gv, dia, season in res:
        filas.append({"kickoff": pd.Timestamp("2025-08-01") + pd.Timedelta(days=dia), "season": season,
                      "division": "SP1", "home_key": local, "away_key": vis,
                      "home_goals": gl, "away_goals": gv,
                      "target": 0 if gl > gv else 1 if gl == gv else 2})
    return pd.DataFrame(filas)


def test_elo2_no_ve_su_propio_resultado():
    base = [("A", "B", 1, 0, 0, "25-26"), ("C", "D", 0, 0, 7, "25-26")]
    a = elo_v2.build_elo_v2(_p(base + [("A", "C", 9, 0, 14, "25-26")]))
    b = elo_v2.build_elo_v2(_p(base + [("A", "C", 0, 1, 14, "25-26")]))
    for col in ("elo2_signed", "elo2_abs", "hfa_edge"):
        assert a[col].iloc[-1] == b[col].iloc[-1]


def test_elo2_partidos_simultaneos_independientes():
    a = elo_v2.build_elo_v2(_p([("A", "B", 5, 0, 0, "25-26"), ("B", "C", 1, 1, 0, "25-26")]))
    b = elo_v2.build_elo_v2(_p([("A", "B", 0, 5, 0, "25-26"), ("B", "C", 1, 1, 0, "25-26")]))
    assert a.loc[a.home_key == "B", "elo2_signed"].item() == b.loc[b.home_key == "B", "elo2_signed"].item()


def test_elo2_regresion_a_la_media_entre_temporadas():
    # con lam=1 el Elo de un equipo vuelve a la media de su división al cambiar de temporada
    prm = elo_v2.ParamsElo(lam=1.0)
    m = _p([("A", "B", 4, 0, 0, "24-25"), ("A", "B", 0, 0, 400, "25-26")])
    e = elo_v2.build_elo_v2(m, prm)
    assert abs(e.elo2_signed.iloc[1] - elo_v2.HFA / 400.0) < 1e-9


@pytest.mark.skipif(not (ROOT / "data/laliga/v2/params_elo_v2.json").exists(), reason="faltan parámetros v2")
def test_prediccion_v2_extremo_a_extremo():
    import predecir_v2 as pv
    import evaluar_historico_sp1_sp2 as ev
    hist = ev.load_spain()
    fut = pd.DataFrame({"Div": ["SP1", "SP2"], "Date": ["20/08/2026"] * 2,
                        "HomeTeam": ["Barcelona", "Almeria"], "AwayTeam": ["Real Madrid", "Leganes"]})
    res = pv.predecir(hist, pv._normalizar(fut, "26-27"), "26-27")
    p = res[["p_1_v2", "p_X_v2", "p_2_v2"]].to_numpy()
    assert len(res) == 2 and np.allclose(p.sum(1), 1) and (p > 0).all()


# ---------------- predecir_jornada y registro prospectivo ----------------
def _sample_json():
    p = lambda n: {"n": n, "local": f"L{n}", "visitante": f"V{n}", "division": "SP1", "en_modelo": True,  # noqa: E731
                   "fuente_prob": "modelo", "publico_pct": None, "avisos": [],
                   "v1": {"p": [0.5, 0.3, 0.2], "signo": "1"}, "v2": {"p": [0.45, 0.3, 0.25], "signo": "1"}}
    return {"estado": "ok", "temporada": "26-27", "jornada": 99, "fecha_corte": "2026-11-13T00:00:00",
            "cierre": "14/11/2026 14:00", "partidos": [p(n) for n in range(1, 15)]}


def _congelacion_ok():
    return {"intacta": True, "cambios": [], "huellas": {"v1": "hv1", "v2": "hv2", "flujo": "hf"}}


def test_registro_prospectivo_append_only_y_detecta_manipulacion(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "src/quiniela"))
    import registro_prospectivo as rp
    monkeypatch.setattr(rp, "REGISTRO", tmp_path / "reg.csv")
    monkeypatch.setattr(rp, "estado_congelacion", _congelacion_ok)
    assert rp.verificar()[0]
    ahora = __import__("datetime").datetime(2026, 11, 12, 10, tzinfo=__import__("datetime").timezone.utc)
    rp.registrar(_sample_json(), ahora=ahora)
    rp.registrar(_sample_json(), ahora=ahora)
    ok, msg = rp.verificar()
    assert ok and "14 filas" in msg and "1 congelaciones" in msg
    txt = (tmp_path / "reg.csv").read_text(encoding="utf-8").replace("0.45", "0.99", 1)
    (tmp_path / "reg.csv").write_text(txt, encoding="utf-8")
    assert not rp.verificar()[0]


def test_registro_fecha_cierre_hash_y_forzado(tmp_path, monkeypatch):
    import datetime as dt
    sys.path.insert(0, str(ROOT / "src/quiniela"))
    import registro_prospectivo as rp
    ruta = tmp_path / "prospectivo.csv"
    monkeypatch.setattr(rp, "estado_congelacion", _congelacion_ok)
    version = ["h1"]
    monkeypatch.setattr(rp, "version_codigo", lambda *_: version[0])
    muestra = _sample_json()
    antes = dt.datetime(2026, 11, 14, 12, 59, tzinfo=dt.timezone.utc)  # 13:59 en Madrid (CET en invierno)
    despues = dt.datetime(2026, 11, 14, 13, 1, tzinfo=dt.timezone.utc)
    rp.registrar(muestra, ruta=ruta, ahora=antes)
    with pytest.raises(ValueError, match="cierre ya pasó"):
        rp.registrar({**muestra, "jornada": 100}, ruta=ruta, ahora=despues)
    duplicado = rp.registrar(muestra, ruta=ruta, ahora=antes)
    assert "no se duplica" in duplicado
    version[0] = "h2"
    rp.registrar(muestra, ruta=ruta, ahora=antes)
    assert len(pd.read_csv(ruta)) == 28  # misma jornada, nuevo hash/código
    assert rp.verificar(ruta)[0]
    rp.registrar({**muestra, "jornada": 100}, ruta=ruta, ahora=despues, permitir_despues_cierre=True)
    assert rp.verificar(ruta)[0]


def test_resolver_equipos_y_viernes_de_corte():
    sys.path.insert(0, str(ROOT / "src/quiniela"))
    import datetime as dt
    import predecir_jornada as pj
    assert pj.viernes_semana(dt.date(2026, 11, 15)) == dt.datetime(2026, 11, 13)  # domingo -> viernes anterior
    assert pj.viernes_semana(dt.date(2026, 11, 13)) == dt.datetime(2026, 11, 13)
    cat = {"real madrid": {"key": "k", "division": "SP1", "name_key": "real madrid"}}
    assert pj.resolver("Real Madrid (m)", cat) is not None
    assert pj.resolver("Real Madrid (f)", cat) is None
    assert pj.resolver("Bélgica (m)", cat) is None


def test_predecir_jornada_con_fixtures_sin_red(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "src/quiniela"))
    import json
    import predecir_jornada as pj
    import registro_prospectivo as registro
    monkeypatch.setattr(registro, "REGISTRO", tmp_path / "registro.csv")
    monkeypatch.setattr(pj, "SALIDA_JSON", tmp_path / "j.json")
    monkeypatch.setattr(pj, "SALIDA_CSV", tmp_path / "j.csv")
    import recolector_publico as rp
    monkeypatch.setattr(rp, "DIR", tmp_path / "pub")
    monkeypatch.setattr(rp, "F_PUB", tmp_path / "pub/p.csv")
    monkeypatch.setattr(rp, "F_PLE", tmp_path / "pub/pl.csv")
    fx = ROOT / "tests/fixtures/quiniela"
    code = pj.main(["--sin-red", "--proximos", str(fx / "proximos.json"), "--fecha", str(fx / "fecha.json"),
                    "--estadisticas", str(fx / "estadisticas.json"), "--ahora", "2026-11-12T10:00:00",
                    "--apuestas", "4500000", "--bote", "0"])
    d = json.loads((tmp_path / "j.json").read_text(encoding="utf-8"))
    assert code == 0 and d["estado"] == "ok" and d["schema_version"] == 2 and len(d["partidos"]) == 14
    assert d["modelo_oficial"] == "v2" and d["propuesta"]["modelo"] == "v2" and d["propuesta_archivada"]["modelo"] == "v1"
    ev = d["propuesta_ev"]
    assert ev and len(ev["signos_por_partido"]) == 14 and ev["columnas"] <= 8 and ev["ev_por_euro"] > 0
    assert (tmp_path / "pub/p.csv").exists()
    for p in d["partidos"]:
        assert abs(sum(p["v1"]["p"]) - 1) < 1e-3 and abs(sum(p["v2"]["p"]) - 1) < 1e-3
    assert len(d["propuesta"]["signos_por_partido"]) == 14 and d["propuesta"]["columnas"] <= 8
    assert (tmp_path / "j.csv").exists()
    # registro prospectivo ACTIVO: cada predicción antes del cierre congela v1 y v2 en paralelo
    import congelacion as cg
    reg = pd.read_csv(tmp_path / "registro.csv")
    hu = cg.comprobar()["huellas"]
    assert len(reg) == 14 and set(reg.huella_v1) == {hu["v1"]} and set(reg.huella_v2) == {hu["v2"]}
    en = reg[reg.en_modelo]
    assert len(en) == 9 and (en.p1_v1 != en.p1_v2).any() and registro.verificar(tmp_path / "registro.csv")[0]
    assert any("Registrada la congelación R0001" in x for x in d["avisos"])


def test_predecir_jornada_escribe_json_aunque_falle_el_registro(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "src/quiniela"))
    import json
    import predecir_jornada as pj
    import registro_prospectivo as registro
    import recolector_publico as rp
    (tmp_path / "registro.csv").write_text("columnas,de,otra,version\n", encoding="utf-8")
    monkeypatch.setattr(registro, "REGISTRO", tmp_path / "registro.csv")
    monkeypatch.setattr(pj, "SALIDA_JSON", tmp_path / "j.json")
    monkeypatch.setattr(pj, "SALIDA_CSV", tmp_path / "j.csv")
    monkeypatch.setattr(rp, "DIR", tmp_path / "pub")
    monkeypatch.setattr(rp, "F_PUB", tmp_path / "pub/p.csv")
    monkeypatch.setattr(rp, "F_PLE", tmp_path / "pub/pl.csv")
    fx = ROOT / "tests/fixtures/quiniela"
    code = pj.main(["--sin-red", "--proximos", str(fx / "proximos.json"), "--fecha", str(fx / "fecha.json"),
                    "--ahora", "2026-11-12T10:00:00", "--sin-ev"])
    d = json.loads((tmp_path / "j.json").read_text(encoding="utf-8"))
    assert code == 0 and d["estado"] == "ok"
    assert any(x.startswith("Registro prospectivo no realizado") for x in d["avisos"])


def test_predecir_jornada_escribe_estado_error(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "src/quiniela"))
    import json
    import predecir_jornada as pj
    monkeypatch.setattr(pj, "SALIDA_JSON", tmp_path / "j.json")
    monkeypatch.setattr(pj, "SALIDA_CSV", tmp_path / "j.csv")
    assert pj.main(["--sin-red", "--proximos", str(tmp_path / "no.json"), "--fecha", "x"]) == 1
    assert json.loads((tmp_path / "j.json").read_text(encoding="utf-8"))["estado"] == "error"
