"""Constantes del simulador de la Champions (protocolo docs/protocolo_champions.md, aprobado 15/11/2026)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUTA_BD = ROOT / "data/bd/futbol.sqlite"
TEMPORADA_BD = "2026-27"
SEMILLA = 20261115
N_SIMS = 10000

DIR_WIKI = ROOT / "data/externos/champions_2026_27"
WIKI_PAGINA = "2026–27 UEFA Champions League league phase"
WIKI_API = "https://en.wikipedia.org/w/api.php"
WIKI_JSON = DIR_WIKI / "api_response.json"
USER_AGENT_WIKI = "SimuladorChampionsPersonal/1.0 (proyecto docente personal sin fines comerciales; una peticion por ejecucion)"
USER_AGENT_FD = "Mozilla/5.0 (cliente de datos; uso personal)"

DIR_LIGAS = ROOT / "data/externos/ligas_europa"
# Ligas nacionales de Football-Data (código -> país UEFA/FIFA de tres letras, el de champions_clubes)
LIGAS = {"E0": "ENG", "D1": "GER", "I1": "ITA", "F1": "FRA", "P1": "POR", "N1": "NED", "B1": "BEL",
         "SC0": "SCO", "T1": "TUR", "G1": "GRE"}
FD_URL = "https://www.football-data.co.uk/mmz4281/{aazz}/{liga}.csv"
PRIMERA_TEMPORADA_FD = 2008     # 2008/09

ALIAS_JSON = Path(__file__).with_name("alias_clubes.json")
NOMBRES_JSON = Path(__file__).with_name("nombres_clubes.json")

DIR_DATOS = ROOT / "data/champions"
ELO_PARAMS_JSON = DIR_DATOS / "elo_europeo_params.json"
ELO_PARTIDOS_CSV = DIR_DATOS / "elo_champions_prepartido.csv"
ELO_ACTUAL_CSV = DIR_DATOS / "elo_actual.csv"
ELO_METRICAS_JSON = DIR_DATOS / "elo_metricas.json"
DIR_VALIDACION = DIR_DATOS / "validacion"
RESUMEN_VALIDACION = DIR_VALIDACION / "resumen.json"
INFORME_VALIDACION = ROOT / "docs/champions/validacion_champions.md"
INFORME_ELO = ROOT / "docs/champions/elo_europeo.md"

DIR_SALIDA = ROOT / "outputs"
DIR_EXCELS = ROOT / "EXCELS"   # los Excel para abrir a mano, separados del resto de salidas
JSON_SALIDA = DIR_SALIDA / "simulacion_champions.json"
EXCEL_SALIDA = DIR_EXCELS / "simulacion_champions.xlsx"
RHO_JSON = ROOT / "data/laliga/v2/rho_dc_v2.json"

# Elo (punto de partida: Elo v2 del proyecto, src/laliga/v2/elo_v2.py; NO se buscan más hiperparámetros)
ELO_INICIAL = 1500.0
ELO_K = 16.0
ELO_HFA = 55.0
ELO_OFS_NUEVO = 60.0       # equipo recién llegado a una liga: media interna de su liga menos 60
ELO_OFS_SIN_LIGA = 60.0    # nivel inicial de «sin liga»: 60 puntos por debajo de la media de las ligas
ANCLA_REJILLA = (0.0, 0.02, 0.05, 0.1, 0.2, 0.4, 0.7, 1.0)   # ampliada una vez (0.7 y 1.0) porque el óptimo estaba en el borde 0.4; ver informe
SELECCION = ("2009-10", "2022-23")
CONFIRMACION = ("2023-24", "2025-26")

PENALTIS_MEJOR_ELO = 0.52
RHO_DIVISION = "SP1"       # rho Dixon-Coles congelado del proyecto (el de Primera) para el modelo de goles


def preparar_rutas() -> None:
    """src en sys.path (para reutilizar funciones de simulador y laliga)."""
    p = str(ROOT / "src")
    if p not in sys.path:
        sys.path.insert(0, p)
