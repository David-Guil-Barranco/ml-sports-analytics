"""python -m champions [--sims 10000] [--semilla N] [--sin-red] [--sin-excel]

Simula la Champions 2026/27 y escribe outputs/simulacion_champions.json y outputs/simulacion_champions.xlsx.
Códigos de salida: 0 = ok, 1 = error (mensaje claro en español).
"""
from __future__ import annotations

import argparse
import sys

from . import config as C


def main(argv=None) -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="champions", description="Simulador Monte Carlo de la Champions League 2026/27")
    ap.add_argument("--sims", type=int, default=C.N_SIMS)
    ap.add_argument("--semilla", type=int, default=C.SEMILLA)
    ap.add_argument("--sin-red", action="store_true", help="no descarga nada: usa la caché de Wikipedia y de las ligas")
    ap.add_argument("--sin-excel", action="store_true")
    ap.add_argument("--guardar-jornadas", action="store_true",
                    help="guarda antes la simulación de cada jornada cerrada que falte (data/champions/jornadas_2026_27; solo la tarea de GitHub)")
    a = ap.parse_args(argv)
    if a.sims < 100:
        print("Error: --sims debe ser al menos 100.", file=sys.stderr)
        return 1
    try:
        from . import datos as D
        from . import descarga as DS
        from . import excel as X
        from . import produccion as P
        from . import salida as S
        if not a.sin_red:
            DS.descargar_ligas(actual=True)
        prod = P.construir(sin_red=a.sin_red)
        D.comprobar_nombres([e["clave"] for e in prod["meta"]["equipos"]])
        if a.guardar_jornadas:
            from . import jornadas as J
            J.guardar_pendientes(a.sims, limite_segundos=15 * 60)
        res = P.simular(prod, a.sims, a.semilla)
        doc = S.documento(prod, res)
        err = S.validar_documento(doc)
        if err:
            raise ValueError("El JSON no cumple su contrato: " + "; ".join(err))
        S.escribir_json(doc)
        print(f"JSON: {C.JSON_SALIDA}")
        if not a.sin_excel:
            print(f"Excel: {X.construir(prod, res, doc)}")
        top = sorted(doc["equipos"], key=lambda e: -e["p_campeon"])[:5]
        print("Favoritos: " + ", ".join(f"{e['equipo']} {100 * e['p_campeon']:.1f} %" for e in top))
        for av in doc["avisos"]:
            print("AVISO:", av)
        return 0
    except Exception as e:  # noqa: BLE001 - mensaje claro al usuario
        print(f"Error en el simulador de la Champions: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
