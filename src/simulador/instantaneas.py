"""Copia semanal de la simulación de Primera y Segunda, para puntuarla al final de la temporada.

    PYTHONPATH=src python -m simulador.instantaneas      (después de actualizar_todo.py; no simula ni descarga nada)

Copia outputs/simulacion_temporada.json (y su meta) a data/simulador/predicciones_2026_27/AAAA-Snn.json: una por
semana ISO, la primera de martes en adelante, y solo si la simulación es de hoy. Nunca sobrescribe. Lo ejecuta la
tarea diaria de GitHub Actions, que es la única que debe escribir ahí.
"""
from __future__ import annotations

import datetime as dt
import json
import sys

from champions.instantaneas import commit_actual

from .config import ROOT

DIR = ROOT / "data/simulador/predicciones_2026_27"
SIMULACION = ROOT / "outputs/simulacion_temporada.json"
META = ROOT / "outputs/simulacion_meta.json"


def semana_a_guardar(generado: dt.date, hoy: dt.date) -> tuple[str | None, str]:
    """("AAAA-Snn", "") si toca guardar la simulación generada en `generado`; (None, motivo) si no."""
    if generado != hoy:
        return None, f"la simulación es del {generado.isoformat()}, no de hoy"
    if hoy.weekday() == 0:
        return None, "es lunes: se espera al martes, con la jornada terminada"
    anyo, semana, _ = hoy.isocalendar()
    return f"{anyo}-S{semana:02d}", ""


def main() -> int:
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    try:
        if not SIMULACION.exists():
            print("Sin copia semanal: no hay simulación de ligas.")
            return 0
        doc = json.loads(SIMULACION.read_text(encoding="utf-8"))
        semana, motivo = semana_a_guardar(dt.date.fromisoformat(doc["generado"][:10]), dt.date.today())
        if semana is None:
            print(f"Sin copia semanal: {motivo}.")
            return 0
        ruta = DIR / f"{semana}.json"
        if ruta.exists():
            print(f"La semana {semana} ya estaba guardada.")
            return 0
        meta = json.loads(META.read_text(encoding="utf-8"))
        DIR.mkdir(parents=True, exist_ok=True)
        with open(ruta, "x", encoding="utf-8", newline="\n") as f:
            json.dump({"semana": semana, "commit": commit_actual(), "meta": meta, "simulacion": doc}, f,
                      ensure_ascii=False, indent=1, allow_nan=False)
            f.write("\n")
        print(f"Guardada la semana {semana}: {ruta}")
        return 0
    except Exception as e:  # noqa: BLE001 - mensaje claro en el log de la tarea
        print(f"Error al guardar la simulación de las ligas: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
