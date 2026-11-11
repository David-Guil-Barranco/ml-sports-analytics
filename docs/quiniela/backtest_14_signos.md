# Backtest inicial de La Quiniela: primeros 14 signos

## Datos y método

- Fuente de resultados: `data/quiniela/historical_quiniela_master.csv`, filas 1–14 de cada tarjeta; se excluye Pleno al 15.
- **Alcance no certificado:** el master etiqueta `competition=UNKNOWN` en 15.344 de 15.484 filas 1–14; este backtest puede mezclar categorías y no representa un sistema validado solo para Primera/Segunda. Para ese alcance, consulta `evaluacion_modelo_sp1_sp2.md`; aún no hay tarjetas completas verificadas para medir el 13+.
- Evaluación walk-forward: temporadas 2021/22–2025/26. Para cada temporada, el clasificador se ajusta únicamente con tarjetas de temporadas anteriores.
- Señal por equipo: rating Elo iniciado en 1500 y actualizado al terminar cada tarjeta. Se predicen las 14 casillas antes de incorporar ningún resultado de esa misma tarjeta.
- Calibración 1-X-2: regresión logística multinomial propia, ajustada con diferencia Elo y su valor absoluto. No usa cuotas de cierre ni datos futuros.
- Sistema múltiple: por partido se selecciona 1, 2 o 3 signos, empezando por los de mayor probabilidad individual. Una búsqueda beam de 48 asignaciones por combinación de dobles/triples elige el mayor sistema completo que cabe en el presupuesto y aproxima dónde colocarlos para maximizar la probabilidad modelada de lograr 13+. Las columnas libres se añaden por su probabilidad marginal de 13+.
- La cobertura de 13+ calcula la unión de resultados que alguna columna acierta en al menos 13 partidos, bajo independencia; no es el beneficio esperado.

## Rendimiento probabilístico de una columna

| Temporada | Jornadas | Signos | Acierto | Log loss |
|---|---:|---:|---:|---:|
| 2021-2022 | 63 | 882 | 51.7% | 1.0051 |
| 2022-2023 | 70 | 980 | 49.0% | 1.0156 |
| 2023-2024 | 70 | 980 | 50.3% | 1.0092 |
| 2024-2025 | 76 | 1064 | 53.5% | 0.9841 |
| 2025-2026 | 74 | 1036 | 50.8% | 1.0061 |
| **Total** | **353** | **4942** | **51.1%** | **1.0037** |

Brier multiclase global: 0.5989 (menor es mejor).

Como referencia sin información de equipo, la frecuencia 1-X-2 de las temporadas anteriores consigue 45.2% de acierto, log loss 1.0663 y Brier 0.6444. El Elo mejora esas tres métricas en este backtest, aunque aún falta compararlo en las mismas casillas con las cuotas prepartido.

## Sistemas múltiples con presupuestos

| Presupuesto/jornada | Columnas jugadas | Sistema múltiple | Sencillas extra | Dobles (media) | Triples (media) | Coste total simulado | Máximo medio de aciertos | Jornadas con alguna columna de 10+ | P(modelo: alguna columna 13+) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 € | 13.0 | 12.0 | 1.0 | 2.00 | 1.00 | 3441.75 € | 8.52 | 103/353 | 0.92% |
| 100 € | 133.0 | 128.0 | 5.0 | 7.00 | 0.00 | 35211.75 € | 9.42 | 166/353 | 3.10% |
| 1000 € | 1333.0 | 1296.0 | 37.0 | 4.00 | 4.00 | 352911.75 € | 10.76 | 285/353 | 11.80% |

### Comprobación fuera de muestra de la probabilidad 13+

2025/26 se dejó fuera del ajuste. Comparamos la probabilidad media que asignó el sistema antes de cada tarjeta con la frecuencia observada:

| Presupuesto | Jornadas | P(13+) media estimada | Frecuencia observada |
|---:|---:|---:|---:|
| 10 € | 74 | 0.96% | 1/74 (1.35%) |
| 100 € | 74 | 3.23% | 2/74 (2.70%) |
| 1000 € | 74 | 12.18% | 9/74 (12.16%) |

## Probabilidad de 14 aciertos y estimación orientativa de premios

La probabilidad se mide por jornada: si alguna de las columnas del presupuesto logra 14 signos, cuenta como éxito. “13 o más” incluye jornadas con 14. Intervalo de confianza binomial de Wilson al 95%:

| Presupuesto/jornada | Jornadas con 14 (IC95%) | Jornadas con 13 o más | Coste total | Cobro bruto de referencia | Neto de referencia |
|---:|---:|---:|---:|---:|---:|
| 10 € | 0/353 (0.00%; IC95% 0.00%–1.08%) | 2/353 (0.57%) | 3441.75 € | 5684.43 € | +2242.68 € (+65.2%) |
| 100 € | 1/353 (0.28%; IC95% 0.05%–1.59%) | 5/353 (1.42%) | 35211.75 € | 35238.52 € | +26.77 € (+0.1%) |
| 1000 € | 8/353 (2.27%; IC95% 1.15%–4.41%) | 44/353 (12.46%) | 352911.75 € | 337078.06 € | -15833.69 € (-4.5%) |

Se encontraron importes para 10 jornadas de referencia (3 escrutinios oficiales de SELAE y 7 registros de archivo independiente); las medianas usadas para columnas de 10–13 aciertos son 10: 2.04 €, 11: 8.27 €, 12: 77.94 €, 13: 1328.99 €. Premios oficiales de 14 asociados a los aciertos del sistema de 1.000 €: 2021-2022, jornada 48: premio no localizado; 2022-2023, jornada 35: premio no localizado; 2023-2024, jornada 16: premio no localizado; 2023-2024, jornada 22: premio no localizado; 2023-2024, jornada 45: 1,199.65 €; 2024-2025, jornada 6: premio no localizado; 2024-2025, jornada 7: 2,028.21 €; 2025-2026, jornada 71: premio no localizado.

**Esto no es un ROI histórico observado.** Solo los premios de 14 localizados se asocian a sus jornadas concretas; los casos sin archivo se dejan sin valorar. Para los aciertos de 10–13 aplicamos medianas de una muestra pequeña y no aleatoria. No conocemos el premio real de cada columna acertada ni hay suficientes observaciones para validar rentabilidad. El signo neto sirve únicamente como escenario orientativo, no como evidencia de que el sistema vaya a ganar dinero consistentemente.

## Límites de esta simulación

La selección de dobles/triples aproxima la máxima probabilidad modelada de 13 o más aciertos en el sistema múltiple. Las sencillas complementarias se eligen por ganancia marginal exacta de probabilidad 13+ dentro de un grupo acotado de columnas probables. La cobertura final calcula exactamente la unión de resultados 14-signos que darían 13+ en alguna columna, bajo independencia entre partidos. La búsqueda del sistema múltiple y la del grupo candidato de sencillas son aproximadas; el cálculo de cobertura de la cartera resultante es exacto bajo ese supuesto. No es el retorno monetario ni el premio esperado, y no considera correlaciones entre partidos ni cómo otros jugadores eligen signos. El precio de 0,75 € por columna es provisional y debe comprobarse para cada temporada.

Archivos partido a partido: `data/quiniela/predicciones_walk_forward_14_signos.csv`.
Resultados por tarjeta y presupuesto: `data/quiniela/backtest_14_signos_2021-2026.csv`.
Muestra de premios y estimación orientativa: `data/quiniela/premios_muestra_referencia.csv` y `data/quiniela/rentabilidad_estimacion_referencia.csv`.
