"""Tests rápidos de src/actualizar_todo.py con mocks y una raíz temporal (sin red, sin simulador real)."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import actualizar_todo as au  # noqa: E402

AHORA = dt.datetime(2026, 11, 16, 10, 0)


def doc(p_a, p_b):
    def eq(n, p):
        return {"equipo": n, "posiciones": [p, 1 - p, 0.0]}
    return {"generado": "2026-11-09T09:00:00+01:00",
            "divisiones": [{"codigo": "SP1", "zonas": [{"id": "descenso", "desde": 3, "hasta": 3}],
                            "equipos": [eq("A", p_a), eq("B", p_b)]}]}


def escribir(raiz, d, jugados):
    (raiz / "outputs").mkdir(exist_ok=True)
    (raiz / "EXCELS").mkdir(exist_ok=True)
    (raiz / "outputs" / "simulacion_temporada.json").write_text(json.dumps(d), encoding="utf-8")
    meta = {"divisiones": {"SP1": {"jugados": jugados, "pendientes": 10, "ultimo_resultado": "2026-11-14", "avisos": []}}}
    (raiz / "outputs" / "simulacion_meta.json").write_text(json.dumps(meta), encoding="utf-8")


class Runner:
    """Sustituye al subproceso: anota las órdenes, falla en la indicada y simula la salida del simulador."""
    def __init__(self, raiz, falla=None, nuevo=None, excel_bloqueado=False):
        self.raiz, self.falla, self.nuevo, self.bloqueado, self.llamadas = raiz, falla, nuevo, excel_bloqueado, []

    def __call__(self, cmd, raiz, env=None):
        nombre = " ".join(Path(c).name for c in cmd[1:])
        self.llamadas.append(nombre)
        bd = self.raiz / "data" / "bd" / "futbol.sqlite"
        if nombre.startswith("cargar.py"):
            bd.write_text("BD NUEVA")
        if self.falla and self.falla in nombre:
            bd.write_text("BD A MEDIAS")
            return 3
        if "simulador" in nombre:
            escribir(self.raiz, self.nuevo, 12)
            if self.bloqueado:
                (self.raiz / "EXCELS" / "simulacion_temporada.tmp.xlsx").write_text("x")
                return 1
            (self.raiz / "EXCELS" / "simulacion_temporada.xlsx").write_text("x")
        return 0


@pytest.fixture
def raiz(tmp_path):
    (tmp_path / "data" / "bd").mkdir(parents=True)
    (tmp_path / "data" / "bd" / "futbol.sqlite").write_text("BD ORIGINAL")
    escribir(tmp_path, doc(0.9, 0.1), 10)
    return tmp_path


def lanzar(raiz, runner, args=("--sin-red",), descargar=None):
    return au.main(list(args), raiz=raiz, descargar=descargar, run=runner, ahora=AHORA)


def leer(raiz):
    return json.loads((raiz / "outputs" / "ultima_actualizacion.json").read_text(encoding="utf-8"))


def test_orden_de_pasos_y_resumen(raiz):
    r = Runner(raiz, nuevo=doc(0.5, 0.5))
    assert lanzar(raiz, r) == 0
    assert r.llamadas == ["cargar.py --sin-informe", "cargar_champions.py --sin-informe",
                          "cargar_calendario.py --sin-informe", "-m simulador --liga todas --sims 10000",
                          "-m champions --sims 10000 --sin-red"]
    res = leer(raiz)
    assert res["estado"] == "ok" and res["divisiones"]["SP1"]["partidos_nuevos"] == 2
    assert res["mayores_cambios"]["titulo"][0]["cambio"] == pytest.approx(-0.4)
    assert "CORRECTA" in (raiz / "outputs" / "ultima_actualizacion.txt").read_text(encoding="utf-8")
    assert list((raiz / "outputs" / "historial_simulaciones").glob("simulacion_temporada_2026-11-09*.json"))
    assert (raiz / "outputs" / "logs" / "actualizar_2026-11-16.log").exists()


def test_fallo_de_descarga_para_todo(raiz):
    r = Runner(raiz, nuevo=doc(0.5, 0.5))

    def mala(t):
        raise OSError("sin conexion")
    assert lanzar(raiz, r, ("--temporada", "26-27"), descargar=mala) == 1
    assert r.llamadas == []  # no se tocó la BD
    res = leer(raiz)
    assert res["estado"] == "error" and "sin conexion" in res["error"]


def test_descarga_recibe_la_temporada(raiz):
    vistas = []
    assert lanzar(raiz, Runner(raiz, nuevo=doc(0.5, 0.5)), ("--temporada", "27-28"),
                  descargar=lambda t: vistas.append(t) or ["x.csv"]) == 0
    assert vistas == ["27-28"]


def test_fallo_en_bd_restaura_copia_y_no_simula(raiz):
    r = Runner(raiz, falla="cargar_champions", nuevo=doc(0.5, 0.5))
    assert lanzar(raiz, r) == 1
    assert (raiz / "data" / "bd" / "futbol.sqlite").read_text() == "BD ORIGINAL"
    assert not any("simulador" in c for c in r.llamadas)
    assert "restaurado" in leer(raiz)["error"]


def test_solo_simulador_omite_descarga_y_bd(raiz):
    r = Runner(raiz, nuevo=doc(0.5, 0.5))
    assert lanzar(raiz, r, ("--solo-simulador", "--sims", "500")) == 0
    assert r.llamadas == ["-m simulador --liga todas --sims 500", "-m champions --sims 500"]


def test_excel_abierto_guarda_con_fecha(raiz):
    assert lanzar(raiz, Runner(raiz, nuevo=doc(0.5, 0.5), excel_bloqueado=True), ("--solo-simulador",)) == 0
    assert (raiz / "EXCELS" / "simulacion_temporada_2026-11-16.xlsx").exists()
    assert any("abierto" in a for a in leer(raiz)["avisos"])


def test_fallo_real_del_simulador_es_error(raiz):
    assert lanzar(raiz, Runner(raiz, falla="simulador", nuevo=doc(0.5, 0.5)), ("--solo-simulador",)) == 1


def test_mayores_cambios_ordena_por_valor_absoluto():
    c = au.mayores_cambios(doc(0.9, 0.1), doc(0.85, 0.4), n=1)
    assert c["titulo"][0]["equipo"] == "B"


def test_fallo_de_champions_no_detiene_el_resto(raiz):
    r = Runner(raiz, falla="champions", nuevo=doc(0.5, 0.5))
    assert lanzar(raiz, r, ("--solo-simulador",)) == 0
    res = leer(raiz)
    assert res["estado"] == "ok" and any("Champions" in a for a in res["avisos"])
    assert any(not p["ok"] and p["paso"].startswith("4.") for p in res["pasos"])


def test_sin_champions_lo_omite(raiz):
    r = Runner(raiz, nuevo=doc(0.5, 0.5))
    assert lanzar(raiz, r, ("--solo-simulador", "--sin-champions")) == 0
    assert not any("champions" in c for c in r.llamadas)
