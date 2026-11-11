# Modelo de marcador exacto para 1-X-2: jornadas 1–7 de 2026/27

## Método

Entrené un modelo Poisson de ataque/defensa con goles de las cinco temporadas anteriores (1.900 partidos, convertidos en 3.800 observaciones de goles de equipo). El modelo incluye ataque del equipo, defensa rival, ventaja local y una tendencia lineal de temporada. No usa cuotas como entradas. Los equipos sin historial en Primera quedan con una estimación cercana a la media por la regularización.

Para cada partido estima `λ_local` y `λ_visitante`. Luego calcula la probabilidad de cada marcador `i-j` como `Poisson(i; λ_local) × Poisson(j; λ_visitante)`. Se consideran goles de 0 a 10 y se renormaliza el pequeño residuo de cola. La probabilidad 1 es la suma de marcadores donde el local marca más; X suma los marcadores iguales; 2 suma los que dan más goles al visitante.

Evaluación fuera de muestra en 69 partidos disputados. Se compara con probabilidades del promedio de cuotas sin margen.

## Resultados

| Sistema | Acierto 1-X-2 | Log loss (menor mejor) | Brier (menor mejor) |
|---|---:|---:|---:|
| Poisson de marcador exacto | 44.9% | 1.0538 | 0.6356 |
| Promedio de mercado sin margen | 55.1% | 0.9434 | 0.5592 |

El marcador exacto más probable coincidió en 10/69 partidos. Con una unidad plana en el 1-X-2 más probable a cuota Bet365: el modelo habría generado -1.26 unidades (-1.83% ROI); el pick del mercado, liquidado a esas mismas cuotas, -0.03 unidades (-0.04% ROI). No hubo apuestas reales.

El marcador exacto modal no es lo mismo que el resultado 1-X-2 más probable: un empate concreto puede ser el marcador individual más probable aunque la suma de todas las victorias locales sea mayor. Las probabilidades 1-X-2 se obtienen sumando toda la matriz, no comparando solo marcadores modales.

Predicciones partido a partido: `data/laliga/predicciones_scoreline_1x2_jornadas_1-7.csv`.
