# Modelo Poisson de marcadores para 1-X-2

## Método

Entrenamiento: temporadas 2021/22–2024/25 (1520 partidos, 3040 observaciones de goles de equipo). Se dejó fuera toda la 2025/26 para usarla como temporada de prueba. El parámetro de regularización (alpha=0.0001) se seleccionó con validación cronológica previa, usando 2023/24 y 2024/25, sin mirar 2025/26. El modelo estima ataque, defensa rival, ventaja local y tendencia de temporada. No usa cuotas como entradas. Equipos sin historial en Primera se estiman cerca de la media por regularización.

Para cada partido estima `λ_local` y `λ_visitante`; calcula la probabilidad de los marcadores 0–0 hasta 10–10 como producto de dos Poisson independientes y suma la matriz en las zonas de victoria local, empate y victoria visitante. La cola por encima de 10 goles se renormaliza. Las cuotas solo se usan después, para la comparación y la liquidación hipotética.

La evaluación principal es toda la temporada 2025/26 (380 partidos), que no interviene en el ajuste. Como comprobación secundaria se incluyen las jornadas 1–7 de 2026/27 (69 partidos), también fuera del entrenamiento. En 2025/26 no tenían historial en el entrenamiento los equipos: Oviedo.

## Temporada completa 2025/26 (prueba fuera de muestra)

| Sistema | Acierto 1-X-2 | Log loss | Brier | Marcador modal exacto | Beneficio flat Bet365 | ROI |
|---|---:|---:|---:|---:|---:|---:|
| Poisson | 51.8% | 0.9869 | 0.5863 | 61/380 | -4.43 | -1.17% |
| Mercado sin margen | 54.5% | 0.9641 | 0.5715 | — | +7.48 | +1.97% |

## Jornadas 1–7 de 2026/27 (comprobación secundaria)

| Sistema | Acierto 1-X-2 | Log loss | Brier | Marcador modal exacto | Beneficio flat Bet365 | ROI |
|---|---:|---:|---:|---:|---:|---:|
| Poisson | 58.0% | 0.9516 | 0.5654 | 11/69 | +9.07 | +13.14% |
| Mercado sin margen | 55.1% | 0.9434 | 0.5592 | — | -0.03 | -0.04% |

La simulación asigna una unidad a cada pick 1-X-2 más probable: acierto = cuota Bet365 menos uno; fallo = menos una unidad. El ROI es beneficio neto dividido por el total de apuestas. Es retrospectiva y no representa apuestas reales. El marcador exacto modal puede ser distinto del resultado 1-X-2 más probable, porque este último suma muchos marcadores.

Predicciones partido a partido de la prueba principal: `data/laliga/predicciones_scoreline_1x2_2025-26_holdout.csv`. Comprobación 2026/27: `data/laliga/predicciones_scoreline_1x2_jornadas_1-7.csv`.
