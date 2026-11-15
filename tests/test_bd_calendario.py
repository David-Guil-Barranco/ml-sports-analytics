"""Tests del calendario 2026/27 (src/bd/calendario). Los de datos reales se saltan si falta la caché o la BD."""
from __future__ import annotations

import shutil
import sqlite3
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src" / "bd" / "calendario"))

import cargar_calendario as cc  # noqa: E402
import descargar_calendario  # noqa: E402
import parser_openfootball_calendario as pof  # noqa: E402
import validaciones_calendario as val  # noqa: E402

MUESTRA = """\
= Spain Primera División 2026/27

# Date       Sat Aug 15 2026 - Sun May 30 2027 (288d)

▪ Matchday 1
  Sat Aug 15 2026
    19:30  Deportivo Alavés        v Getafe CF                3-0 (0-0)
    21:30  Sevilla FC              v Rayo Vallecano de Madrid  2-1
  Sun Aug 16
    17:00  Real Racing Club de Santander v Villarreal CF            2-2 (2-2)


▪ Matchday 2
  Sun Jan 3 2027
           Real Madrid CF          v Getafe CF
    21:00  Club Atlético de Madrid v Málaga CF

▪ Matchday 1
  Wed Aug 19
    21:00  Valencia CF             v Real Betis Balompié
"""


def test_parser_formato_irregular():
    p = pof.parsear(MUESTRA)
    assert len(p) == 6
    assert (p[0].jornada, p[0].fecha, p[0].hora_local, p[0].local, p[0].visitante, p[0].goles_local, p[0].goles_visitante) == \
        (1, "2026-08-15", "19:30", "Deportivo Alavés", "Getafe CF", 3, 0)
    assert p[1].goles_local == 2 and p[1].goles_visitante == 1          # marcador sin parcial
    assert p[2].local == "Real Racing Club de Santander" and p[2].visitante == "Villarreal CF"  # nombre largo
    assert p[3].fecha == "2027-01-03" and p[3].hora_local is None and p[3].goles_local is None  # año explícito, sin hora
    assert p[4].local == "Club Atlético de Madrid" and p[4].visitante == "Málaga CF"
    # cabecera repetida: el aplazado conserva su jornada original y la fecha sin año se infiere
    assert (p[5].jornada, p[5].fecha) == (1, "2026-08-19")


def test_parser_anio_por_mes():
    t = "▪ Matchday 9\n  Sun Feb 7\n    18:00  A v B\n  Sat Dec 12\n    18:00  C v D\n"
    assert [x.fecha for x in pof.parsear(t)] == ["2027-02-07", "2026-12-12"]


@pytest.mark.parametrize("texto", [
    "▪ Matchday 1\n  Mon Aug 15 2026\n    19:30  A v B\n",       # el 15/08/2026 es sábado
    "▪ Matchday 1\n  Sat Aug 15 2026\n    19:30  algo raro sin separador\n",
    "  Sat Aug 15 2026\n    19:30  A v B\n",                      # sin cabecera de jornada
    "▪ Matchday 1\n    19:30  A v B\n",                           # sin fecha
])
def test_parser_falla_con_entradas_malas(texto):
    with pytest.raises(pof.ErrorParseo):
        pof.parsear(texto)


def test_hora_utc_verano_e_invierno():
    assert cc._utc_desde_madrid("2026-08-15", "21:00") == "2026-08-15T19:00:00Z"
    assert cc._utc_desde_madrid("2027-01-03", "21:00") == "2027-01-03T20:00:00Z"
    assert cc._utc_desde_madrid("2027-01-03", None) is None


def test_estados_tsdb():
    assert cc.estado_tsdb({"strStatus": "FT"})[0] == "jugado"
    assert cc.estado_tsdb({"strStatus": "NS"})[0] == "programado"
    assert cc.estado_tsdb({"strStatus": None})[0] == "programado"
    assert cc.estado_tsdb({"strStatus": "NS", "strPostponed": "yes"})[0] == "aplazado"
    assert cc.estado_tsdb({"strStatus": "PST"})[0] == "aplazado"
    assert cc.estado_tsdb({"strStatus": "raro"})[0] == "otro"


@pytest.fixture()
def bd_minima(tmp_path):
    con = sqlite3.connect(tmp_path / "m.sqlite")
    con.executescript((RAIZ / "src" / "bd" / "esquema.sql").read_text(encoding="utf-8"))
    con.executemany("INSERT INTO competiciones VALUES (?,?,?)", [("SP1", "Primera", 1), ("SP2", "Segunda", 2)])
    con.executemany("INSERT INTO equipos VALUES (?,?)", [("Ath Madrid", "Ath Madrid"), ("Malaga", "Malaga"), ("Cadiz", "Cadiz")])
    con.executemany("INSERT INTO alias_equipo VALUES (?,?,?)", [("Cadiz", "football-data", "Cadiz")])
    con.commit()
    yield con
    con.close()


def test_resolutor_casa_y_falla_listando(bd_minima):
    alias = {"openfootball": {"Club Atlético de Madrid": "Ath Madrid", "Málaga CF": "Malaga"}}
    res = cc.Resolutor(bd_minima, alias)
    assert res("Club  Atlético de Madrid", "openfootball") == "Ath Madrid"   # espacios normalizados
    assert res("Cádiz", "thesportsdb") == "Cadiz"                            # alias de la BD sin acentos
    assert res("Equipo Raro FC", "openfootball") is None
    assert res("Otro Raro", "thesportsdb") is None
    with pytest.raises(cc.EquiposSinCasar) as e:
        res.comprobar()
    assert "Equipo Raro FC" in str(e.value) and "Otro Raro" in str(e.value)


def test_resolutor_alias_a_clave_inexistente(bd_minima):
    with pytest.raises(cc.EquiposSinCasar):
        cc.Resolutor(bd_minima, {"openfootball": {"X": "NoExiste"}})


def test_aplicar_y_vista_pendientes(bd_minima):
    base = dict(competicion_id="SP1", temporada=cc.TEMPORADA, jornada=1, hora_utc=None, estado="programado",
                estado_fuente="NS", resultado_fuente=None, fuente="t", licencia="t", url="u", capturado_utc="2026-11-15T00:00:00Z")
    filas = [dict(base, fecha="2026-08-15", local_id="Ath Madrid", visitante_id="Malaga"),
             dict(base, fecha="2026-08-16", local_id="Malaga", visitante_id="Ath Madrid", jornada=2)]
    assert cc.aplicar(bd_minima, filas) == 2
    assert len(cc.partidos_pendientes(bd_minima, "SP1")) == 2
    bd_minima.execute("""INSERT INTO partidos (competicion_id, temporada, jornada_aprox, fecha, local_id, visitante_id,
        goles_local, goles_visitante, resultado, fuente, licencia, url, archivo_origen)
        VALUES ('SP1', '2026-27', 1, '2026-08-15', 'Ath Madrid', 'Malaga', 1, 0, '1', 'f', 'l', 'u', 'a')""")
    pend = cc.partidos_pendientes(bd_minima, "SP1")
    assert [(r[3], r[6], r[7]) for r in pend] == [(2, "Malaga", "Ath Madrid")]
    assert cc.partidos_pendientes(bd_minima, "SP2") == []
    # recargar sustituye, no duplica
    cc.aplicar(bd_minima, filas)
    assert bd_minima.execute("SELECT COUNT(*) FROM calendario").fetchone()[0] == 2
    # un par repetido viola la restricción única
    with pytest.raises(sqlite3.IntegrityError):
        cc.aplicar(bd_minima, filas + [filas[0]])


# ---- datos reales (caché + BD de la fase 1) ----
BD_REAL = RAIZ / "data" / "bd" / "futbol.sqlite"
HAY_DATOS = (descargar_calendario.DIR_OF / "1-liga.txt").exists() and len(list(descargar_calendario.DIR_TSDB.glob("ronda_*.json"))) == descargar_calendario.JORNADAS_SP2 and BD_REAL.exists()


@pytest.fixture(scope="module")
def real(tmp_path_factory):
    if not HAY_DATOS:
        pytest.skip("falta la caché del calendario (descargar_calendario.py) o la BD de la fase 1")
    ruta = tmp_path_factory.mktemp("cal") / "r.sqlite"
    shutil.copy(BD_REAL, ruta)           # nunca se escribe en la BD real
    cc.construir(ruta)
    con = sqlite3.connect(ruta)
    yield con
    con.close()


def test_real_totales_y_reglas(real):
    r = val.resumen(real).set_index("division")
    assert (r.loc["SP1", "partidos"], r.loc["SP1", "equipos"], r.loc["SP1", "jornadas"]) == (380, 20, 38)
    assert (r.loc["SP2", "partidos"], r.loc["SP2", "equipos"], r.loc["SP2", "jornadas"]) == (462, 22, 42)
    assert val.problemas(real) == []


def test_real_cada_par_una_vez_y_equipos(real):
    for div, (n, jor, por_jor) in val.FORMATO.items():
        assert val.pares_faltantes(real, div) == []
        pe = val.por_equipo(real, div)
        assert set(pe.partidos) == {2 * (n - 1)} and set(pe.en_casa) == {n - 1} and set(pe.fuera) == {n - 1}
        assert len(val.jornadas_incompletas(real, div)) == 0


def test_real_equipos_son_los_de_partidos(real):
    for div in ("SP1", "SP2"):
        cal = {r[0] for r in real.execute("SELECT local_id FROM calendario WHERE competicion_id=?", (div,))}
        par = {r[0] for r in real.execute("SELECT local_id FROM partidos WHERE competicion_id=? AND temporada='2026-27'", (div,))}
        assert cal == par


def test_real_coincide_con_partidos(real):
    c = val.contraste_con_partidos(real).set_index("division")
    for div in ("SP1", "SP2"):
        assert c.loc[div, "sin_calendario"] == 0
        assert c.loc[div, "marcador_distinto"] == 0
    total = real.execute("SELECT COUNT(*) FROM calendario").fetchone()[0]
    jugados = real.execute("SELECT COUNT(*) FROM partidos WHERE temporada='2026-27'").fetchone()[0]
    pend = real.execute("SELECT COUNT(*) FROM partidos_pendientes").fetchone()[0]
    assert pend == total - jugados


def test_real_hora_y_licencia(real):
    assert real.execute("SELECT COUNT(*) FROM calendario WHERE licencia = '' OR url = '' OR capturado_utc = ''").fetchone()[0] == 0
    assert "CC0" in real.execute("SELECT DISTINCT licencia FROM calendario WHERE competicion_id='SP1'").fetchone()[0]
    assert "comunitario" in real.execute("SELECT DISTINCT licencia FROM calendario WHERE competicion_id='SP2'").fetchone()[0]
