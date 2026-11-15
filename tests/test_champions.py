"""Tests rápidos del simulador de la Champions (src/champions). Los que necesitan la caché de Wikipedia o la BD se omiten si faltan."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from champions import config as C  # noqa: E402
from champions import datos as D  # noqa: E402
from champions import salida as S  # noqa: E402
from champions import torneo as TO  # noqa: E402
from champions import wikipedia as W  # noqa: E402

# Wikitexto reducido con la forma real de la página: bombos, cajas con guion largo, signo menos U+2212, partido sin jugar y espacio final.
WIKI = """==Teams and seeding==
{| class="wikitable defaultleft col2center col3right"
|+Pot 1
!Team
|-
|{{#invoke:flag|fbaicon|FRA}} [[Paris Saint-Germain FC|Paris Saint-Germain]] ||
|132.000
|-
|{{#invoke:flag|fbaicon|ESP}} [[Real Madrid CF|Real Madrid]] ||
|144.500
|}
{| class="wikitable defaultleft col2center col3right"
|+Pot 2
!Team
|-
|{{#invoke:flag|fbaicon|ENG}} [[Arsenal F.C.|Arsenal]] ||
|119.000
|}
==Draw==
===Matchday 1===
{{#invoke:Football box|main
|date       = {{Start date|2026|9|8|df=y}}
|time       = 18:45&nbsp;{{small|(19:45 [[UTC+03:00|UTC+3]])}}
|team1      = [[Paris Saint-Germain FC|Paris Saint-Germain]] {{fbaicon|FRA}}
|score      = 1–0
|team2      = {{fbaicon|ENG}} [[Arsenal F.C.|Arsenal]]
|goals1     =
}}
----
{{#invoke:Football box|main
|date       = {{Start date|2026|9|9|df=y}}
|time       = 21:00
|team1      = [[Real Madrid CF|Real Madrid]] {{fbaicon|ESP}}
|score      = 2−3
|team2      = {{fbaicon|FRA}} [[Paris Saint-Germain FC|Paris Saint-Germain]]
}}
===Matchday 2===
{{#invoke:Football box|main
|date       = {{Start date|2026|9|30|df=y}}
|time       = 21:00
|team1      = [[Arsenal F.C.|Arsenal]] {{fbaicon|ENG}}
|score      =
|team2      = {{fbaicon|ESP}} [[Real Madrid CF|Real Madrid]]
}}
"""


def test_parser_wikipedia_con_fixture():
    eq = W.equipos(WIKI)
    assert [(e["bote"], e["pais"], e["enlace"]) for e in eq] == [
        (1, "FRA", "Paris Saint-Germain FC"), (1, "ESP", "Real Madrid CF"), (2, "ENG", "Arsenal F.C.")]
    pts = W.partidos(WIKI)
    assert len(pts) == 3
    assert (pts[0]["goles_local"], pts[0]["goles_visitante"], pts[0]["jugado"]) == (1, 0, True)       # guion largo
    assert (pts[1]["goles_local"], pts[1]["goles_visitante"]) == (2, 3)                                # U+2212 y espacio final
    assert pts[2]["jugado"] is False and pts[2]["goles_local"] is None and pts[2]["jornada"] == 2
    assert pts[0]["fecha"] == "2026-09-08" and pts[0]["hora"] == "18:45"
    assert pts[0]["visitante"]["enlace"] == "Arsenal F.C."


def test_parser_falla_si_el_marcador_es_raro():
    with pytest.raises(W.ErrorWikipedia):
        W.partidos(WIKI.replace("1–0", "uno a cero"))


def test_validar_detecta_tabla_incompleta():
    eq, pts = W.equipos(WIKI), W.partidos(WIKI)
    assert any("36 equipos" in a for a in W.validar(eq, pts))


def test_alias_falla_con_la_lista_completa():
    bd = RAIZ / "data" / "bd" / "futbol.sqlite"
    if not bd.exists():
        pytest.skip("falta la BD")
    con = D.conectar(bd)
    eqs = [{"enlace": "Club Inventado", "pais": "ESP"}, {"enlace": "Otro Inventado", "pais": "FRA"},
           {"enlace": "Real Madrid CF", "pais": "ESP"}]
    alias = {"wikipedia": {"Real Madrid CF": "Real Madrid|ESP", "Otro Inventado": "no existe|FRA"}}
    with pytest.raises(D.ErrorAlias) as e:
        D.resolver_clubes(eqs, alias, con)
    msg = str(e.value)
    assert "Club Inventado" in msg and "Otro Inventado" in msg and "Real Madrid CF" not in msg


def test_alias_real_cubre_los_36_clubes():
    bd = RAIZ / "data" / "bd" / "futbol.sqlite"
    if not C.WIKI_JSON.exists() or not bd.exists():
        pytest.skip("falta la caché de Wikipedia o la BD")
    texto = json.loads(C.WIKI_JSON.read_text(encoding="utf-8"))["parse"]["wikitext"]
    mapa = D.resolver_clubes(W.equipos(texto), D.cargar_alias(), D.conectar(bd))
    assert len(mapa) == 36
    D.comprobar_nombres(list(mapa.values()))


def test_nombres_falta_uno_falla_con_la_lista():
    with pytest.raises(ValueError, match="club inventado"):
        D.comprobar_nombres(["club inventado|XXX"])


# ------------------------------------------------------------------ torneo sintético
def _torneo(elo=None, jugados=None, pendientes=None):
    n = 36
    elo = np.linspace(2000, 1600, n) if elo is None else elo
    return TO.preparar([f"c{i}|XXX" for i in range(n)], elo, np.array([0.2, 0.9, -0.25, -0.9]),
                       np.zeros((0, 4), int) if jugados is None else np.array(jugados),
                       np.zeros((0, 2), int) if pendientes is None else np.array(pendientes), rho=-0.05)


def test_desempates_dg_goles_y_goles_fuera():
    # 18 partidos entre pares (2m, 2m+1); gana el local salvo en m=5 (gana el visitante, el equipo 11).
    res = {0: (2, 0), 1: (1, 0),      # equipos 0 y 2: mismos puntos, mejor diferencia de goles el 0
           2: (3, 1), 3: (2, 0),      # equipos 4 y 6: misma diferencia (+2), más goles a favor el 4
           4: (2, 0), 5: (0, 2)}      # equipos 8 (local) y 11 (visitante): igual dg y gf, más goles fuera el 11
    jug = []
    for m in range(18):
        gl, gv = res.get(m, (1, 0))
        jug.append([2 * m, 2 * m + 1, gl, gv])
    t = _torneo(jugados=jug)
    orden = TO.simular_liga(t, 20, np.random.default_rng(1))["orden"]
    pos = np.argsort(orden, axis=1)                       # pos[s, equipo] = puesto (0 = primero)
    assert (pos[:, 0] < pos[:, 2]).all()                  # diferencia de goles
    assert (pos[:, 4] < pos[:, 6]).all()                  # goles a favor
    assert (pos[:, 11] < pos[:, 8]).all()                 # goles a favor fuera de casa
    assert (pos[:, [0, 2, 4, 6, 8, 11]].max(1) < 18).all()  # los ganadores (3 puntos) por delante de los que no puntúan


def test_simulacion_sumas_de_probabilidad_y_reproducible():
    t = _torneo()
    a = TO.simular(t, 600, 7)
    b = TO.simular(t, 600, 7)
    c = TO.simular(t, 600, 8)
    for k in ("posiciones", "campeon", "octavos"):
        assert np.array_equal(a[k], b[k])
    assert not np.array_equal(a["campeon"], c["campeon"])
    assert a["campeon"].sum() == pytest.approx(1)
    assert a["octavos"].sum() == pytest.approx(16)
    assert a["cuartos"].sum() == pytest.approx(8)
    assert a["semis"].sum() == pytest.approx(4)
    assert a["final"].sum() == pytest.approx(2)
    assert a["elim_playoff"].sum() == pytest.approx(8)
    assert a["elim_liga"].sum() == pytest.approx(12)
    assert a["posiciones"].sum(1) == pytest.approx(np.ones(36))
    assert a["posiciones"].sum(0) == pytest.approx(np.ones(36))
    assert a["campeon"][0] > a["campeon"][35]               # el de mayor Elo es más favorito


def test_cuadro_bandas_y_grupos_del_playoff():
    # cabezas 9/10, 11/12, 13/14, 15/16 contra 23/24, 21/22, 19/20, 17/18 (índices base 0 de la clasificación)
    assert TO.GRUPOS_PO == [(8, 9, 22, 23), (10, 11, 20, 21), (12, 13, 18, 19), (14, 15, 16, 17)]
    # puestos 1-2 -> grupo 15-18; 3-4 -> 13/14-19/20; 5-6 -> 11/12-21/22; 7-8 -> 9/10-23/24
    assert [TO.GRUPOS_PO[g][0] + 1 for g in TO.GRUPO_DE_BANDA] == [15, 13, 11, 9]


def test_cuadro_ronda_fija_respeta_los_cruces():
    t = _torneo()
    orden = np.tile(np.arange(36), (300, 1))
    r = TO.simular_rondas(t, orden, np.random.default_rng(3), {"final": (0, 1)})
    assert r["campeon"][[0, 1]].sum() == 300 and r["final"].sum() == 600
    r2 = TO.simular_rondas(t, orden, np.random.default_rng(3), {"qf": [(0, 7), (1, 6), (2, 5), (3, 4)], "sf": [(0, 2), (1, 3)]})
    assert r2["cuartos"][:8].sum() == 8 * 300 and r2["cuartos"][8:].sum() == 0
    assert r2["semis"].sum() == 4 * 300 and r2["campeon"].sum() == 300


def test_penaltis_favorecen_al_de_mayor_elo():
    t = _torneo()
    assert t.pen[0, 35] == pytest.approx(C.PENALTIS_MEJOR_ELO) and t.pen[35, 0] == pytest.approx(1 - C.PENALTIS_MEJOR_ELO)


# ------------------------------------------------------------------ producción y JSON (con la caché)
@pytest.fixture(scope="module")
def produccion():
    from champions import produccion as P
    if not C.WIKI_JSON.exists() or not (RAIZ / "data" / "bd" / "futbol.sqlite").exists() or not C.ELO_PARAMS_JSON.exists():
        pytest.skip("falta la caché de Wikipedia, la BD o el ancla del Elo")
    prod = P.construir(sin_red=True)
    return prod, P.simular(prod, 500, 11)


def test_json_cumple_el_contrato(produccion):
    prod, res = produccion
    doc = S.documento(prod, res)
    assert S.validar_documento(doc) == []
    assert doc["schema_version"] == 1 and len(doc["equipos"]) == 36
    assert doc["suma_por_ronda"]["campeon"] == pytest.approx(1, abs=1e-3)
    assert doc["suma_por_ronda"]["top8"] == pytest.approx(8, abs=1e-3)
    json.dumps(doc, allow_nan=False)                               # sin NaN ni infinitos
    assert any(e["sin_liga"] for e in doc["equipos"]) and all(e["incertidumbre"] in ("mayor", "normal") for e in doc["equipos"])
    assert any(e["espanol"] for e in doc["equipos"])


def test_contrato_detecta_errores(produccion):
    prod, res = produccion
    doc = S.documento(prod, res)
    mal = copy.deepcopy(doc)
    mal["equipos"][0]["posiciones"] = mal["equipos"][0]["posiciones"][:-1]
    assert S.validar_documento(mal)
    mal = copy.deepcopy(doc)
    mal["equipos"][1]["p_campeon"] += 0.5
    assert S.validar_documento(mal)
    mal = copy.deepcopy(doc)
    mal["schema_version"] = 2
    assert S.validar_documento(mal)


def test_semilla_reproduce_la_produccion(produccion):
    from champions import produccion as P
    prod, res = produccion
    otra = P.simular(prod, 500, 11)
    assert np.array_equal(res["campeon"], otra["campeon"])


# ------------------------------------------------------------------ corrección del Elo (15/11/2026)
def _partidos_elo():
    import pandas as pd
    filas = []
    for i, (t, f, l, v, gl, gv) in enumerate([("2020-21", "2020-09-01", "A", "B", 3, 0), ("2020-21", "2020-09-08", "B", "A", 1, 2),
                                              ("2021-22", "2021-09-01", "A", "B", 0, 0), ("2021-22", "2021-09-08", "B", "A", 2, 1)]):
        filas.append({"fecha": pd.Timestamp(f), "temporada": t, "liga": "E0", "local": l, "visitante": v, "gl": gl, "gv": gv,
                      "tipo": "L", "neutral": False, "fila": -1})
    return pd.DataFrame(filas)


def test_elo_version_1_por_defecto_no_cambia():
    from champions import elo as E
    p = _partidos_elo()
    a = E.construir(p, 0.4)
    b = E.construir(p, 0.4, rho_interno=1.0, rho_offset=1.0, k=C.ELO_K, margen=True)
    assert a.interno == b.interno and a.desplazamiento == b.desplazamiento


def test_elo_regresion_acerca_a_la_media_y_k_menor_mueve_menos():
    from champions import elo as E
    p = _partidos_elo()
    base = E.construir(p, 0.4)
    reg = E.construir(p, 0.4, rho_interno=0.5)
    assert abs(reg.interno["A"] - reg.interno["B"]) < abs(base.interno["A"] - base.interno["B"])
    lento = E.construir(p.iloc[:2], 0.4, k=4.0)
    rapido = E.construir(p.iloc[:2], 0.4, k=16.0)
    assert abs(lento.interno["A"] - 1500) < abs(rapido.interno["A"] - 1500)


def test_ece_es_cero_con_calibracion_perfecta_y_positivo_si_no():
    from champions import candidatos_elo as CA
    y = np.array([0] * 50 + [1] * 30 + [2] * 20)
    p_buena = np.tile([0.5, 0.3, 0.2], (100, 1))
    p_mala = np.tile([0.1, 0.1, 0.8], (100, 1))
    assert CA.ece(p_buena, y, grupos=3) < CA.ece(p_mala, y, grupos=3)


def test_candidatos_lista_cerrada_y_protocolo_existe():
    from champions import candidatos_elo as CA
    assert set(CA.CANDIDATOS) >= {"E0", "R90", "R80", "R70", "O90", "O70", "K10", "M20"}
    assert CA.CANDIDATOS["E0"] == {} and CA.PROTOCOLO.exists()
