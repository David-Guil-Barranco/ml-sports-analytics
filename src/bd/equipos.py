"""Unificación de nombres de equipos.

Clave interna = nombre Football-Data actual (el que usa el proyecto, p. ej. 'Ath Madrid').
Football-Data cambia a veces la grafía de un mismo club entre temporadas: esas variantes
se resuelven en MISMO_CLUB. Dos clubes distintos con nombre parecido ('Extremadura' de los
años 90 y 'Extremadura UD' de 2018-20) NO se unen.
"""
from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]

# variante de Football-Data -> clave interna (mismo club)
MISMO_CLUB = {
    "Villareal": "Villarreal",
    "Leonesa": "Cultural Leonesa",
    "Orense": "Ourense",
    "U.Las Palmas": "Las Palmas",
    "Lerida": "Lleida",
}


def clave_equipo(nombre_fd: str) -> str:
    """Clave interna estable a partir del nombre tal cual viene en Football-Data."""
    nombre = " ".join(str(nombre_fd).split())
    return MISMO_CLUB.get(nombre, nombre)


def clave_normalizada_modelo(nombre: str) -> str:
    """Clave normalizada que usa el modelo del proyecto (`modelo_base.team_key`), solo lectura."""
    ruta = str(RAIZ / "src" / "laliga")
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
    import modelo_base  # noqa: WPS433

    return modelo_base.team_key(nombre)
