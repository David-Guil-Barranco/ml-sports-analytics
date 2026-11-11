# Evaluación de mejoras del modelo de La Quiniela

## Diseño

Se comparó el modelo Elo actual con una variante que añade goles y puntos recientes por equipo mediante promedios exponenciales, con regresión logística multinomial. No se usan cuotas. Las 14 predicciones de cada tarjeta se producen antes de actualizar el modelo con los resultados de esa tarjeta. El selector de boletos, el precio por columna y los presupuestos se mantienen iguales para que la comparación aísle el pronóstico.

2023/24 y 2024/25 son comprobaciones cronológicas de desarrollo. 2025/26 se reservó como evaluación final: sus resultados no entran en el ajuste de pesos de ninguna tarjeta de esa temporada; sí se actualiza el estado de forma/Elo después de cada jornada ya terminada, como ocurriría en una predicción real.

## Probabilidades 1-X-2

| Temporada | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ |
|---|---|---:|---:|---:|---:|
| 2023-2024 | Elo | 980 | 49.8% | 1.0154 | 0.6073 |
| 2023-2024 | Elo+goles+forma | 980 | 50.3% | 1.0092 | 0.6030 |
| 2024-2025 | Elo | 1064 | 52.3% | 0.9929 | 0.5913 |
| 2024-2025 | Elo+goles+forma | 1064 | 53.5% | 0.9841 | 0.5844 |
| 2025-2026 | Elo | 1036 | 50.1% | 1.0118 | 0.6046 |
| 2025-2026 | Elo+goles+forma | 1036 | 50.8% | 1.0061 | 0.6010 |

## Boletos de 14 signos por jornada

Máximo de aciertos entre las columnas compradas y número de columnas con al menos 13/14. No son premios ni rentabilidad.

| Temporada | Modelo | Jornadas | Max. medio (10 €) | Jornadas 13+ (10 €) | Max. medio (100 €) | Jornadas 13+ (100 €) | Max. medio (1.000 €) | Jornadas 13+ (1.000 €) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2023-2024 | Elo | 70 | 8.37 | 0 | 9.20 | 4 | 10.53 | 8 |
| 2023-2024 | Elo+goles+forma | 70 | 8.41 | 0 | 9.31 | 1 | 10.69 | 8 |
| 2024-2025 | Elo | 76 | 8.75 | 1 | 9.61 | 2 | 10.87 | 13 |
| 2024-2025 | Elo+goles+forma | 76 | 8.82 | 1 | 9.68 | 1 | 11.08 | 17 |
| 2025-2026 | Elo | 74 | 8.39 | 0 | 9.28 | 1 | 10.66 | 6 |
| 2025-2026 | Elo+goles+forma | 74 | 8.58 | 1 | 9.50 | 2 | 10.73 | 9 |

## Interpretación

El modelo Elo+goles+forma mejora las métricas probabilísticas en 2025/26. Con el selector nuevo de 13+, ambas variantes produjeron 1/74, 2/74 y 9/74 jornadas con 13+ en esa temporada para los presupuestos 10, 100 y 1.000 €. Esto no prueba que el modelo de signos o el optimizador sean superiores: 74 jornadas son pocas y el selector prioriza probabilidad estimada, no premios reales. El sistema supone independencia entre partidos y no incluye Pleno al 15.

Archivos: `data/quiniela/evaluacion_mejoras_modelo_quiniela.csv`, `data/quiniela/evaluacion_mejoras_modelo_quiniela_tarjetas.csv` y predicciones de 2025/26 en el mismo directorio.
