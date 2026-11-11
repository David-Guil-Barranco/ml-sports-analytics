# Modelo de marcadores para La Quiniela

## Método

Este modelo estima goles esperados para local y visitante a partir de promedios exponenciales de goles marcados/encajados por equipo y condición local/visitante. Para cada partido calcula la matriz de probabilidades Poisson de marcadores 0–10, obtiene el marcador modal y suma las celdas para derivar P(1), P(X) y P(2). No usa cuotas. El estado de cada equipo se actualiza solo después de predecir los 14 partidos de la tarjeta.

Los parámetros se seleccionaron minimizando log loss en 2023/24 y 2024/25; 2025/26 queda como prueba final. Parámetros seleccionados: decay=0.95, prior=3.0 apariciones y fuerza=1.0.

La fuente no identifica competición para 15.344 de sus 15.484 partidos 1–14 (`UNKNOWN`; otros 140 están vacíos). Este experimento, por tanto, mezcla Primera, Segunda y potencialmente otras competiciones: no es una evaluación del alcance español solicitado y no debe tratarse como modelo de goles operativo. La nueva evaluación restringida está en `evaluacion_modelo_sp1_sp2.md`.

## Probabilidades 1-X-2 fuera de muestra

| Temporada | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Marcador modal exacto |
|---|---|---:|---:|---:|---:|---:|
| 2023-2024 | Poisson scoreline Quiniela | 980 | 49.6% | 1.0301 | 0.6179 | 11.4% |
| 2024-2025 | Poisson scoreline Quiniela | 1064 | 50.9% | 1.0043 | 0.5983 | 10.1% |
| 2025-2026 | Poisson scoreline Quiniela | 1036 | 50.0% | 1.0226 | 0.6126 | 11.5% |

## Comparación directa en 2025/26

| Modelo | Acierto | Log loss ↓ | Brier ↓ |
|---|---:|---:|---:|
| Poisson scoreline Quiniela | 50.0% | 1.0226 | 0.6126 |
| Elo | 50.1% | 1.0118 | 0.6046 |
| Elo+goles+forma | 50.8% | 1.0061 | 0.6010 |

## Límite del resultado

En 2025/26 el Poisson sencillo queda por detrás del modelo directo Elo+goles+forma: 50,0% frente a 50,8% de acierto, log loss 1,0226 frente a 1,0061 y Brier 0,6126 frente a 0,6010. También consigue menos jornadas con 13+ en los boletos: con 1.000 €, 5/74 frente a 9/74. Por tanto, esta implementación scoreline-first no sustituye al modelo directo actual.

Una mejora en 1-X-2 no garantiza que mejoren las columnas ni los premios. La selección de dobles/triples mantiene el método de cobertura de los 14 signos y la hipótesis de independencia. Esta prueba no demuestra rentabilidad. La ausencia de categoría/competición por partido y el pequeño número de tarjetas de prueba son limitaciones importantes; para mejorar el Poisson necesitamos primero clasificar cada encuentro por competición y dar más contexto a las tasas de gol.

Archivos: `data/quiniela/evaluacion_scoreline_quiniela.csv`, `data/quiniela/evaluacion_scoreline_quiniela_tarjetas.csv`, `data/quiniela/ajuste_scoreline_quiniela.csv`, y las predicciones de la temporada de prueba en `data/quiniela/predicciones_scoreline_quiniela_2025-26.csv`.
