"""python -m simulador --liga SP1|SP2|todas --sims 10000   (desde la raíz, con PYTHONPATH=src)"""
from __future__ import annotations

import argparse
import sys
import time

from . import config, datos, excel, produccion, salida


def main(argv=None) -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="simulador", description="Simulador Monte Carlo de Primera y Segunda.")
    ap.add_argument("--liga", choices=("SP1", "SP2", "todas"), default="todas")
    ap.add_argument("--sims", type=int, default=config.N_SIMS)
    ap.add_argument("--semilla", type=int, default=config.SEMILLA)
    ap.add_argument("--sin-excel", action="store_true")
    ap.add_argument("--recursivo", action="store_true", help="desempate: repetir la mini-liga entre los que sigan empatados (no es el protocolo)")
    a = ap.parse_args(argv)
    if a.sims < 100:
        ap.error("--sims debe ser al menos 100")
    try:
        con = datos.conectar()
    except (FileNotFoundError, RuntimeError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    divisiones = ["SP1", "SP2"] if a.liga == "todas" else [a.liga]
    res_div, metas = {}, {}
    for k, d in enumerate(divisiones):
        t0 = time.time()
        liga, meta = produccion.construir(con, d)
        res = liga.simular(a.sims, a.semilla + k, recursivo=a.recursivo)
        meta.update({"semilla_division": a.semilla + k, "desempates_al_azar": res.empates_azar,
                     "simulaciones_con_empate_a_puntos": res.sims_con_empate, "desempate_recursivo": a.recursivo,
                     "segundos": round(time.time() - t0, 1)})
        res_div[d], metas[d] = (liga, res), meta
        print(f"{d}: {meta['jugados']} jugados, {meta['pendientes']} pendientes, fuentes de p {meta['fuentes_p']}, {meta['segundos']} s")
        for av in meta["avisos"]:
            print("  AVISO:", av)
    if not a.sin_excel:
        try:
            excel.comprobar_nombres(res_div)
        except ValueError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1
    doc = salida.escribir_json(res_div, a.sims)
    salida.escribir_meta(metas, a.semilla, a.sims, {"modelo": "v4/v2", "recursivo": a.recursivo, "validacion": excel._estado_validacion()})
    print("Escrito", config.JSON_SALIDA, "y", config.META_SALIDA)
    if not a.sin_excel:
        print("Escrito", excel.construir(res_div, metas, a.sims, a.semilla))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
