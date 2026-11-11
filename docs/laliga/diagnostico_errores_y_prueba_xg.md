# Diagnóstico de errores y prueba de xG

## Qué se evaluó

Se revisaron los errores partido a partido de las predicciones walk-forward 2023/24–2025/26. Son predicciones calculadas con temporadas anteriores, no cuotas. Se cruzaron con tasas de goles esperados del Poisson entrenado con goles solo para agrupar partidos por total esperado. Además, se probó una variante 1-X-2 que añade forma xG previa (xGF/xGA de partidos anteriores) a Elo+forma/goles. La prueba final de xG quedó reservada en 2018/19 y 2019/20; cada año se entrenó exclusivamente con temporadas previas y ambos modelos se midieron en los mismos partidos, tras exigir al menos tres apariciones xG previas por equipo.

## Resultado del test reservado de forma xG

| Temporada | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ |
|---|---|---:|---:|---:|---:|
| 18-19 | Elo + forma/goles | 336 | 45.83% | 1.0278 | 0.6143 |
| 18-19 | Elo + forma/goles + forma xG | 336 | 47.02% | 1.0283 | 0.6135 |
| 19-20 | Elo + forma/goles | 307 | 52.12% | 1.0024 | 0.5991 |
| 19-20 | Elo + forma/goles + forma xG | 307 | 52.77% | 0.9991 | 0.5968 |

## En qué situaciones falla más el modelo actual

El modelo actual en esta tabla es Elo+forma/goles. `Acierto` es la proporción de signos más probables acertados; `Log loss` y `Brier` miden también la calidad de las probabilidades. La confianza del favorito se compara con su tasa real de acierto. La categoría de recién ascendido usa clubes que estaban en SP2 pero no SP1 la temporada anterior. Las bandas de goles esperados usan lambdas del modelo de goles previo al partido.

| Situación | Partidos | Acierto | Log loss ↓ | Brier ↓ | Confianza media | Acierto favorito real | Empates reales |
|---|---:|---:|---:|---:|---:|---:|---:|
| División: SP1 | 1,140 | 51.84% | 0.9861 | 0.5871 | 50.98% | — | 26.05% |
| División: SP2 | 1,386 | 46.32% | 1.0531 | 0.6350 | 46.39% | — | 27.71% |
| Confianza del signo favorito: ≤40% | 586 | 37.71% | 1.0908 | 0.6615 | 37.16% | 37.71% | 29.52% |
| Confianza del signo favorito: 40–50% | 971 | 46.04% | 1.0654 | 0.6432 | 44.94% | 46.04% | 28.73% |
| Confianza del signo favorito: 50–60% | 632 | 52.06% | 1.0190 | 0.6105 | 54.21% | 52.06% | 26.58% |
| Confianza del signo favorito: 60–70% | 241 | 64.73% | 0.8700 | 0.5082 | 64.28% | 64.73% | 22.41% |
| Confianza del signo favorito: >70% | 96 | 83.33% | 0.5872 | 0.3005 | 75.53% | 83.33% | 7.29% |
| Goles esperados Poisson: ≤2.2 | 1,114 | 45.06% | 1.0602 | 0.6404 | 45.83% | — | 29.44% |
| Goles esperados Poisson: 2.2–2.8 | 1,184 | 48.23% | 1.0295 | 0.6178 | 48.62% | — | 26.44% |
| Goles esperados Poisson: >2.8 | 228 | 70.18% | 0.8060 | 0.4582 | 60.48% | — | 17.54% |
| Sin recién ascendido | 2,202 | 47.87% | 1.0328 | 0.6204 | 48.28% | — | 27.11% |
| Con recién ascendido | 324 | 55.25% | 0.9551 | 0.5652 | 49.71% | — | 25.93% |

## Calibración media por división

| División | Prob. media estimada 1/X/2 | Frecuencia real 1/X/2 |
|---|---:|---:|
| SP1 | 46.94%/25.00%/28.06% | 45.79%/26.05%/28.16% |
| SP2 | 45.57%/29.33%/25.10% | 45.89%/27.71%/26.41% |

## Lectura y decisión sobre xG

La prueba anterior del modelo que entrenaba directamente las tasas de ataque/defensa con xG quedó por debajo del modelo entrenado con goles (1.900 partidos: 51.63% vs 52.74% de acierto; log loss 0.9836 vs 0.9778; Brier 0.5858 vs 0.5825). Esta prueba adicional es más fiel a xG como predictor: agrega solo xG pasado a las variables, nunca el xG del propio partido. En las dos temporadas reservadas la forma xG mejora el acierto y Brier en cada temporada; el log loss es un poco peor en 2018/19 y mejor en 2019/20. Ponderando ambos años (643 partidos), el acierto sube de 48.83% a 49.77%, el log loss baja de 1.0157 a 1.0144 y Brier de 0.6071 a 0.6055. Es una señal positiva pequeña, basada en solo dos temporadas y solo Primera. Conservo xG como candidato experimental para Primera; no lo activo como predictor general de SP1/SP2 ni afirmo que ya sea una mejora robusta.

La probabilidad media de cada signo está bien calibrada por división (tabla anterior). Que la X casi nunca sea el signo más probable no es un defecto: también el mercado la elige como signo modal en menos del 1% de los partidos (ver `docs/laliga/evaluacion_modelo_sp1_sp2.md`).

La confianza tampoco parece sobrevalorar sistemáticamente a los favoritos en estas temporadas: entre picks con 60–70% de confianza, acierta 64.7%; en los 96 picks superiores al 70%, acierta 83.3%. Segunda sí rinde peor que Primera (46.3% frente a 51.8%). Los partidos con un equipo recién ascendido no fueron el segmento más débil (55.2%, n=324), aunque esa muestra es menor y no permite concluir que el ascenso ayude.

## Archivos

- Errores 2023/24–2025/26 partido a partido: `data/laliga/analisis_partido_partido_2023-2026.csv`
- Predicciones y comparación xG partido a partido: `data/laliga/backtest_xg_features_holdout.csv`
- Métricas del test xG: `data/laliga/backtest_xg_features_holdout.csv`.
