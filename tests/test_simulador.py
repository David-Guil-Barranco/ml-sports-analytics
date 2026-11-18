"""Tests del simulador de ligas (src/simulador). Rápidos: ligas sintéticas pequeñas; los contrastes con datos reales se omiten si falta la BD."""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from simulador import desempates as dsp  # noqa: E402
from simulador import goles, salida  # noqa: E402
from simulador.config import RUTA_BD, ZONAS  # noqa: E402
from simulador.liga import Liga  # noqa: E402


# ------------------------------------------------------------------ desempates
def _mini(n, partidos):
    """partidos: lista (local, visitante, gl, gv). Devuelve (mid, gh, ga, pts, gf, gc)."""
    H = [p[0] for p in partidos]
    A = [p[1] for p in partidos]
    gh = np.array([p[2] for p in partidos])
    ga = np.array([p[3] for p in partidos])
    pts, gf, gc = dsp.tabla_de_partidos(n, H, A, gh, ga)
    return dsp.matriz_partidos(n, H, A), gh, ga, pts, gf, gc


def test_dos_equipos_gana_el_enfrentamiento_directo_aunque_tenga_peor_diferencia_general():
    # 0 y 1 acaban con 7 puntos; 0 sacó 4 de 6 en los dos partidos directos; 1 tiene mucha mejor diferencia de goles general
    partidos = [(0, 1, 1, 0), (1, 0, 0, 0), (0, 2, 1, 0), (2, 0, 1, 0), (1, 2, 9, 0), (2, 1, 0, 1)]
    mid, gh, ga, pts, gf, gc = _mini(3, partidos)
    assert pts[0] == 7 and pts[1] == 7 and pts[2] == 3
    assert (gf[1] - gc[1]) > (gf[0] - gc[0])      # por diferencia de goles general iría 1.º el equipo 1
    orden, azar = dsp.ordenar_una(pts, gf, gc, gh, ga, mid, np.random.default_rng(0))
    assert azar == 0 and orden == [0, 1, 2]       # el enfrentamiento directo manda


def test_minimiga_de_tres_equipos_y_luego_criterios_generales():
    # 0, 1 y 2 se ganan en círculo (0>1 por 3-0, 1>2 por 2-0, 2>0 por 1-0) y empatan las vueltas: mini-liga a 5 puntos cada uno.
    # Diferencia de goles en la mini-liga: 0 +2, 1 -1, 2 -1 -> 0 primero; 1 y 2 siguen empatados -> DG general igual y más goles a favor del 1.
    p = [(0, 1, 3, 0), (1, 0, 0, 0), (1, 2, 2, 0), (2, 1, 0, 0), (2, 0, 1, 0), (0, 2, 0, 0),
         (0, 3, 0, 0), (3, 0, 0, 0), (1, 3, 0, 0), (3, 1, 0, 0), (2, 3, 0, 0), (3, 2, 0, 0)]
    mid, gh, ga, pts, gf, gc = _mini(4, p)
    assert list(pts) == [7, 7, 7, 6]
    mp, mdg = dsp._clave_mini([0, 1, 2], gh, ga, mid)
    assert list(mp) == [5, 5, 5] and list(mdg) == [2, -1, -1]
    assert gf[1] - gc[1] == gf[2] - gc[2] and gf[1] > gf[2]
    orden, azar = dsp.ordenar_una(pts, gf, gc, gh, ga, mid, np.random.default_rng(0))
    assert orden == [0, 1, 2, 3] and azar == 0


def test_empate_total_se_rompe_al_azar_y_se_cuenta():
    p = [(0, 1, 0, 0), (1, 0, 0, 0)]
    mid, gh, ga, pts, gf, gc = _mini(2, p)
    orden, azar = dsp.ordenar_una(pts, gf, gc, gh, ga, mid, np.random.default_rng(3))
    assert azar == 1 and sorted(orden) == [0, 1]


def test_si_empata_el_cara_a_cara_decide_la_diferencia_de_goles_general_y_luego_los_goles_a_favor():
    # 0 y 1 empatan los dos partidos directos (1-1 y 1-1); frente a 2, 0 tiene mejor DG general que 1
    p = [(0, 1, 1, 1), (1, 0, 1, 1), (0, 2, 4, 0), (2, 0, 0, 0), (1, 2, 1, 0), (2, 1, 0, 0)]
    mid, gh, ga, pts, gf, gc = _mini(3, p)
    assert pts[0] == pts[1]
    orden, azar = dsp.ordenar_una(pts, gf, gc, gh, ga, mid, np.random.default_rng(0))
    assert orden.index(0) < orden.index(1) and azar == 0


# ------------------------------------------------------------------ goles
def test_lambdas_reproducen_p1x2_y_rejillas_normalizadas():
    rng = np.random.default_rng(1)
    px = rng.uniform(0.18, 0.34, 200)
    r = rng.uniform(0.15, 0.85, 200)
    p = np.stack([(1 - px) * r, px, (1 - px) * (1 - r)], 1)
    lh, la, err = goles.calibrar_lambdas(p, -0.03)
    assert err < 1e-8
    g = goles.rejillas(lh, la, -0.03)
    assert np.allclose(g.sum(axis=(1, 2)), 1)
    assert np.allclose(goles.p1x2(g), p, atol=1e-7)


# ------------------------------------------------------------------ liga sintética
def _liga(n=8, jugadas=0.5, seed=0, division="SP1", con_pares=False):
    rng = np.random.default_rng(seed)
    eq = [f"E{i}" for i in range(n)]
    fuerza = np.linspace(1.0, -1.0, n)
    pares = list(itertools.permutations(range(n), 2))
    rng.shuffle(pares)
    k = int(len(pares) * jugadas)
    jug = pd.DataFrame([{"local_id": eq[a], "visitante_id": eq[b], "gl": int(rng.poisson(1.4 + 0.3 * (fuerza[a] - fuerza[b]))),
                         "gv": int(rng.poisson(1.1 + 0.3 * (fuerza[b] - fuerza[a])))} for a, b in pares[:k]])

    def p_par(a, b):
        z = np.array([0.35 + 0.5 * (fuerza[a] - fuerza[b]), 0.0, -0.35 - 0.5 * (fuerza[a] - fuerza[b]) + 0.0])
        e = np.exp(z + [0, 0.1, 0])
        return e / e.sum()

    pend = pd.DataFrame([{"local_id": eq[a], "visitante_id": eq[b], "jornada": 1, "fecha": "2027-01-01", "fuente": "v2",
                          **dict(zip(("p1", "pX", "p2"), p_par(a, b)))} for a, b in pares[k:]])
    pp = None
    if con_pares:
        pp = pd.DataFrame([{"local_id": eq[a], "visitante_id": eq[b], **dict(zip(("p1", "pX", "p2"), p_par(a, b)))}
                           for a, b in itertools.permutations(range(n), 2)])
    return Liga(division, eq, jug, pend, -0.03, pp)


def test_probabilidades_de_puesto_suman_uno_por_equipo_y_por_puesto():
    liga = _liga()
    res = liga.simular(2000, 7)
    P = res.posiciones()
    assert np.allclose(P.sum(1), 1) and np.allclose(P.sum(0), 1)
    assert abs(res.prob_zona(1, 1).sum() - 1) < 1e-9
    # el más fuerte del sintético tiene más probabilidad de título que el más débil
    assert P[0, 0] > P[-1, 0]


def test_reproducible_con_semilla_y_distinto_con_otra():
    a = _liga().simular(1500, 11)
    b = _liga().simular(1500, 11)
    c = _liga().simular(1500, 12)
    assert np.array_equal(a.orden, b.orden) and np.array_equal(a.pts, b.pts)
    assert not np.array_equal(a.pts, c.pts)


def test_sin_pendientes_la_clasificacion_es_determinista():
    liga = _liga(jugadas=1.0)
    res = liga.simular(300, 5)
    assert (res.orden == res.orden[0]).all()
    assert np.allclose(res.posiciones().max(1), 1)


def test_partidos_clave_devuelve_oscilaciones_validas():
    liga = _liga(n=6)
    pc = liga.simular(3000, 3).partidos_clave(5, min_n=30)
    assert len(pc) and (pc.oscilacion_pp >= 0).all() and (pc.oscilacion_pp <= 100).all()


# ------------------------------------------------------------------ playoff
def test_playoff_un_ascendido_por_simulacion_y_solo_entre_3_y_6():
    liga = _liga(n=8, division="SP2", con_pares=True, jugadas=0.6)
    res = liga.simular(2000, 9)
    assert res.playoff is not None
    assert (res.playoff.sum(1) == 1).all()
    pos_asc = res.pos[res.playoff]            # puesto (0-based) de liga del ascendido por playoff
    assert pos_asc.min() >= 2 and pos_asc.max() <= 5
    assert abs(res.p_ascenso_playoff().sum() - 1) < 1e-9


def test_eliminatoria_en_empate_total_pasa_el_mejor_clasificado():
    liga = _liga(n=8, division="SP2", con_pares=True)
    liga.cdf_pares[:] = 1.0          # todos los partidos 0-0
    liga.lam_pares[:] = 0.0          # y prórroga sin goles
    mejor, peor = np.array([2, 3, 4]), np.array([5, 6, 7])
    assert (liga._eliminatoria(mejor, peor, np.random.default_rng(0)) == mejor).all()


def test_eliminatoria_gana_siempre_quien_mete_mas_goles_en_el_global():
    liga = _liga(n=8, division="SP2", con_pares=True)
    liga.cdf_pares[:] = 0.0
    idx_1_0 = 1 * (goles.MAXG + 1) + 0
    liga.cdf_pares[:, :, idx_1_0:] = 1.0     # el local siempre gana 1-0
    liga.lam_pares[:] = 0.0
    mejor, peor = np.array([2]), np.array([5])
    # ida en casa del peor (gana el peor 1-0) y vuelta en casa del mejor (gana el mejor 1-0): global 1-1 -> prórroga 0-0 -> mejor
    assert liga._eliminatoria(mejor, peor, np.random.default_rng(0))[0] == 2


# ------------------------------------------------------------------ contrato del dashboard
def validar_contrato(doc: dict) -> None:
    assert doc["schema_version"] == 1 and isinstance(doc["schema_version"], int) and not isinstance(doc["schema_version"], bool)
    for k in ("n_simulaciones", "jornadas_jugadas", "jornadas_totales"):
        if k in doc:
            assert isinstance(doc[k], int) and not isinstance(doc[k], bool)
    for k in ("generado", "temporada", "modelo"):
        if k in doc:
            assert isinstance(doc[k], str)
    divs = doc["divisiones"]
    assert 1 <= len(divs) <= 6
    assert len({d["codigo"] for d in divs}) == len(divs)
    for d in divs:
        eq = d["equipos"]
        assert 2 <= len(eq) <= 30
        assert len({e["equipo"] for e in eq}) == len(eq)
        n = len(eq)
        zonas = d.get("zonas", [])
        assert len(zonas) <= 6 and len({z["id"] for z in zonas}) == len(zonas)
        for z in zonas:
            assert 1 <= z["desde"] <= z["hasta"] <= n
            assert z.get("tipo", "neutro") in ("bueno", "neutro", "malo")
        for e in eq:
            pos = e["posiciones"]
            assert len(pos) == n
            assert all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and 0 <= v <= 1 for v in pos)
            assert abs(sum(pos) - 1) <= 0.02
            for k in ("puntos_actuales", "puntos_esperados", "puesto_actual"):
                if k in e:
                    assert isinstance(e[k], (int, float)) and not isinstance(e[k], bool) and math.isfinite(e[k])


def test_json_cumple_el_contrato(tmp_path):
    liga = _liga(n=20, jugadas=0.2, seed=2)
    res = liga.simular(300, 4)
    ruta = tmp_path / "s.json"
    doc = salida.escribir_json({"SP1": (liga, res)}, 300, ruta=ruta)
    cargado = json.loads(ruta.read_text(encoding="utf-8"))
    validar_contrato(cargado)
    assert cargado == doc
    sp1 = cargado["divisiones"][0]
    assert [(z["id"], z["desde"], z["hasta"]) for z in sp1["zonas"]] == [(z[0], z[2], z[3]) for z in ZONAS["SP1"]]


def test_json_conserva_la_otra_division(tmp_path):
    ruta = tmp_path / "s.json"
    l1 = _liga(n=20, jugadas=0.5, seed=1)
    salida.escribir_json({"SP1": (l1, l1.simular(3000, 1))}, 200, ruta=ruta)
    l2 = _liga(n=22, jugadas=0.5, seed=2, division="SP2")
    doc = salida.escribir_json({"SP2": (l2, l2.simular(200, 2))}, 200, ruta=ruta)
    assert [d["codigo"] for d in doc["divisiones"]] == ["SP1", "SP2"]
    validar_contrato(doc)
    # volver a escribir solo SP1 deja SP2
    doc = salida.escribir_json({"SP1": (l1, l1.simular(200, 5))}, 200, ruta=ruta)
    assert [d["codigo"] for d in doc["divisiones"]] == ["SP1", "SP2"]


@pytest.mark.skipif(not (RAIZ / "outputs/simulacion_temporada.json").exists(), reason="aún no se ha ejecutado el simulador")
def test_json_real_generado_cumple_el_contrato():
    validar_contrato(json.loads((RAIZ / "outputs/simulacion_temporada.json").read_text(encoding="utf-8")))


# ------------------------------------------------------------------ contraste con clasificaciones reales
@pytest.mark.skipif(not RUTA_BD.exists() or not (RAIZ / "data/externos/wikipedia_clasificaciones").exists(), reason="faltan la BD o las tablas de contraste")
def test_desempates_reproducen_las_clasificaciones_reales():
    from simulador import datos, verificar
    base = verificar.comparar(datos.conectar())
    assert len(base) == 34
    asignables = base[base.mismas_tablas_pts_gf_gc]       # tablas que coinciden en datos con la BD
    assert (asignables.n_distintos == 0).all(), asignables[asignables.n_distintos > 0][["division", "temporada", "puestos_distintos"]]
    assert (base.n_distintos == 0).sum() >= 32


def test_falta_la_bd_da_un_mensaje_claro(tmp_path):
    from simulador import datos
    with pytest.raises(FileNotFoundError, match="No existe la base de datos"):
        datos.conectar(tmp_path / "no_existe.sqlite")


# ------------------------------------------------------------------ Excel
def test_excel_tiene_las_hojas_esperadas_y_nombres_completos(tmp_path):
    import openpyxl
    from simulador import excel
    claves = ["Ath Madrid", "Ath Bilbao", "Espanol", "Sp Gijon", "La Coruna", "Vallecano", "Sociedad", "Celta"]

    def liga_con(division, nombres):
        l = _liga(n=len(nombres), division=division, con_pares=(division == "SP2"))
        ren = dict(zip(l.equipos, nombres))
        pend = l.pend.assign(local_id=l.pend.local_id.map(ren), visitante_id=l.pend.visitante_id.map(ren))
        jug = l.jug.assign(local_id=l.jug.local_id.map(ren), visitante_id=l.jug.visitante_id.map(ren))
        pp = None if l.pares_p is None else l.pares_p.assign(local_id=l.pares_p.local_id.map(ren), visitante_id=l.pares_p.visitante_id.map(ren))
        return Liga(division, nombres, jug, pend, -0.03, pp)

    l1 = liga_con("SP1", claves)
    divs = {"SP1": (l1, l1.simular(3000, 1))}
    ruta = excel.construir(divs, {"SP1": {"avisos": []}}, 3000, 1, tmp_path / "t.xlsx")
    wb = openpyxl.load_workbook(ruta)
    for h in ("Resumen Primera", "Posiciones", "Partidos clave", "Calendario", "Equipo", "Ayuda"):
        assert h in wb.sheetnames
    textos = {c.value for row in wb["Resumen Primera"].iter_rows() for c in row if isinstance(c.value, str)}
    assert "Atlético de Madrid" in textos and "RCD Espanyol" in textos and "Ath Madrid" not in textos


def test_excel_falla_con_aviso_si_falta_un_nombre(tmp_path):
    from simulador import excel
    l = _liga(n=4)
    with pytest.raises(ValueError, match="nombres_equipos.json"):
        excel.construir({"SP1": (l, l.simular(100, 1))}, {}, 100, 1, tmp_path / "t.xlsx")


def test_diccionario_de_nombres_cubre_los_equipos_de_la_bd():
    from simulador import datos, excel
    if not RUTA_BD.exists():
        pytest.skip("falta la BD")
    con = datos.conectar()
    claves = {r[0] for r in con.execute("SELECT local_id FROM partidos WHERE temporada='2026-27' AND competicion_id IN ('SP1','SP2')")}
    assert claves and all(c in excel._diccionario() for c in claves)


def test_tabla_actual_sin_ida_y_vuelta_usa_diferencia_general():
    """A y B empatan a 3 puntos y solo han jugado la ida (A gana 1-0). Sin la vuelta no vale la mini-liga:
    manda la diferencia de goles general (B golea 5-0 a C), salvo que se pida lo contrario."""
    import numpy as np
    from simulador import desempates as dsp
    H, A_ = np.array([0, 1]), np.array([1, 2])        # 0=A, 1=B, 2=C
    GH, GA = np.array([1, 5]), np.array([0, 0])
    pts, gf, gc = dsp.tabla_de_partidos(3, H, A_, GH, GA)
    mid = dsp.matriz_partidos(3, H, A_)
    con, _ = dsp.ordenar_una(pts, gf, gc, GH, GA, mid, np.random.default_rng(0), exigir_ida_vuelta=True)
    sin, _ = dsp.ordenar_una(pts, gf, gc, GH, GA, mid, np.random.default_rng(0))
    assert con == [1, 0, 2]
    assert sin == [0, 1, 2]                            # comportamiento anterior (simulación) intacto
