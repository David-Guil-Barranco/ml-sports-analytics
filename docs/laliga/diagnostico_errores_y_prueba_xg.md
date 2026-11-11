# Diagnóstico de errores y prueba de xG

## Qué se evaluó

Se revisaron los errores partido a partido de las predicciones walk-forward 2023/24–2025/26. Son predicciones calculadas con temporadas anteriores, no cuotas. Se cruzaron con tasas de goles esperados del Poisson entrenado con goles solo para agrupar partidos por total esperado. Además, se probó una variante 1-X-2 que añade forma xG previa (xGF/xGA de partidos anteriores) a Elo+forma/goles. La prueba final de xG quedó reservada en 2018/19 y 2019/20; cada año se entrenó exclusivamente con temporadas previas y ambos modelos se midieron en los mismos partidos, tras exigir al menos tres apariciones xG previas por equipo.

## Resultado del test reservado de forma xG

| Temporada | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall X | Predice X |
|---|---|---:|---:|---:|---:|---:|---:|
| 18-19 | Elo + forma/goles | 336 | 45.83% | 1.0278 | 0.6143 | 0.00% | 0.00% |
| 18-19 | Elo + forma/goles + forma xG | 336 | 47.02% | 1.0283 | 0.6135 | 0.00% | 0.00% |
| 19-20 | Elo + forma/goles | 307 | 52.12% | 1.0024 | 0.5991 | 0.00% | 0.00% |
| 19-20 | Elo + forma/goles + forma xG | 307 | 52.77% | 0.9991 | 0.5968 | 0.00% | 0.33% |

## En qué situaciones falla más el modelo actual

El modelo actual en esta tabla es Elo+forma/goles. `Acierto` es la proporción de signos más probables acertados; `Log loss` y `Brier` miden también la calidad de las probabilidades. La confianza del favorito se compara con su tasa real de acierto. La categoría de recién ascendido usa clubes que estaban en SP2 pero no SP1 la temporada anterior. Las bandas de goles esperados usan lambdas del modelo de goles previo al partido.

| Situación | Partidos | Acierto | Log loss ↓ | Brier ↓ | Confianza media | Acierto favorito real | X elegida | Empates reales |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| División: SP1 | 1,140 | 51.84% | 0.9861 | 0.5871 | 50.98% | — | 0.00% | 26.05% |
| División: SP2 | 1,386 | 46.32% | 1.0531 | 0.6350 | 46.39% | — | 2.67% | 27.71% |
| Confianza del signo favorito: ≤40% | 586 | 37.71% | 1.0908 | 0.6615 | 37.16% | 37.71% | 6.31% | 29.52% |
| Confianza del signo favorito: 40–50% | 971 | 46.04% | 1.0654 | 0.6432 | 44.94% | 46.04% | 0.00% | 28.73% |
| Confianza del signo favorito: 50–60% | 632 | 52.06% | 1.0190 | 0.6105 | 54.21% | 52.06% | 0.00% | 26.58% |
| Confianza del signo favorito: 60–70% | 241 | 64.73% | 0.8700 | 0.5082 | 64.28% | 64.73% | 0.00% | 22.41% |
| Confianza del signo favorito: >70% | 96 | 83.33% | 0.5872 | 0.3005 | 75.53% | 83.33% | 0.00% | 7.29% |
| Goles esperados Poisson: ≤2.2 | 1,114 | 45.06% | 1.0602 | 0.6404 | 45.83% | — | 2.06% | 29.44% |
| Goles esperados Poisson: 2.2–2.8 | 1,184 | 48.23% | 1.0295 | 0.6178 | 48.62% | — | 1.18% | 26.44% |
| Goles esperados Poisson: >2.8 | 228 | 70.18% | 0.8060 | 0.4582 | 60.48% | — | 0.00% | 17.54% |
| Sin recién ascendido | 2,202 | 47.87% | 1.0328 | 0.6204 | 48.28% | — | 1.68% | 27.11% |
| Con recién ascendido | 324 | 55.25% | 0.9551 | 0.5652 | 49.71% | — | 0.00% | 25.93% |

## Frecuencia y selección de empates

| División | Prob. media estimada 1/X/2 | Frecuencia real 1/X/2 | X elegida como signo principal | Recall de empates |
|---|---:|---:|---:|---:|
| SP1 | 46.94%/25.00%/28.06% | 45.79%/26.05%/28.16% | 0.00% | 0.00% |
| SP2 | 45.57%/29.33%/25.10% | 45.89%/27.71%/26.41% | 2.67% | 3.39% |

## Lectura y decisión sobre xG

La prueba anterior del modelo que entrenaba directamente las tasas de ataque/defensa con xG quedó por debajo del modelo entrenado con goles (1.900 partidos: 51.63% vs 52.74% de acierto; log loss 0.9836 vs 0.9778; Brier 0.5858 vs 0.5825). Esta prueba adicional es más fiel a xG como predictor: agrega solo xG pasado a las variables, nunca el xG del propio partido. En las dos temporadas reservadas la forma xG mejora el acierto y Brier en cada temporada; el log loss es un poco peor en 2018/19 y mejor en 2019/20. Ponderando ambos años (643 partidos), el acierto sube de 48.83% a 49.77%, el log loss baja de 1.0157 a 1.0144 y Brier de 0.6071 a 0.6055. Es una señal positiva pequeña, basada en solo dos temporadas y solo Primera. Conservo xG como candidato experimental para Primera; no lo activo como predictor general de SP1/SP2 ni afirmo que ya sea una mejora robusta.

El problema más claro que revela la muestra reciente no es la probabilidad media del empate: el modelo asigna a X una probabilidad media parecida a su frecuencia real, pero casi nunca la escoge como signo principal. En Primera estima 25.0% para X, frente a 26.1% de empates; aun así, selecciona X en 0% de los partidos. En Segunda estima 29.3%, frente a 27.7% reales; la escoge en 2.7% y detecta solo 3.4% de los empates. En partidos con ≤2.2 goles esperados asigna 29.2% a X frente al 29.4% real, pero su precisión de signo es 45.1%. La siguiente mejora prioritaria es comparar reglas de selección/cobertura de X cuando está cerca del signo más probable, sin inflar sus probabilidades a ciegas.

La confianza tampoco parece sobrevalorar sistemáticamente a los favoritos en estas temporadas: entre picks con 60–70% de confianza, acierta 64.7%; en los 96 picks superiores al 70%, acierta 83.3%. Segunda sí rinde peor que Primera (46.3% frente a 51.8%). Los partidos con un equipo recién ascendido no fueron el segmento más débil (55.2%, n=324), aunque esa muestra es menor y no permite concluir que el ascenso ayude.

## Archivos

- Errores 2023/24–2025/26 partido a partido: `data\laliga\analisis_partido_partido_2023-2026.csv`
- Predicciones y comparación xG partido a partido: `data\laliga\backtest_xg_features_holdout.csv`
- Métricas del test xG: `data\laliga\backtest_xg_features_holdout.csv`.

