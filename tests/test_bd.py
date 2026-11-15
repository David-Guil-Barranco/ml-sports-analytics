"""Tests de la base de datos local (src/bd). Recrean la BD en un directorio temporal."""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src" / "bd"))

import cargar  # noqa: E402
import consultas  # noqa: E402
import equipos  # noqa: E402
import validaciones as val  # noqa: E402

pytestmark = pytest.mark.skipif(
    not (cargar.DIR_CACHE.exists() and any(cargar.DIR_CACHE.glob("*.csv"))),
    reason="falta la caché de data/externos/football_data_historico (python src/bd/descargar_historico.py)")


@pytest.fixture(scope="module")
def bd(tmp_path_factory):
    ruta = tmp_path_factory.mktemp("bd") / "t.sqlite"
    resumen = cargar.crear_bd(ruta)
    con = sqlite3.connect(ruta)
    yield con, ruta, resumen
    con.close()


def test_cobertura_temporadas(bd):
    con, _, _ = bd
    t = val.tabla_temporadas(con)
    sp1 = t[t.competicion == "SP1"].temporada
    sp2 = t[t.competicion == "SP2"].temporada
    assert sp1.min() == "1993-94" and sp1.max() == "2026-27" and len(sp1) == 34
    assert sp2.min() == "1996-97" and sp2.max() == "2026-27" and len(sp2) == 31


def test_partidos_por_temporada_son_equipos_por_equipos_menos_uno(bd):
    assert val.temporadas_con_discrepancia(bd[0]) == []


def test_sin_duplicados(bd):
    assert val.duplicados(bd[0]) == []


def test_resultado_coherente_con_goles(bd):
    assert val.resultado_incoherente(bd[0]) == []


def test_todos_los_equipos_tienen_clave(bd):
    assert val.equipos_sin_clave(bd[0]) == []


def test_local_visitante_equilibrado(bd):
    assert val.local_visitante_equilibrado(bd[0]) == []


def test_sin_incidencias_de_carga(bd):
    con, _, _ = bd
    assert con.execute("SELECT COUNT(*) FROM incidencias_carga").fetchone()[0] == 0


def test_claves_conocidas_y_alias(bd):
    con, _, _ = bd
    assert con.execute("SELECT id FROM equipos WHERE id='Ath Madrid'").fetchone()
    # variantes del mismo club unidas; clubes distintos separados
    assert equipos.clave_equipo("Villareal") == "Villarreal"
    ids = {r[0] for r in con.execute("SELECT id FROM equipos")}
    assert "Villareal" not in ids and {"Extremadura", "Extremadura UD"} <= ids
    alias = dict(con.execute("SELECT alias, equipo_id FROM alias_equipo WHERE fuente='football-data'"))
    assert alias["Villareal"] == "Villarreal"
    assert con.execute("SELECT equipo_id FROM alias_equipo WHERE alias='atletico madrid' AND fuente='modelo_team_key'").fetchone()[0] == "Ath Madrid"


def test_cruce_con_historico_del_proyecto(bd):
    con, _, _ = bd
    agg = val.cruce_agregado(con)
    if agg is None:
        pytest.skip("no existe evaluacion_sp1_sp2_walk_forward.csv")
    assert len(agg) == 34
    assert (agg.diferencia == 0).all(), agg[agg.diferencia != 0].to_string()


def test_cruce_partido_a_partido(bd):
    con, _, _ = bd
    pp = val.cruce_partido_a_partido(con)
    if pp is None:
        pytest.skip("no existe predicciones_sp1_sp2_walk_forward.csv (se regenera con el pipeline)")
    assert pp["n_solo_proyecto"] == 0 and pp["n_solo_bd"] == 0 and pp["nombres_sin_clave"] == 0


def test_cuotas_y_estadisticas(bd):
    con, _, _ = bd
    assert con.execute("SELECT COUNT(*) FROM cuotas WHERE h <= 1 OR d <= 1 OR a <= 1").fetchone()[0] == 0
    # 2025-26: hay cuota media y de cierre y estadísticas
    n = con.execute("SELECT COUNT(*) FROM partidos p JOIN cuotas c ON c.partido_id=p.id "
                    "WHERE p.temporada='2025-26' AND c.casa='Avg' AND c.tipo='cierre'").fetchone()[0]
    assert n > 800
    assert con.execute("SELECT COUNT(*) FROM estadisticas_partido s JOIN partidos p ON p.id=s.partido_id "
                       "WHERE p.temporada='2025-26'").fetchone()[0] > 800


def test_idempotente(bd, tmp_path):
    con, _, resumen = bd
    ruta2 = tmp_path / "otra.sqlite"
    assert cargar.crear_bd(ruta2) == resumen
    con2 = sqlite3.connect(ruta2)
    q = "SELECT competicion_id, temporada, fecha, local_id, visitante_id, goles_local, goles_visitante, jornada_aprox FROM partidos ORDER BY id"
    assert con.execute(q).fetchall() == con2.execute(q).fetchall()
    assert con.execute("SELECT * FROM cuotas ORDER BY 1,2,3").fetchall() == con2.execute("SELECT * FROM cuotas ORDER BY 1,2,3").fetchall()
    con2.close()
    cargar.crear_bd(ruta2)  # sobre una BD existente: se recrea sin error


def test_clasificacion_final_y_por_jornada(bd):
    con, _, _ = bd
    c = consultas.clasificacion(con, "SP1", "2025-26")
    assert len(c) == 20 and (c.PJ == 38).all()
    assert c.GF.sum() == c.GC.sum()
    assert c.Pts.sum() == 3 * c.G.sum() + c.E.sum()
    assert list(c.puesto) == list(range(1, 21))
    j1 = consultas.clasificacion(con, "SP1", "2025-26", jornada=1)
    assert len(j1) == 20 and (j1.PJ == 1).all()
    j10 = consultas.clasificacion(con, "SP1", "2025-26", jornada=10)
    assert j10.PJ.max() <= 10
    corte = consultas.clasificacion(con, "SP2", "2025-26", fecha_corte="2025-10-01")
    assert 0 < corte.PJ.max() < 22
    assert consultas.clasificacion(con, "SP1", "1900-01").empty


def test_exportar_excel(bd, tmp_path):
    con, _, _ = bd
    c = consultas.clasificacion(con, "SP1", "2025-26")
    ruta = consultas.exportar_excel(c, tmp_path / "x.xlsx", "SP1_2025-26")
    leido = pd.read_excel(ruta)
    assert len(leido) == 20 and list(leido.columns) == list(c.columns)


def test_cli_clasificacion(bd, tmp_path, monkeypatch, capsys):
    _, ruta, _ = bd
    monkeypatch.setattr(consultas, "RUTA_BD", ruta)
    monkeypatch.setattr(consultas, "conectar", lambda r=ruta: sqlite3.connect(r))
    assert consultas.main(["clasificacion", "--division", "SP1", "--temporada", "2025-26", "--jornada", "5",
                           "--excel", str(tmp_path / "o.xlsx")]) == 0
    assert (tmp_path / "o.xlsx").exists()
    assert consultas.main(["sql", "DELETE FROM partidos"]) == 1


def test_lector_tolerante(tmp_path):
    f = tmp_path / "SP1_x.csv"
    f.write_bytes("Div,Date,HomeTeam,AwayTeam,FTHG,FTAG,FTR\nSP1,05/09/93,Bar\xe7a,Real,2,1,H,extra\n,,,,,,\nSP1,06/09/93,A,B\n".encode("latin-1"))
    filas = cargar.leer_csv(f)
    assert len(filas) == 2 and filas[0]["HomeTeam"] == "Barça" and filas[1]["FTHG"] == ""
    assert cargar.parsear_fecha("05/09/93", 1993) == "1993-09-05"
    assert cargar.parsear_fecha("15/05/94", 1993) == "1994-05-15"
    assert cargar.parsear_fecha("15/05/2024", 2023) == "2024-05-15"
    assert cargar.parsear_fecha("xx", 2023) is None
