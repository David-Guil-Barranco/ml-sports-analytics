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
    for h in ("Resumen Primera", "Cambios", "Posiciones", "Calendario", "Equipo", "Calculadora Primera", "Ayuda", "Datos_jornadas"):
        assert h in wb.sheetnames
    textos = {c.value for row in wb["Datos_jornadas"].iter_rows() for c in row if isinstance(c.value, str)}
    assert "Atlético de Madrid" in textos and "RCD Espanyol" in textos and "Ath Madrid" not in textos
    assert _situacion(wb, "Resumen Primera", "B2", "G2").startswith("Hoy (")       # por defecto, la situación de hoy
    assert wb["Resumen Primera"]["I2"].value == "General" and wb["Resumen Primera"]["B4"].value == "Equipo"
    r1 = wb["Resumen Primera"]
    assert r1["Y4"].value is None and r1["Z4"].value.startswith("Próximo 1")      # columna en blanco antes de los próximos
    assert r1["X2"].value == 40 and "Llega a" in r1["X4"].value                   # puntos a elegir y su columna
    assert "Datos_proyeccion" in wb.sheetnames and "Datos_abanico" in wb.sheetnames
    assert "Partidos clave" not in wb.sheetnames and "Clasificaciones" not in wb.sheetnames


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


# ------------------------------------------------------------------ jornadas guardadas y cambios
def _doc(equipos_pos, puntos, partidos=(), jugados=0, pe=None, jornada=1, corte="2026-09-01"):
    """Foto mínima: equipos_pos = {clave: lista de probabilidades de puesto}."""
    eqs = []
    for k, (e, pos) in enumerate(equipos_pos.items(), 1):
        eqs.append({"equipo": e, "puesto": k, "pj": 1, "puntos": puntos[e], "gf": 0, "gc": 0,
                    "puntos_esperados": (pe or {}).get(e, 50.0), "posiciones": pos})
    return {"division": "SP1", "jornada": jornada, "fecha_corte": corte, "equipos": eqs, "jugados": jugados,
            "partidos_desde_la_anterior": list(partidos), "fuentes_p": {"v2": 10}, "n_simulaciones": 1000, "calculado": "2026-12-03T10:00:00+01:00"}


def _pos(n, puesto_prob):
    v = [0.0] * n
    for i, p in puesto_prob.items():
        v[i - 1] = p
    return v


def test_cambios_umbral_orden_y_resultados():
    from simulador import historial
    n = 20
    antes = _doc({"A": _pos(n, {18: 0.5, 10: 0.5}), "B": _pos(n, {18: 0.40, 10: 0.60}), "C": _pos(n, {1: 1.0}),
                  **{f"X{i}": _pos(n, {i + 3: 1.0}) for i in range(n - 3)}}, {"A": 10, "B": 10, "C": 30, **{f"X{i}": 5 for i in range(n - 3)}})
    despues = _doc({"A": _pos(n, {18: 0.70, 10: 0.30}), "B": _pos(n, {18: 0.42, 10: 0.58}), "C": _pos(n, {1: 0.9, 2: 0.1}),
                    **{f"X{i}": _pos(n, {i + 3: 1.0}) for i in range(n - 3)}}, {"A": 10, "B": 13, "C": 30, **{f"X{i}": 5 for i in range(n - 3)}},
                   partidos=[{"fecha": "2026-09-01", "jornada": 2, "local": "B", "visitante": "A", "gl": 2, "gv": 0}],
                   pe={"A": 40.0, "B": 52.5})
    c = historial.cambios(antes, despues, "SP1")
    bloques = {b["titulo"]: b for b in c["bloques"]}
    desc = bloques["Descenso (18º-20º)"]
    assert [f["equipo"] for f in desc["subidas"]] == ["A"]          # B sube 2 pp: por debajo del umbral de 3 pp
    assert desc["subidas"][0]["cambio"] == 20.0 and desc["subidas"][0]["antes"] == "50,0 %"
    assert desc["subidas"][0]["resultados"] == "Derrota 0-2 ante B (fuera)"
    assert [f["equipo"] for f in bloques["Título"]["bajadas"]] == ["C"] and bloques["Título"]["bajadas"][0]["resultados"] == "Sin partido"
    pts = bloques["Puntos esperados al final"]
    assert [f["equipo"] for f in pts["subidas"]] == ["B"] and [f["equipo"] for f in pts["bajadas"]] == ["A"]
    assert c["destacados"][0]["equipo"] == "A" and c["destacados"][0]["zona"] == "Descenso (18º-20º)"


def test_vistas_y_pares_de_cambios():
    from simulador import historial
    import datetime as dt
    n = 20
    base = {f"E{i}": _pos(n, {i + 1: 1.0}) for i in range(n)}
    pts = {f"E{i}": 0 for i in range(n)}
    fotos = {0: _doc(base, pts, jornada=0, corte="2026-08-14"), 1: _doc(base, pts, jugados=10, jornada=1, corte="2026-08-19")}
    hoy_igual = _doc(base, pts, jugados=10, jornada=None, corte=None)
    v = historial.vistas("SP1", fotos, hoy_igual, dt.date(2026, 12, 3))
    assert [x["etiqueta"] for x in v] == ["Hoy (03/12/2026)", "Tras la jornada 1 (19/08/2026)", "Inicio de temporada"]
    assert [p["etiqueta_corta"] for p in historial.pares_cambios("SP1", v)] == ["jornada 1"]   # hoy sin partidos nuevos: no se compara
    hoy_mas = _doc(base, pts, jugados=13, jornada=None, corte=None)
    v = historial.vistas("SP1", fotos, hoy_mas, dt.date(2026, 12, 3))
    assert [p["etiqueta_corta"] for p in historial.pares_cambios("SP1", v)] == ["desde la jornada 1 hasta hoy", "jornada 1"]


def test_calendario_de_jornadas_aplazados_y_cierre():
    import datetime as dt
    from simulador import jornadas
    cal = pd.DataFrame({"jornada": [1, 1, 1, 2, 2, 2], "fecha": ["2026-08-15", "2026-08-16", "2026-08-16", "2026-08-22", "2026-08-23", "2026-08-24"],
                        "local_id": list("ABCDEF"), "visitante_id": list("GHIJKL")})
    # jornada 1: C-I se aplaza (sin resultado y fecha pasada hace más de 3 días); jornada 2: falta el del lunes 24
    jug = pd.DataFrame({"fecha": ["2026-08-15", "2026-08-17", "2026-08-22", "2026-08-23"], "local_id": list("ABDE"), "visitante_id": list("GHJK")})
    j = {x["jornada"]: x for x in jornadas.calendario_jornadas(cal, jug, dt.date(2026, 8, 25))}
    assert j[1]["cerrada"] and j[1]["fecha_corte"] == "2026-08-17"
    assert not j[2]["cerrada"]                               # el partido del 24 aún puede llegar a la BD
    j = {x["jornada"]: x for x in jornadas.calendario_jornadas(cal, jug, dt.date(2026, 8, 30))}
    assert j[2]["cerrada"] and j[2]["fecha_corte"] == "2026-08-23"   # E-L se da por aplazado
    # un aplazado muy posterior a la jornada queda fuera del bloque aunque se juegue
    jug2 = pd.concat([jug, pd.DataFrame({"fecha": ["2026-10-01"], "local_id": ["C"], "visitante_id": ["I"]})])
    j = {x["jornada"]: x for x in jornadas.calendario_jornadas(cal, jug2, dt.date(2026, 10, 5))}
    assert j[1]["fecha_corte"] == "2026-08-17" and j[1]["aplazados"] == ["C-I"]


def test_pendientes_a_fecha_son_el_calendario_menos_los_jugados():
    from simulador import produccion
    cal = pd.DataFrame({"jornada": [1, 1, 2], "fecha": ["2026-08-15"] * 2 + ["2026-08-22"], "local_id": ["A", "B", "A"], "visitante_id": ["B", "A", "C"]})
    jug = pd.DataFrame({"local_id": ["A"], "visitante_id": ["B"]})
    pend = produccion.pendientes_a_fecha(cal, jug)
    assert list(zip(pend.local_id, pend.visitante_id)) == [("B", "A"), ("A", "C")]


def test_excel_con_jornadas_guardadas_tiene_listas_y_cambios(tmp_path):
    import openpyxl
    from simulador import excel, jornadas
    claves = ["Ath Madrid", "Ath Bilbao", "Espanol", "Sp Gijon", "La Coruna", "Vallecano", "Sociedad", "Celta"]
    l = _liga(n=len(claves))
    ren = dict(zip(l.equipos, claves))
    liga = Liga("SP1", claves, l.jug.assign(local_id=l.jug.local_id.map(ren), visitante_id=l.jug.visitante_id.map(ren)),
                l.pend.assign(local_id=l.pend.local_id.map(ren), visitante_id=l.pend.visitante_id.map(ren)), -0.03)
    r1, r2 = liga.simular(3000, 1), liga.simular(3000, 2)
    f1 = jornadas.foto(liga, r1, "SP1", 1, "2026-08-20", {"jugados": 4}, 500, 1, None)
    f2 = jornadas.foto(liga, r2, "SP1", 2, "2026-08-27", {"jugados": 8}, 500, 2, None)
    ruta = excel.construir({"SP1": (liga, r2)}, {"SP1": {"avisos": [], "jugados": 8}}, 500, 1, tmp_path / "t.xlsx",
                           fotos={("SP1", 1): f1, ("SP1", 2): f2})
    wb = openpyxl.load_workbook(ruta)
    lista = [c.value for c in wb["Datos_listas"]["A"][1:] if c.value]
    assert lista[1:] == ["Tras la jornada 2 (27/08/2026)", "Tras la jornada 1 (20/08/2026)"] and lista[0].startswith("Hoy (")
    assert [c.value for c in wb["Datos_listas"]["D"][1:] if c.value] == ["Primera · jornada 2"]
    assert wb["Cambios"]["C2"].value == "Primera · jornada 2"
    claves_dj = {c.value for c in wb["Datos_jornadas"]["A"][1:]}
    assert "SP1|Tras la jornada 1 (20/08/2026)|8" in claves_dj
    # Posiciones y Equipo con lista desplegable; evolución por jornada (más antigua primero, hoy al final)
    assert wb["Posiciones"]["B5"].value.startswith("Hoy (")
    assert _situacion(wb, "Equipo", "B4", "C4").startswith("Hoy (")
    ev = {c.value: wb["Datos_evolucion"].cell(c.row, 2).value for c in wb["Datos_evolucion"]["A"][1:]}
    assert ev["Atlético de Madrid|1"] == "J1" and ev["Atlético de Madrid|2"] == "J2" and ev["Atlético de Madrid|3"] == "Hoy"


def test_calculadora_aplica_supuestos_y_lee_el_excel(tmp_path):
    import pandas as pd
    import pytest
    from openpyxl import Workbook
    from simulador import calculadora, produccion

    jug = pd.DataFrame([{"fecha": "2026-11-01", "hora": "18:00", "local_id": "Betis", "visitante_id": "Sevilla", "gl": 1, "gv": 0, "jornada_aprox": 1}])
    pend = pd.DataFrame([{"jornada": 2, "fecha": "2026-12-06", "local_id": "Sevilla", "visitante_id": "Betis"}])
    nj, np_, ignorados = produccion.aplicar_supuestos(jug, pend, [("Sevilla", "Betis", 2, 3), ("Betis", "Sevilla", 0, 0)])
    assert len(nj) == 2 and np_.empty and ignorados == [("Betis", "Sevilla")]
    assert list(nj.iloc[1][["local_id", "gl", "gv"]]) == ["Sevilla", 2, 3]

    wb = Workbook()
    ws = wb.active
    ws.title = "Calculadora Primera"
    r = calculadora.FILA0
    for col, v in ((4, 2), (5, 1), (17, "Betis"), (18, "Sevilla")):
        ws.cell(r, col, v)
    ws.cell(r + 1, 17, "Sevilla")      # sin goles: se ignora
    ruta = tmp_path / "c.xlsx"
    wb.save(ruta)
    assert calculadora.leer_supuestos(ruta) == {"SP1": [("Betis", "Sevilla", 2, 1)]}
    ws.cell(r, 5).value = None         # un solo marcador: error claro
    wb.save(ruta)
    with pytest.raises(ValueError):
        calculadora.leer_supuestos(ruta)


def test_extras_curva_tablas_y_bloques():
    import numpy as np
    import pandas as pd
    from simulador import extras, rendimiento

    pts = np.array([[10, 20]] * 40 + [[30, 20]] * 40)
    pos = np.array([[1, 0]] * 40 + [[0, 1]] * 40)
    c = extras.curva(pts, pos, 1)
    assert c[10] == 0 and c[30] == 1 and np.all(np.diff(c) >= 0)

    jug = pd.DataFrame([{"fecha": "2026-09-01", "local_id": "A", "visitante_id": "B", "gl": 2, "gv": 0},
                        {"fecha": "2026-09-08", "local_id": "B", "visitante_id": "A", "gl": 1, "gv": 1}])
    assert [(x["equipo"], x["pts"]) for x in extras.tabla(jug, ["A", "B"], "General")] == [("A", 4), ("B", 1)]
    assert [(x["equipo"], x["pj"]) for x in extras.tabla(jug, ["A", "B"], "Como local")] == [("A", 1), ("B", 1)]
    assert extras.tabla(jug, ["A", "B"], "Últimos 5 partidos")[0]["forma"] == ["G", "E"]

    assert str(rendimiento.inicio_bloque("2026-12-07").date()) == "2026-12-04"   # lunes -> viernes
    assert str(rendimiento.inicio_bloque("2026-12-03").date()) == "2026-12-01"   # jueves -> martes
    df = pd.DataFrame([{"local_id": "A", "visitante_id": "B", "gl": 1, "gv": 0, "p1": 0.5, "pX": 0.3, "p2": 0.2}])
    assert rendimiento.por_equipo(df)["A"] == (1, 3, 1.8)


def test_proyeccion_rangos_cortes_trayectoria_y_cuotas(tmp_path):
    import numpy as np
    import pandas as pd
    from simulador import proyeccion as P

    liga = _liga(n=8)
    res = liga.simular(2000, 3)
    c = P.cuantiles(res.pts)
    assert np.all(np.diff(c, axis=0) >= 0)
    dentro = ((res.pts >= c[0]) & (res.pts <= c[3])).mean(0)
    assert np.all(dentro >= 0.89)                                   # el rango del 90 % contiene al menos el 90 %
    k = P.cortes(res.pts, [1, 8])
    assert k[1][0] == res.pts.max(1).mean() and k[8][0] == res.pts.min(1).mean() and k[1][1] <= k[1][0] <= k[1][2]

    tray = P.trayectoria(liga, res)
    t = liga.tabla_actual(np.random.default_rng(0))
    for e, eq in enumerate(liga.equipos):
        filas = tray[eq]
        assert len(filas) == 1 + int((liga.H == e).sum() + (liga.A == e).sum())
        reales = [f[0] for f in filas if f[0] is not None]
        assert reales[-1] == t["pts"][e] and len(reales) == t["pj"][e] + 1
        assert abs(filas[-1][1] - res.pts[:, e].mean()) < 1e-9 and filas[-1][2:] == tuple(c[:, e])   # acaba donde la simulación

    d = P.distribucion([(0.5, 0.3, 0.2), (0.4, 0.3, 0.3)])
    assert abs(d.sum() - 1) < 1e-12 and abs((d * np.arange(len(d))).sum() - (1.8 + 1.5)) < 1e-12 and abs(d[6] - 0.2) < 1e-12
    assert P.lectura(0.03, 0.99) == "Excepcional, para bien" and P.lectura(0.99, 0.15) == "Peor de lo normal" and P.lectura(0.5, 0.6) == "Dentro de lo normal"

    ruta = tmp_path / "f.csv"
    pd.DataFrame([{"HomeTeam": "A", "AwayTeam": "B", "FTR": "H", "AvgCH": 2.0, "AvgCD": 4.0, "AvgCA": 4.0, "HxG": 1.5, "AxG": 1.5}]).to_csv(ruta, index=False)
    x = P.leer_partidos("SP1", ruta)
    assert abs(x.q1[0] - 0.5) < 1e-12 and abs(x.o1[0] - x.o2[0]) < 1e-12

    class L:
        equipos = ["A", "B", "C"]
        jug_info = pd.DataFrame({"local_id": ["A"], "visitante_id": ["B"], "gl": [1], "gv": [0]})
    r = P.segun_cuotas_y_ocasiones(L, x)
    assert abs(r["A"]["cuotas"] - 1.75) < 1e-12 and abs(r["A"]["p_mas"] - 0.5) < 1e-12 and abs(r["B"]["p_menos"] - 0.5) < 1e-12
    assert r["C"]["cuotas"] is None                                 # sin partidos no hay referencia
    sin = P.segun_cuotas_y_ocasiones(L, x.iloc[:0])
    assert sin["A"]["cuotas"] is None and sin["A"]["ocasiones"] is None


# ------------------------------------------------------------------ barras deslizables y notas
def _situacion(wb, hoja, celda, numero):
    """La etiqueta que da la fórmula de la barra: INDEX(lista, filas - número)."""
    import re
    lista = re.search(r"=INDEX\(Datos_listas!(\S+?),", wb[hoja][celda].value).group(1).replace("$", "")
    valores = [f[0].value for f in wb["Datos_listas"][lista]]
    return valores[max(1, len(valores) - wb[hoja][numero].value) - 1]


def test_barras_deslizables_en_el_xlsx(tmp_path):
    import zipfile
    from openpyxl import Workbook, load_workbook
    from simulador import deslizables
    wb = Workbook()
    wb.active.title = "A"
    wb.create_sheet("B")["A1"] = 3
    ruta = tmp_path / "b.xlsx"
    wb.save(ruta)
    deslizables.anadir(ruta, {"A": [], "B": [deslizables.barra("$A$1", (1, 0, 0, 0, 3, 0, 1, 0), 3, 0, 9)]})
    with zipfile.ZipFile(ruta) as z:
        assert z.testzip() is None and "legacyDrawing" in z.read("xl/worksheets/sheet2.xml").decode()
        assert "legacyDrawing" not in z.read("xl/worksheets/sheet1.xml").decode()
        assert "<x:FmlaLink>$A$1</x:FmlaLink>" in z.read("xl/drawings/barras1.vml").decode()
    assert load_workbook(ruta)["B"]["A1"].value == 3


def test_notas_de_0_a_100(tmp_path):
    from simulador import proyeccion
    ruta = tmp_path / "SP1.csv"
    pd.DataFrame({"Date": ["01/09/2026", "08/09/2026"], "HomeTeam": ["A", "B"], "AwayTeam": ["B", "A"], "FTHG": [3, 0], "FTAG": [0, 1], "FTR": ["H", "A"],
                  "HxG": [2.0, .5], "AxG": [.4, 1.0], "HS": [10, 0], "AS": [5, 8], "HST": [5, 0], "AST": [1, 4], "HC": [5, 5], "AC": [5, 5],
                  "HY": [0, 1], "AY": [2, 3], "HR": [0, 0], "AR": [1, 0]}).to_csv(ruta, index=False)
    n = proyeccion.notas("SP1", ruta)
    goles, corners, calidad = (list(proyeccion.FACETAS).index(f) for f in ("Goles", "Córners", "Calidad de cada tiro"))
    a = n[n.equipo == "A"].set_index("atras")
    assert a.loc[2, f"e{goles}"] == 100 and a.loc[1, f"e{goles}"] > a.loc[1, f"r{goles}"]      # el 3-0 es el mejor; atras=1 es el último partido
    assert set(n[f"e{corners}"]) == {50.0}                                                      # todos iguales: la mitad
    assert n[(n.equipo == "B") & (n.atras == 1)][f"e{calidad}"].iloc[0] is None                  # sin tiros no hay calidad de tiro
    assert proyeccion.notas("SP1", tmp_path / "no.csv").empty
