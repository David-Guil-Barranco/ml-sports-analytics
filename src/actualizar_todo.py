"""Actualización semanal de todo: resultados 26-27 -> BD -> simulador -> resumen.

Uso (desde cualquier directorio; calcula la raíz desde su ubicación):
    .venv\\Scripts\\python.exe src\\actualizar_todo.py [--sin-red] [--sims N] [--solo-simulador]
                                                     [--refrescar-calendario] [--temporada 26-27]

Pasos (para y sale con código 1 y un mensaje claro si falla alguno):
  1. Descarga los resultados de la temporada (reutiliza predecir_jornada.descargar_resultados; nada más de predecir_jornada).
  2. Recrea la BD (src/bd/cargar.py, champions, calendario) con copia de seguridad data/bd/futbol.sqlite.bak;
     si falla a mitad, se restaura la copia. El calendario NO se vuelve a descargar salvo --refrescar-calendario.
  3. Ejecuta el simulador (--liga todas). Si el Excel está abierto, se guarda con sufijo de fecha.
  4. Escribe outputs/ultima_actualizacion.txt/.json y el log outputs/logs/actualizar_AAAA-MM-DD.log.
No toca el registro prospectivo, la congelación, .env ni el contrato JSON del simulador.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
TEMPORADA_DEFECTO = "26-27"
SIMS_DEFECTO = 10000
DIAS_AVISO = 7
log = logging.getLogger("actualizar_todo")


class ErrorPaso(Exception):
    """Un paso ha fallado; el mensaje se muestra tal cual."""


# ------------------------------------------------------------------ utilidades
def python_venv(raiz: Path) -> str:
    if os.name != "nt":  # WSL/Linux: el .exe de la .venv de Windows no sirve
        return sys.executable
    p = raiz / ".venv" / "Scripts" / "python.exe"
    return str(p) if p.exists() else sys.executable


def ejecutar(cmd: list[str], raiz: Path, env_extra: dict | None = None) -> int:
    """Lanza un subproceso, vuelca su salida al log y devuelve el código de salida."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    env.update(env_extra or {})
    log.info("$ %s", " ".join(cmd))
    p = subprocess.Popen(cmd, cwd=raiz, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace",
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))  # sin ventanas bajo pythonw
    for linea in p.stdout:
        log.info("  | %s", linea.rstrip())
    return p.wait()


def configurar_log(raiz: Path, hoy: dt.date) -> Path:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    ruta = raiz / "outputs" / "logs" / f"actualizar_{hoy.isoformat()}.log"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    log.handlers.clear()
    log.setLevel(logging.INFO)
    log.propagate = False
    fh = logging.FileHandler(ruta, encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s %(message)s", "%Y-%m-%d %H:%M:%S"))
    log.addHandler(fh)
    if sys.stdout is not None:  # con pythonw no hay consola
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(logging.Formatter("%(message)s"))
        log.addHandler(sh)
    return ruta


def leer_json(ruta: Path):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------ pasos
def paso_descarga(temporada: str, descargar=None) -> list[str]:
    if descargar is None:
        sys.path.insert(0, str(RAIZ / "src" / "quiniela"))
        import predecir_jornada  # solo para su función de descarga; no se ejecuta main()
        descargar = predecir_jornada.descargar_resultados
    try:
        return list(descargar(temporada))
    except Exception as e:  # red, validación de datos, temporada no habilitada...
        raise ErrorPaso(f"Paso 1 (descarga de resultados {temporada}) falló: {type(e).__name__}: {e}") from e


def paso_bd(raiz: Path, refrescar_calendario: bool, run=ejecutar) -> str:
    """Recrea la BD con copia de seguridad; si algo falla, restaura la copia."""
    bd = raiz / "data" / "bd" / "futbol.sqlite"
    bak = bd.with_name(bd.name + ".bak")
    py = python_venv(raiz)
    hay_copia = bd.exists()
    if hay_copia:
        shutil.copy2(bd, bak)
        log.info("Copia de seguridad de la BD: %s", bak)
    pasos = []
    if refrescar_calendario:
        pasos.append(("descarga del calendario", [py, "src/bd/calendario/descargar_calendario.py", "--refrescar"]))
    pasos += [("src/bd/cargar.py", [py, "src/bd/cargar.py", "--sin-informe"]),
              ("src/bd/champions/cargar_champions.py", [py, "src/bd/champions/cargar_champions.py", "--sin-informe"]),
              ("src/bd/calendario/cargar_calendario.py", [py, "src/bd/calendario/cargar_calendario.py", "--sin-informe"])]
    try:
        for nombre, cmd in pasos:
            codigo = run(cmd, raiz)
            if codigo != 0:
                raise ErrorPaso(f"Paso 2 (BD) falló en {nombre} (código {codigo}).")
    except Exception as e:
        if hay_copia:
            shutil.copy2(bak, bd)
            msg = "Se ha restaurado la copia de seguridad de la BD."
        else:
            bd.unlink(missing_ok=True)
            msg = "No había BD previa; se ha borrado la BD incompleta."
        log.error(msg)
        if isinstance(e, ErrorPaso):
            raise ErrorPaso(f"{e} {msg}") from e
        raise ErrorPaso(f"Paso 2 (BD) falló: {type(e).__name__}: {e}. {msg}") from e
    return "BD recreada (partidos, Champions, calendario)"


def archivar_json_anterior(raiz: Path) -> Path | None:
    """Copia el JSON de simulación anterior a outputs/historial_simulaciones/ con su fecha."""
    js = raiz / "outputs" / "simulacion_temporada.json"
    if not js.exists():
        return None
    ant = leer_json(js) or {}
    fecha = str(ant.get("generado", ""))[:10] or dt.date.fromtimestamp(js.stat().st_mtime).isoformat()
    dest_dir = raiz / "outputs" / "historial_simulaciones"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"simulacion_temporada_{fecha}.json"
    if dest.exists():
        dest = dest_dir / f"simulacion_temporada_{fecha}_{dt.datetime.fromtimestamp(js.stat().st_mtime):%H%M%S}.json"
    shutil.copy2(js, dest)
    return dest


def paso_simulador(raiz: Path, sims: int, hoy: dt.date, run=ejecutar, guardar_jornadas: bool = False) -> tuple[str, list[str]]:
    """Devuelve (descripción, avisos). Si el Excel está bloqueado lo guarda con sufijo de fecha.
    Con guardar_jornadas, el simulador guarda antes las jornadas cerradas que falten (solo la tarea de GitHub)."""
    t0 = dt.datetime.now().timestamp() - 1
    cmd = [python_venv(raiz), "-m", "simulador", "--liga", "todas", "--sims", str(sims)] + (["--guardar-jornadas"] if guardar_jornadas else [])
    codigo = run(cmd, raiz, {"PYTHONPATH": str(raiz / "src")})
    js = raiz / "outputs" / "simulacion_temporada.json"
    json_nuevo = js.exists() and js.stat().st_mtime >= t0
    if codigo == 0:
        return "Simulación terminada (JSON y Excel)", []
    tmp = raiz / "EXCELS" / "simulacion_temporada.tmp.xlsx"
    if json_nuevo and tmp.exists() and tmp.stat().st_mtime >= t0:
        dest = raiz / "EXCELS" / f"simulacion_temporada_{hoy.isoformat()}.xlsx"
        try:
            shutil.move(str(tmp), str(dest))
        except OSError as e:
            raise ErrorPaso(f"Paso 3 (simulador): no se pudo guardar el Excel con fecha: {e}") from e
        aviso = (f"El Excel EXCELS/simulacion_temporada.xlsx está abierto (o bloqueado); se ha guardado como "
                 f"{dest.name}. Ciérralo para que la próxima vez se actualice el archivo normal.")
        log.warning(aviso)
        return "Simulación terminada (JSON; Excel con sufijo de fecha)", [aviso]
    raise ErrorPaso(f"Paso 3 (simulador) falló (código {codigo}). Revisa el log.")


def paso_champions(raiz: Path, sims: int, sin_red: bool, run=ejecutar, guardar_jornadas: bool = False) -> tuple[str, list[str]]:
    """Paso opcional: simulador de la Champions. Nunca lanza: si falla devuelve un aviso y el flujo continúa."""
    cmd = [python_venv(raiz), "-m", "champions", "--sims", str(sims)] + (["--sin-red"] if sin_red else []) + (["--guardar-jornadas"] if guardar_jornadas else [])
    try:
        codigo = run(cmd, raiz, {"PYTHONPATH": str(raiz / "src")})
    except Exception as e:  # noqa: BLE001 - un fallo de la Champions no debe parar el resto
        codigo = f"excepción: {e}"
    if codigo == 0:
        return "Simulación de la Champions terminada (JSON y Excel)", []
    aviso = (f"El simulador de la Champions falló (código {codigo}); el resto de la actualización sigue válida. "
             "Ejecuta `python -m champions` para ver el error.")
    log.warning(aviso)
    return "Champions: FALLO (aviso, no detiene la actualización)", [aviso]


# ------------------------------------------------------------------ resumen
def _prob_zona(eq: dict, zonas: list[dict], zid: str, defecto: tuple[int, int]) -> float:
    desde, hasta = defecto
    for z in zonas:
        if z.get("id") == zid:
            desde, hasta = z["desde"], z["hasta"]
    pos = eq.get("posiciones", [])
    return float(sum(pos[desde - 1:hasta]))


def probabilidades(doc: dict | None) -> dict:
    """{(division, equipo): {'titulo': p, 'descenso': p}} a partir del JSON del contrato."""
    out = {}
    for d in (doc or {}).get("divisiones", []):
        zonas = d.get("zonas", [])
        n = len(d.get("equipos", []))
        for e in d.get("equipos", []):
            out[(d["codigo"], e["equipo"])] = {
                "titulo": float(e["posiciones"][0]),
                "descenso": _prob_zona(e, zonas, "descenso", (n - 2, n)),
            }
    return out


def mayores_cambios(antes: dict | None, despues: dict | None, n: int = 5) -> dict:
    a, b = probabilidades(antes), probabilidades(despues)
    res = {}
    for clave in ("titulo", "descenso"):
        filas = [{"division": k[0], "equipo": k[1], "antes": a[k][clave], "despues": v[clave], "cambio": v[clave] - a[k][clave]}
                 for k, v in b.items() if k in a]
        filas.sort(key=lambda f: -abs(f["cambio"]))
        res[clave] = [{**f, **{x: round(f[x], 4) for x in ("antes", "despues", "cambio")}} for f in filas[:n]]
    return res


def construir_resumen(estado: str, hoy: dt.datetime, pasos: list[dict], error: str | None, meta_ant: dict | None,
                      meta_nuevo: dict | None, doc_ant: dict | None, doc_nuevo: dict | None, avisos: list[str]) -> dict:
    divs = {}
    for cod, m in ((meta_nuevo or {}).get("divisiones") or {}).items():
        previo = ((meta_ant or {}).get("divisiones") or {}).get(cod, {})
        ult = m.get("ultimo_resultado")
        dias = (hoy.date() - dt.date.fromisoformat(ult)).days if ult else None
        nuevos = m["jugados"] - previo["jugados"] if "jugados" in previo else None
        divs[cod] = {"ultimo_resultado": ult, "dias_desde_ultimo_resultado": dias, "jugados": m.get("jugados"),
                     "pendientes": m.get("pendientes"), "partidos_nuevos": nuevos}
        if dias is not None and dias > DIAS_AVISO:
            avisos.append(f"{cod}: datos antiguos, el último resultado es del {ult} (hace {dias} días).")
        avisos.extend(m.get("avisos", []))
    cambios = mayores_cambios(doc_ant, doc_nuevo) if doc_ant and doc_nuevo else None
    return {"fecha": hoy.isoformat(timespec="seconds"), "estado": estado, "error": error, "pasos": pasos,
            "divisiones": divs, "avisos": list(dict.fromkeys(avisos)), "mayores_cambios": cambios,
            "hay_simulacion_previa": bool(doc_ant)}


def texto_resumen(r: dict) -> str:
    L = [f"Actualización del {r['fecha']}: {'CORRECTA' if r['estado'] == 'ok' else 'CON ERROR'}"]
    if r["error"]:
        L.append(f"ERROR: {r['error']}")
    L += ["", "Pasos:"] + [f"  [{'ok' if p['ok'] else 'FALLO'}] {p['paso']}: {p['detalle']}" for p in r["pasos"]]
    if r["divisiones"]:
        L += ["", "Datos por división:"]
        for c, d in r["divisiones"].items():
            nuevos = "n/d (primera ejecución)" if d["partidos_nuevos"] is None else d["partidos_nuevos"]
            L.append(f"  {c}: último resultado {d['ultimo_resultado']} (hace {d['dias_desde_ultimo_resultado']} días); "
                     f"{d['jugados']} jugados, {d['pendientes']} pendientes; partidos nuevos desde la ejecución anterior: {nuevos}")
    if r["avisos"]:
        L += ["", "Avisos:"] + [f"  - {a}" for a in r["avisos"]]
    L += [""]
    if r["mayores_cambios"]:
        for clave, tit in (("titulo", "título (prob. de ser 1º)"), ("descenso", "descenso")):
            L.append(f"Mayores cambios en {tit} respecto a la simulación anterior:")
            for f in r["mayores_cambios"][clave]:
                L.append(f"  {f['division']} {f['equipo']}: {f['antes']:.1%} -> {f['despues']:.1%} ({f['cambio'] * 100:+.1f} pp)")
            L.append("")
    else:
        L.append("Sin simulación anterior (o no disponible) con la que comparar probabilidades.")
    return "\n".join(L).rstrip() + "\n"


def escribir_resumen(raiz: Path, r: dict) -> None:
    out = raiz / "outputs"
    out.mkdir(parents=True, exist_ok=True)
    (out / "ultima_actualizacion.txt").write_text(texto_resumen(r), encoding="utf-8")
    (out / "ultima_actualizacion.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")


# ------------------------------------------------------------------ principal
def main(argv=None, raiz: Path = RAIZ, descargar=None, run=ejecutar, ahora: dt.datetime | None = None) -> int:
    ap = argparse.ArgumentParser(description="Actualiza resultados, BD y simulador y escribe un resumen.")
    ap.add_argument("--temporada", default=TEMPORADA_DEFECTO, help="formato 26-27")
    ap.add_argument("--sin-red", action="store_true", help="no descarga nada; solo recrea la BD y simula")
    ap.add_argument("--sims", type=int, default=SIMS_DEFECTO)
    ap.add_argument("--solo-simulador", action="store_true", help="omite descarga y BD")
    ap.add_argument("--sin-champions", action="store_true", help="omite el simulador de la Champions (paso opcional)")
    ap.add_argument("--guardar-jornadas", action="store_true",
                    help="guarda en data/simulador/jornadas_2026_27 las jornadas cerradas que falten (solo la tarea de GitHub)")
    ap.add_argument("--refrescar-calendario", action="store_true", help="vuelve a descargar el calendario (usa red)")
    a = ap.parse_args(argv)
    ahora = ahora or dt.datetime.now()
    hoy = ahora.date()
    ruta_log = configurar_log(raiz, hoy)
    log.info("== Actualización %s (raíz %s) ==", ahora.isoformat(timespec="seconds"), raiz)

    pasos: list[dict] = []
    avisos: list[str] = []
    meta_ant = leer_json(raiz / "outputs" / "simulacion_meta.json")
    doc_ant = leer_json(raiz / "outputs" / "simulacion_temporada.json")
    error = None

    def hecho(paso, detalle, ok=True):
        pasos.append({"paso": paso, "ok": ok, "detalle": detalle})
        log.info("[%s] %s: %s", "ok" if ok else "FALLO", paso, detalle)

    try:
        if a.solo_simulador:
            hecho("1. Descarga de resultados", "omitida (--solo-simulador)")
            hecho("2. Base de datos", "omitida (--solo-simulador)")
        else:
            if a.sin_red:
                hecho("1. Descarga de resultados", "omitida (--sin-red)")
            else:
                try:
                    h = paso_descarga(a.temporada, descargar)
                except ErrorPaso as e:
                    hecho("1. Descarga de resultados", str(e), False)
                    raise
                hecho("1. Descarga de resultados", "actualizados " + (", ".join(h) or "nada"))
            try:
                hecho("2. Base de datos", paso_bd(raiz, a.refrescar_calendario and not a.sin_red, run))
            except ErrorPaso as e:
                hecho("2. Base de datos", str(e), False)
                raise
        archivado = archivar_json_anterior(raiz)
        if archivado:
            log.info("JSON anterior archivado en %s", archivado)
        try:
            detalle, av = paso_simulador(raiz, a.sims, hoy, run, a.guardar_jornadas)
        except ErrorPaso as e:
            hecho("3. Simulador", str(e), False)
            raise
        avisos += av
        hecho("3. Simulador", detalle)
        if a.sin_champions:
            hecho("4. Champions", "omitido (--sin-champions)")
        else:
            detalle, av = paso_champions(raiz, a.sims, a.sin_red, run, a.guardar_jornadas)
            avisos += av
            hecho("4. Champions", detalle, not av)
    except ErrorPaso as e:
        error = str(e)
        log.error("ERROR: %s", error)

    meta_nuevo = leer_json(raiz / "outputs" / "simulacion_meta.json") if error is None else meta_ant
    doc_nuevo = leer_json(raiz / "outputs" / "simulacion_temporada.json") if error is None else None
    r = construir_resumen("ok" if error is None else "error", ahora, pasos, error, meta_ant, meta_nuevo, doc_ant, doc_nuevo, avisos)
    if error is not None:
        r["divisiones"] = {}  # no se presentan datos antiguos como si fueran de esta ejecución
    escribir_resumen(raiz, r)
    log.info("Resumen: %s | log: %s", raiz / "outputs" / "ultima_actualizacion.txt", ruta_log)
    if error is None:
        log.info("\n%s", texto_resumen(r))
    return 0 if error is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
