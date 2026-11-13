"""Congelación de v1 y v2 para la evaluación prospectiva 2026/27.

Guarda en data/prospectivo_2026_27/congelacion_modelos.json la huella (SHA-256) de cada archivo del que dependen las
probabilidades de cada modelo, los parámetros versionados y la huella de los datos de entrenamiento (temporadas
completas 2008/09-2025/26). `registro_prospectivo.registrar` se niega a registrar si la huella actual de v1 o v2 no
coincide con la congelada: así el registro 2026/27 solo contiene predicciones de los modelos tal como se congelaron.

Los resultados de 2026/27 (SP1/SP2_26-27_*.csv) NO forman parte de la huella: se actualizan cada semana y alimentan
el estado (Elo, forma, goles) hasta la fecha de corte, igual que en el walk-forward.

Uso (desde la raíz):
    python src/quiniela/congelacion.py comprobar       # compara el código actual con la congelación
    python src/quiniela/congelacion.py crear           # solo si no existe (no sobrescribe)
    python src/quiniela/congelacion.py crear --forzar --motivo "..."   # nueva congelación (se guarda la anterior en el historial)

Las huellas normalizan los saltos de línea (CRLF -> LF), así que coinciden en Windows y en Linux.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFIESTO = ROOT / "data/prospectivo_2026_27/congelacion_modelos.json"

# Archivos de los que dependen las probabilidades de cada modelo en predecir_jornada (vía predecir_v2.predecir).
COMUNES = ["src/laliga/modelo_base.py", "src/laliga/evaluar_historico_sp1_sp2.py",
           "src/laliga/v2/evaluar_v2.py", "src/laliga/v2/predecir_v2.py"]
ARCHIVOS_MODELO = {
    "v1": COMUNES,
    "v2": COMUNES + ["src/laliga/v2/elo_v2.py", "src/laliga/evaluar_poisson_walk_forward.py",
                     "data/laliga/v2/params_elo_v2.json", "data/laliga/v2/rho_dc_v2.json"],
}
# Código de la herramienta (resolución de equipos, fecha de corte, boletos). Se registra pero NO bloquea el registro.
ARCHIVOS_FLUJO = ["src/quiniela/predecir_jornada.py", "src/quiniela/backtest_tarjetas_oficiales_premios.py",
                  "src/quiniela/seguimiento_excel.py", "src/quiniela/cartera.py", "src/quiniela/config_modelo.json"]
DESCRIPCION = {
    "v1": "ARCHIVADO. Elo + forma/goles, softmax (V1_FEATURES de evaluar_v2 sobre modelo_base); se reajusta con las "
          "temporadas completas anteriores a la de predicción.",
    "v2": "OFICIAL. v2-ensamble-elo2-xgb-dc: media logarítmica de softmax sobre Elo v2 + variables v1, XGBoost "
          "(150 árboles, prof. 2, lr 0,03, random_state 0) y Poisson/Dixon-Coles por división.",
}
XGB_V2 = {"n_estimators": 150, "max_depth": 2, "learning_rate": 0.03, "subsample": 0.8, "colsample_bytree": 0.8,
          "min_child_weight": 20, "reg_lambda": 5.0, "random_state": 0}


def sha_archivo(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _huella(archivos: dict[str, str]) -> str:
    h = hashlib.sha256()
    for k in sorted(archivos):
        h.update(f"{k}:{archivos[k]}\n".encode())
    return h.hexdigest()[:16]


def datos_entrenamiento() -> list[str]:
    """CSV de temporadas completas (todo SP1_/SP2_ salvo la temporada en curso 26-27)."""
    return sorted(str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / "data/laliga").glob("SP[12]_*.csv")
                  if "26-27" not in p.name)


def calcular() -> dict:
    out = {}
    for m, lista in ARCHIVOS_MODELO.items():
        arch = {f: sha_archivo(ROOT / f) for f in lista}
        out[m] = {"archivos": arch, "huella": _huella(arch)}
    arch = {f: sha_archivo(ROOT / f) for f in datos_entrenamiento()}
    out["datos_entrenamiento"] = {"archivos": arch, "huella": _huella(arch)}
    arch = {f: sha_archivo(ROOT / f) for f in ARCHIVOS_FLUJO}
    out["flujo"] = {"archivos": arch, "huella": _huella(arch)}
    return out


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                              timeout=10).stdout.strip() or "n/d"
    except Exception:  # noqa: BLE001
        return "n/d"


def leer(ruta: Path | None = None) -> dict | None:
    ruta = ruta or MANIFIESTO
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


def crear(*, forzar: bool = False, motivo: str = "", ruta: Path | None = None) -> dict:
    ruta = ruta or MANIFIESTO
    previo = leer(ruta)
    if previo and not forzar:
        raise FileExistsError(f"Ya existe {ruta}; usa --forzar --motivo '...' para una nueva congelación.")
    h = calcular()
    params_v2 = json.loads((ROOT / "data/laliga/v2/params_elo_v2.json").read_text(encoding="utf-8"))
    rho = json.loads((ROOT / "data/laliga/v2/rho_dc_v2.json").read_text(encoding="utf-8"))["rho"]
    man = {
        "descripcion": "Congelación de v1 y v2 para la evaluación prospectiva 2026/27 (ver src/quiniela/congelacion.py).",
        "congelado_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_commit_base": git_commit(), "motivo": motivo or "congelación inicial",
        "temporada_prospectiva": "26-27",
        "modelos": {m: {"descripcion": DESCRIPCION[m], "huella": h[m]["huella"], "archivos": h[m]["archivos"]}
                    for m in ("v1", "v2")},
        "parametros": {"v2": {"elo_v2": params_v2, "rho_dixon_coles": rho, "xgboost": XGB_V2,
                              "entrenamiento": "temporadas completas anteriores a la de predicción; estado hasta el viernes 00:00"},
                       "v1": {"variables": "V1_FEATURES (src/laliga/v2/evaluar_v2.py)",
                              "entrenamiento": "temporadas completas anteriores a la de predicción; estado hasta el viernes 00:00"}},
        "datos_entrenamiento": h["datos_entrenamiento"],
        "flujo": h["flujo"],
        "historial": (previo.get("historial", []) + [{k: previo[k] for k in ("congelado_utc", "git_commit_base", "motivo")}
                                                   | {"huellas": {m: previo["modelos"][m]["huella"] for m in ("v1", "v2")}}]
                      ) if previo else [],
    }
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(man, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return man


def comprobar(ruta: Path | None = None) -> dict:
    """Estado de la congelación: {'existe', 'intacta' (v1, v2 y datos), 'huellas', 'cambios': [...]}."""
    man = leer(ruta)
    act = calcular()
    huellas = {m: act[m]["huella"] for m in ("v1", "v2", "datos_entrenamiento", "flujo")}
    if not man:
        return {"existe": False, "intacta": False, "huellas": huellas, "cambios": ["no hay congelación"],
                "congelado_utc": None}
    cambios = []
    for m in ("v1", "v2"):
        ref = man["modelos"][m]["archivos"]
        for f in sorted(set(ref) | set(act[m]["archivos"])):
            if ref.get(f) != act[m]["archivos"].get(f):
                cambios.append(f"{m}: {f}")
    ref = man["datos_entrenamiento"]["archivos"]
    for f in sorted(set(ref) | set(act["datos_entrenamiento"]["archivos"])):
        if ref.get(f) != act["datos_entrenamiento"]["archivos"].get(f):
            cambios.append(f"datos: {f}")
    flujo_cambiado = [f for f, s in man["flujo"]["archivos"].items() if act["flujo"]["archivos"].get(f) != s]
    return {"existe": True, "intacta": not cambios, "huellas": huellas, "cambios": cambios,
            "flujo_cambiado": flujo_cambiado, "congelado_utc": man["congelado_utc"],
            "huellas_congeladas": {m: man["modelos"][m]["huella"] for m in ("v1", "v2")}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("accion", choices=["comprobar", "crear"], nargs="?", default="comprobar")
    ap.add_argument("--forzar", action="store_true"); ap.add_argument("--motivo", default="")
    a = ap.parse_args(argv)
    if a.accion == "crear":
        man = crear(forzar=a.forzar, motivo=a.motivo)
        print(f"Congelación creada en {MANIFIESTO}: v1={man['modelos']['v1']['huella']} v2={man['modelos']['v2']['huella']}")
        return 0
    e = comprobar()
    if not e["existe"]:
        print("No hay congelación. Créala con: python src/quiniela/congelacion.py crear")
        return 1
    print(f"Congelación del {e['congelado_utc']}: v1={e['huellas_congeladas']['v1']} v2={e['huellas_congeladas']['v2']}")
    if e["intacta"]:
        print("Intacta: el código y los datos de entrenamiento de v1 y v2 coinciden con la congelación.")
    else:
        print("CAMBIADA (el registro prospectivo no registrará):\n  " + "\n  ".join(e["cambios"]))
    if e["flujo_cambiado"]:
        print("Aviso (no bloquea): ha cambiado el código de la herramienta: " + ", ".join(e["flujo_cambiado"]))
    return 0 if e["intacta"] else 2


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
