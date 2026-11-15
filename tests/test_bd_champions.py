"""Tests de la carga de la Champions (src/bd/champions). Usan una BD temporal; nunca tocan data/bd/futbol.sqlite."""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src" / "bd" / "champions"))

import cargar_champions as cc  # noqa: E402
import informe_champions  # noqa: E402
import parser_footballcsv as pfc  # noqa: E402
import parser_openfootball_champions as pof  # noqa: E402
from comun import normalizar  # noqa: E402

hay_cache = cc.CACHE.exists() and any((cc.CACHE / "openfootball").glob("*_cl.txt")) and any((cc.CACHE / "footballcsv").glob("*.csv"))
necesita_cache = pytest.mark.skipif(not hay_cache, reason="falta la caché: python src/bd/champions/descargar_champions.py")

EQUIPOS_ES = ["Real Madrid", "Barcelona", "Ath Madrid", "Valencia", "Sevilla", "La Coruna", "Villarreal", "Ath Bilbao", "Sociedad",
              "Malaga", "Celta", "Mallorca", "Betis", "Girona", "Osasuna"]


def bd_con_equipos(ruta: Path, ids=EQUIPOS_ES) -> None:
    con = sqlite3.connect(ruta)
    con.execute("CREATE TABLE equipos (id TEXT PRIMARY KEY, nombre TEXT NOT NULL)")
    con.executemany("INSERT INTO equipos VALUES (?,?)", [(i, i) for i in ids])
    con.execute("CREATE TABLE partidos_fase1 (x INTEGER)")  # tabla ajena: no debe tocarse
    con.execute("INSERT INTO partidos_fase1 VALUES (7)")
    con.commit()
    con.close()


# ---------------------------------------------------------------- parsers (sin red ni caché)

def test_normalizar():
    assert normalizar("Club Atlético de Madrid") == "atletico de madrid"
    assert normalizar("FC Nordsjælland") == "nordsjaelland"
    assert normalizar("Breiðablik") == "breidablik"
    assert normalizar("Real Madrid CF") == "real madrid"


def test_parser_openfootball_marcadores(tmp_path):
    f = tmp_path / "x.txt"
    f.write_text(
        "= UEFA Champions League 2015/16\n\n▪ Round of 16\n  Tue Mar 15 2016\n"
        "    20:45  Atlético Madrid (ESP)   v PSV Eindhoven (NED)      8-7 pen. 0-0 a.e.t. (0-0, 0-0)\n"
        "           Bayern München (GER)    v Juventus (ITA)           4-2 a.e.t. (2-2, 0-2)\n"
        "  Wed Mar 16\n"
        "           Real Madrid (ESP)       v Roma (ITA)               2-0 (1-0)\n"
        "           Lille (FRA)             v Inter (ITA)              0-0\n"
        "           Foo (ENG)               v Bar (ENG)\n", encoding="utf-8")
    ps, av = pof.parsear(f, "2015-16")
    assert len(ps) == 4 and len(av) == 1 and "sin resultado" in av[0]
    a, b, c, d = ps
    assert (a["gl"], a["gv"], a["etl"], a["etv"], a["pl"], a["pv"], a["hora"]) == (0, 0, 0, 0, 8, 7, "20:45")
    assert (b["gl"], b["gv"], b["etl"], b["etv"], b["htl"], b["htv"]) == (2, 2, 4, 2, 0, 2)
    assert (c["gl"], c["gv"], c["htl"], c["htv"], c["fecha"]) == (2, 0, 1, 0, "2016-03-16")
    assert d["htl"] is None and d["gl"] == 0
    assert a["ronda"] == "Octavos" and a["fase"] == "eliminatoria"


def test_parser_openfootball_ano_por_dia_de_la_semana(tmp_path):
    f = tmp_path / "x.txt"
    f.write_text("▪ Final\n  Sat Aug 23 2020\n    21:00  A (POR)   v B (GER)   1-0 (0-0)\n"
                 "▪ Quarterfinals\n  Fri Aug 14\n    21:00  C (ESP)   v D (ITA)   1-0 (0-0)\n", encoding="utf-8")
    ps, _ = pof.parsear(f, "2019-20")
    assert ps[0]["fecha"] == "2020-08-23" and ps[1]["fecha"] == "2020-08-14"


def test_parser_openfootball_cabecera_desconocida(tmp_path):
    f = tmp_path / "x.txt"
    f.write_text("▪ Ronda rara\n", encoding="utf-8")
    with pytest.raises(ValueError):
        pof.parsear(f, "2015-16")


def test_parser_footballcsv(tmp_path):
    f = tmp_path / "c.csv"
    f.write_text(
        "Stage,Round,Group,Date,Team 1,FT,HT,Team 2,∑FT,ET,P,Comments\n"
        "Knockout,Round of 16 | Leg 2,,(Tue) 17 Mar 2015 (W11),Atletico Madrid › ESP (8),1-0 (*),1-0,Bayer 04 Leverkusen › GER (10),1-1 (agg.),1-0 (a.e.t.),3-2 (pen.),\n"
        "Qualifying,Playoff Round | Leg 1,,(Wed) 20 Aug 2014 (W34),Foo › BUL (6),2-0,0-0,Bar › ROU (6),,,,\n"
        "Group,Matchday ?,A,(Tue) 16 Sep 2014 (W38),Real Madrid › ESP (1),5-1,3-0,Basel › SUI (2),,,,\n", encoding="utf-8")
    ps, av = pfc.parsear(f, "2014-15")
    assert not av and len(ps) == 3
    k, q, g = ps
    assert (k["gl"], k["gv"], k["etl"], k["etv"], k["pl"], k["pv"], k["ida_vuelta"], k["fase"]) == (1, 0, 1, 0, 3, 2, "vuelta", "eliminatoria")
    assert q["clasificatoria"] == 1 and q["htl"] is None  # HT de relleno en la clasificatoria
    assert g["fase"] == "grupos" and g["grupo"] == "A" and (g["htl"], g["htv"]) == (3, 0)


def test_esperado_formatos():
    assert cc.esperado("2019-20")[0] == 119
    assert cc.esperado("2010-11")[0] == 125
    assert cc.esperado("2024-25")[0] == 189
    assert cc.esperado("1992-93")[0] == 74


def test_clubes_espanol_sin_casar_falla(tmp_path):
    alias = tmp_path / "a.json"
    alias.write_text(json.dumps({"espanoles": {}, "alias": {}}), encoding="utf-8")
    cl = cc.Clubes(alias)
    filas = [{"local_nombre": "Racing Santander", "local_pais": "ESP", "visit_nombre": "Foo FC", "visit_pais": "ENG",
              "fuente": "t"}]
    with pytest.raises(cc.ErrorCarga) as e:
        cc.resolver_clubes(filas, cl)
    assert "Racing Santander" in str(e.value)


def test_clubes_espanol_enlaza_con_equipos(tmp_path):
    alias = tmp_path / "a.json"
    alias.write_text(json.dumps({"espanoles": {"atletico madrid": "Ath Madrid"}, "alias": {"ENG|man utd": "ENG|manchester united"}}),
                     encoding="utf-8")
    cl = cc.Clubes(alias, {"Ath Madrid"})
    assert cl.clave("Atlético Madrid", "ESP", "t") == "Ath Madrid|ESP"
    assert cl.clubes["Ath Madrid|ESP"]["equipo_id"] == "Ath Madrid"
    assert cl.clave("Man Utd", "ENG", "t") == cl.clave("Manchester United FC", "ENG", "t") == "manchester united|ENG"
    cl2 = cc.Clubes(alias, {"Otro"})
    with pytest.raises(cc.ErrorCarga):
        cl2.clave("Atlético Madrid", "ESP", "t")


def test_ida_vuelta_derivada():
    base = dict(fase="eliminatoria", clasificatoria=0, temporada="2015-16", ronda="Octavos", ida_vuelta=None, comentarios=None)
    filas = [dict(base, fecha="2016-03-15", local_id="a|X", visitante_id="b|Y"),
             dict(base, fecha="2016-02-20", local_id="b|Y", visitante_id="a|X"),
             dict(base, fecha="2016-02-21", local_id="c|X", visitante_id="d|Y")]
    cc.completar_ida_vuelta(filas)
    assert [f["ida_vuelta"] for f in filas] == ["vuelta", "ida", "unico"]


def test_cargar_sin_tabla_equipos_falla(tmp_path):
    ruta = tmp_path / "v.sqlite"
    sqlite3.connect(ruta).close()
    with pytest.raises(cc.ErrorCarga):
        cc.cargar(ruta)


# ---------------------------------------------------------------- carga real (con caché) en BD temporal

@pytest.fixture(scope="module")
def bd(tmp_path_factory):
    ruta = tmp_path_factory.mktemp("champions") / "t.sqlite"
    bd_con_equipos(ruta)
    r1 = cc.cargar(ruta)
    con = sqlite3.connect(ruta)
    yield con, ruta, r1
    con.close()


@necesita_cache
def test_partidos_por_temporada_cuadran(bd):
    con, _, _ = bd
    filas = dict(con.execute("SELECT temporada, COUNT(*) FROM champions_partidos WHERE clasificatoria=0 GROUP BY 1"))
    assert len(filas) == 34
    for t, n in filas.items():
        assert n == cc.esperado(t)[0], t
    assert filas["2019-20"] == 119 and filas["2025-26"] == 189 and filas["2005-06"] == 125


@necesita_cache
def test_sin_duplicados_y_todos_con_clave(bd):
    con, _, _ = bd
    q = lambda s: con.execute(s).fetchone()[0]  # noqa: E731
    assert q("SELECT COUNT(*) FROM (SELECT 1 FROM champions_partidos GROUP BY temporada,clasificatoria,ronda,fecha,local_id,visitante_id HAVING COUNT(*)>1)") == 0
    assert q("SELECT COUNT(*) FROM champions_partidos WHERE local_id NOT IN (SELECT clave FROM champions_clubes) OR visitante_id NOT IN (SELECT clave FROM champions_clubes)") == 0
    assert q("SELECT COUNT(*) FROM champions_clubes WHERE equipo_id IS NOT NULL AND equipo_id NOT IN (SELECT id FROM equipos)") == 0
    assert q("SELECT COUNT(*) FROM champions_partidos WHERE goles_local IS NULL OR goles_visitante IS NULL") == 0


@necesita_cache
def test_clubes_espanoles_enlazados(bd):
    con, _, _ = bd
    n_es = con.execute("SELECT COUNT(*) FROM champions_clubes WHERE pais='ESP'").fetchone()[0]
    n_enl = con.execute("SELECT COUNT(*) FROM champions_clubes WHERE pais='ESP' AND equipo_id IS NOT NULL").fetchone()[0]
    assert n_es == n_enl > 10
    assert con.execute("SELECT equipo_id FROM champions_clubes WHERE clave='Ath Madrid|ESP'").fetchone()[0] == "Ath Madrid"


@necesita_cache
def test_finales_conocidas(bd):
    con, _, _ = bd
    f = con.execute("""SELECT l.nombre, v.nombre, goles_local, goles_visitante, prorroga_local, penaltis_local, penaltis_visitante
                       FROM champions_partidos p JOIN champions_clubes l ON l.clave=p.local_id JOIN champions_clubes v ON v.clave=p.visitante_id
                       WHERE temporada='2015-16' AND ronda='Final' AND clasificatoria=0""").fetchall()
    assert len(f) == 1
    assert f[0][2:] == (1, 1, 1, 5, 3)  # Real Madrid - Atlético, 1-1 a los 90', 5-3 en los penaltis
    r = con.execute("""SELECT goles_local, goles_visitante, goles_ht_local, goles_ht_visitante FROM champions_partidos p
                       WHERE temporada='2011-12' AND fecha='2011-09-14' AND local_id='manchester city|ENG'""").fetchone()
    assert r == (1, 1, 0, 0)


@necesita_cache
def test_contraste_solape(bd):
    con, _, _ = bd
    estados = dict(con.execute("SELECT estado, COUNT(*) FROM champions_contraste GROUP BY 1"))
    total = sum(estados.values())
    assert total == 625  # 5 temporadas x 125
    assert estados.get("solo_openfootball", 0) == 0 and estados.get("solo_footballcsv", 0) == 0
    # las discrepancias reales se quedan registradas, no se ocultan
    assert estados.get("discrepa", 0) == con.execute("SELECT COUNT(*) FROM champions_contraste WHERE detalle<>'' AND estado='discrepa'").fetchone()[0]
    # ninguna discrepancia en marcador final, prórroga o penaltis
    assert con.execute("SELECT COUNT(*) FROM champions_contraste WHERE estado='discrepa' AND (detalle LIKE '%FT%' OR detalle LIKE '%prórroga%' OR detalle LIKE '%penaltis%')").fetchone()[0] == 0


@necesita_cache
def test_idempotente_y_no_toca_otras_tablas(bd):
    con, ruta, r1 = bd
    antes = con.execute("SELECT COUNT(*) FROM champions_partidos").fetchone()[0]
    r2 = cc.cargar(ruta)
    assert r1 == r2
    con2 = sqlite3.connect(ruta)
    try:
        assert con2.execute("SELECT COUNT(*) FROM champions_partidos").fetchone()[0] == antes
        assert con2.execute("SELECT x FROM partidos_fase1").fetchone()[0] == 7
        assert con2.execute("SELECT COUNT(*) FROM equipos").fetchone()[0] == len(EQUIPOS_ES)
    finally:
        con2.close()


@necesita_cache
def test_falla_si_un_espanol_no_esta_en_equipos(tmp_path):
    ruta = tmp_path / "t.sqlite"
    bd_con_equipos(ruta, ids=[i for i in EQUIPOS_ES if i != "Valencia"])
    with pytest.raises(cc.ErrorCarga) as e:
        cc.cargar(ruta)
    assert "Valencia" in str(e.value)
    con = sqlite3.connect(ruta)
    try:
        assert con.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='champions_partidos'").fetchone()[0] == 0
    finally:
        con.close()


@necesita_cache
def test_informe_se_genera(bd, tmp_path):
    _, ruta, _ = bd
    salida = informe_champions.generar(ruta, tmp_path / "inf.md")
    txt = salida.read_text(encoding="utf-8")
    assert "todas las temporadas cuadran" in txt and "## Contraste entre fuentes" in txt
