# Baselines de azar y calibración del máximo de aciertos

Muestra pareada: 62 tarjetas oficiales, mismas jornadas y premios. La línea base aleatoria genera 10,000 carteras por presupuesto, con el mismo número de columnas por tarjeta. El número de aciertos de una columna uniforme sigue Binomial(14, 1/3); las carteras se simulan con reemplazo, aproximación cuya diferencia es despreciable a estos tamaños frente a 3^14 columnas posibles.

## Modelo frente a carteras aleatorias

| Presupuesto/tarjeta | ROI modelo | Premios modelo | Premio medio azar | Rango central 90% ROI azar | Fracción de carteras azar que iguala/supera el ROI modelo |
|---:|---:|---:|---:|---:|---:|
| 10 € | -77.5% | 136.31 € | 262.47 € | [-100.0%, -30.2%] | 18.6% |
| 100 € | -44.6% | 3428.42 € | 2062.91 € | [-94.0%, -20.5%] | 8.8% |
| 1000 € | -71.5% | 17636.74 € | 22908.17 € | [-86.6%, 13.2%] | 32.2% |

## Máximo de aciertos: predicción frente a resultado

Se simularon resultados de los 14 partidos desde las probabilidades congeladas Elo+forma/goles, conservando las carteras de mayor probabilidad conjunta. Cada tarjeta tiene 400 realizaciones predictivas; los intervalos de la media de 62 tarjetas se obtienen remuestreando esas distribuciones por tarjeta.

| Presupuesto/tarjeta | Máximo medio observado | Máximo medio esperado | Intervalo predictivo 90% de la media | P(media simulada ≤ observada) | 13+ observados | 13+ esperados |
|---:|---:|---:|---:|---:|---:|---:|
| 10 € | 8.02 | 8.13 | [7.77, 8.50] | 31.8% | 1/62 | 0.32/62 |
| 100 € | 9.13 | 9.29 | [8.95, 9.63] | 22.4% | 1/62 | 1.44/62 |
| 1000 € | 10.34 | 10.43 | [10.11, 10.76] | 32.7% | 4/62 | 5.76/62 |

## Favorito del mercado como benchmark

Se usaron las cuotas medias 1-X-2 de Football-Data, convertidas a probabilidades implícitas y normalizadas. La cobertura fue 868/868 partidos. Para no usar cuotas de partidos jugados tras el cierre de una tarjeta, se excluyeron las seis tarjetas con aplazados: comparación pareada en las otras 56 tarjetas. Se generó la misma cartera de columnas conjuntas, con el mismo coste, usando las probabilidades del mercado. Importante: el archivo no guarda la hora exacta de cada cuota media; por eso este benchmark no puede certificarse como estrictamente disponible al cierre de cada tarjeta y debe leerse como comparación orientativa, no como backtest temporal limpio.

| Presupuesto/tarjeta | Aciertos máximos mercado | Aciertos máximos modelo | ROI mercado | ROI modelo (mismas 56) | Diferencia neta modelo−mercado |
|---:|---:|---:|---:|---:|---:|
| 10 € | 8.29 | 7.95 | -72.1% | -75.0% | -16.12 € |
| 100 € | 9.43 | 9.07 | -71.0% | -39.0% | 1789.29 € |
| 1000 € | 10.61 | 10.29 | -60.1% | -70.0% | -5514.25 € |

## Límites y siguiente comparación

La línea aleatoria responde si las carteras del modelo superan a combinaciones uniformes, no si baten al público. El benchmark de mercado usa cuotas medias sin sello horario, por lo que puede incorporar movimiento de cuotas posterior al cierre de tarjeta. El modelo de máximo aciertos asume independencia entre partidos porque así están definidas sus probabilidades marginales.

Esto no optimiza el premio esperado: no hay una proyección fiable de cuántas columnas jugará el público en cada combinación. El Pleno al 15 sigue excluido. No se debe interpretar ninguna de estas simulaciones como recomendación de aumentar el gasto.

Semilla aleatoria fija: `20261019`. Resultados: `data/quiniela/baseline_azar_premios_2024_2026.csv`, `data/quiniela/calibracion_maximo_aciertos_2024_2026.csv` y `data/quiniela/benchmark_favoritos_mercado_2024_2026.csv`.
