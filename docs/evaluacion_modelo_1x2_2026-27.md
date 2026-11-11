# Evaluación 1-X-2, LaLiga 2026/27 jornadas 1–7

## Diseño

- Entrenamiento: temporadas 2021/22 a 2025/26 (1900 partidos).
- Evaluación fuera de muestra: las jornadas 1–7 de 2026/27 (69 partidos; un partido aplazado de la jornada 6 no entra).
- Entradas del XGBoost: probabilidades 1-X-2 sin margen y margen de Bet365 y del promedio de mercado. No se usaron cuotas de cierre ni resultados de 2026/27 para entrenar.
- Comparación probabilística: promedio del mercado normalizado para quitar el margen.
- Simulación: una unidad fija por partido a cuotas Bet365; el pick del modelo es la clase más probable. También se informa una estrategia exploratoria de valor estimado ≥5%.

## Métricas probabilísticas

| Sistema | Acierto | Log loss (menor es mejor) | Brier multiclass (menor es mejor) |
|---|---:|---:|---:|
| XGBoost 1-X-2 | 53.6% | 0.9769 | 0.5823 |
| Promedio mercado sin margen | 55.1% | 0.9434 | 0.5592 |

## Aciertos del modelo por jornada

| Jornada | Partidos | Aciertos | Porcentaje |
|---:|---:|---:|---:|
| 1 | 10 | 6 | 60.0% |
| 2 | 10 | 4 | 40.0% |
| 3 | 10 | 7 | 70.0% |
| 4 | 10 | 4 | 40.0% |
| 5 | 10 | 5 | 50.0% |
| 6 | 9 | 6 | 66.7% |
| 7 | 10 | 5 | 50.0% |
| **Total** | **69** | **37** | **53.6%** |

## Simulación plana con Bet365

| Estrategia | Apuestas | Beneficio neto (unidades) | ROI |
|---|---:|---:|---:|
| Pick más probable XGBoost, una apuesta por partido | 69 | -2.58 | -3.74% |
| Favorito del promedio de mercado, cuota Bet365 | 69 | -0.03 | -0.04% |
| Pick de mayor EV estimado ≥5% | 49 | -13.03 | -26.59% |

La muestra actual es pequeña y el modelo conoce las cuotas de las casas como entradas. El rendimiento de 69 partidos no demuestra una ventaja estable; una estrategia basada en el EV estimado es especialmente sensible a mala calibración. El contraste útil aquí es si mejora las métricas probabilísticas frente al promedio de mercado y si mantiene rendimiento en muchas más jornadas futuras.

Predicciones partido a partido: `data/laliga/predicciones_1x2_jornadas_1-7.csv`.
