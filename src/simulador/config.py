"""Constantes del simulador (protocolo docs/protocolo_simulador.md, aprobado 15/11/2026)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUTA_BD = ROOT / "data/bd/futbol.sqlite"
TEMPORADA_BD = "2026-27"      # formato de la BD
TEMPORADA = "26-27"           # formato de los modelos
SEMILLA = 20261115
N_SIMS = 10000
DIR_SALIDA = ROOT / "outputs"
DIR_EXCELS = ROOT / "EXCELS"   # los Excel para abrir a mano, separados del resto de salidas
JSON_SALIDA = DIR_SALIDA / "simulacion_temporada.json"
META_SALIDA = DIR_SALIDA / "simulacion_meta.json"
EXCEL_SALIDA = DIR_EXCELS / "simulacion_temporada.xlsx"
RHO_JSON = ROOT / "data/laliga/v2/rho_dc_v2.json"
CAPTURADAS = ROOT / "data/quiniela/cuotas/cuotas_capturadas.csv"
DIR_VALIDACION = ROOT / "data/simulador/validacion"
INFORME_VALIDACION = ROOT / "docs/simulador/validacion_simulador.md"
RESUMEN_VALIDACION = ROOT / "data/simulador/validacion/resumen.json"

NOMBRES = {"SP1": "Primera", "SP2": "Segunda"}
N_EQUIPOS = {"SP1": 20, "SP2": 22}
# Zonas acordadas con David (AGENTS.md, 14/11/2026): (id, etiqueta, desde, hasta, tipo)
ZONAS = {
    "SP1": [("titulo", "Título", 1, 1, "bueno"), ("europa", "Europa", 1, 7, "bueno"), ("descenso", "Descenso", 18, 20, "malo")],
    "SP2": [("ascenso", "Ascenso", 1, 2, "bueno"), ("playoff", "Playoff", 3, 6, "neutro"), ("descenso", "Descenso", 19, 22, "malo")],
}


def preparar_rutas() -> None:
    """Pone en sys.path las carpetas de código de los modelos (solo lectura de esos módulos)."""
    for sub in ("src/laliga", "src/laliga/v2", "src/laliga/v4", "src/quiniela"):
        p = str(ROOT / sub)
        if p not in sys.path:
            sys.path.insert(0, p)
