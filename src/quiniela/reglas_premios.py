"""Reglas de reparto de premios de La Quiniela (SELAE).

Fuente: SELAE, "Normas que regulan los concursos de pronósticos de la apuesta deportiva en su modalidad de
La Quiniela", aplicables desde la temporada 2017/18 (Normas 5ª, 6ª, 7ª y 8ª), publicadas en
https://www.hacienda.gob.es/DocLeyes/REPOSITORIO%20NORMATIVA/58018anexo.pdf ; el 55 % a premios también figura en
https://www.loteriasyapuestas.es/es/centro-de-ayuda/como-se-juega/como-jugar-a-la-quiniela
Las cuotas por categoría se han comprobado contra el archivo de premios de terceros (ver `verificar_reglas`).
"""
from __future__ import annotations

PRECIO_COLUMNA = 0.75                      # Norma 5ª (incluye Pleno al 15)
PORCENTAJE_PREMIOS = 0.55                  # Norma 6ª: 55 % de la recaudación íntegra
PORCENTAJE_ORDINARIAS = 0.475              # Norma 6ª.a: 47,5 % a las cinco categorías ordinarias
PORCENTAJE_ESPECIAL = 0.075                # Norma 6ª.b: 7,5 % a la Categoría Especial (14 + Pleno al 15)
# Norma 7ª.1: reparto del total de recaudación por categoría ordinaria (aciertos -> fracción de la recaudación)
SHARE = {14: 0.16, 13: 0.075, 12: 0.075, 11: 0.075, 10: 0.09}
# Norma 7ª.2-7ª.6: categoría sin acertantes -> su fondo pasa a la inferior (13->12->11->10) o, la 14 y la 10, a la Especial;
# Cuarta/Tercera/Segunda se anulan si el premio sale < 1 €, Quinta si < 1,50 €. El modelo de EV no recoge estos traspasos.
# El "bote" es el fondo acumulado en la Categoría Especial.


def verificar_reglas(ruta_premios) -> dict:
    """Contrasta SHARE con el archivo de premios (de terceros): fracción implícita premio*ganadores/recaudación."""
    import numpy as np
    import pandas as pd
    p = pd.read_csv(ruta_premios, sep=";")
    out = {}
    for k, s in SHARE.items():
        ok = p[p[f"winners{k}"] > 0]
        frac = ok[f"prize{k}_eur"] * ok[f"winners{k}"] / ok.revenue_eur
        out[k] = {"teorica": s, "mediana_observada": float(np.median(frac)), "n": int(len(ok)),
                  "p10_p90": [float(np.percentile(frac, 10)), float(np.percentile(frac, 90))]}
    return out
