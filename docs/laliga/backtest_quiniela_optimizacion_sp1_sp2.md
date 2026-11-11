# Optimización de la Quiniela con tarjetas sintéticas de Primera y Segunda

Se evaluaron 443 tarjetas cronológicas completas de 14 signos (10 SP1 + 4 SP2). La base histórica oficial de Quiniela no tiene tarjetas completas con 14 partidos verificables solo SP1/SP2: ninguna de 1.106 tarjetas revisadas alcanza cobertura completa y el máximo verificado es 9. Para medir 13/14 sin contaminarlo con partidos de otras competiciones, se forma cada tarjeta sintética con todos los 10 partidos de Primera y los 4 primeros partidos de Segunda por fecha/hora dentro de la misma ventana viernes–jueves.

Predicción estrictamente temporal: cada semana se congela el estado de todos los equipos antes del primer partido de la ventana, sin usar resultados tempranos de esa misma tarjeta. Los modelos se entrenan con temporadas anteriores; 2021/22–2025/26 se reserva como holdout y no se usa para elegir estrategias. No se usan cuotas. El test informa aciertos de tarjetas sintéticas, no premios ni ROI de SELAE.

Estrategias comparadas: (1) comprar sencillas de mayor probabilidad conjunta; (2) cartera que asigna dobles/triples para maximizar P(13+) y añade sencillas por su ganancia marginal exacta de cobertura en un conjunto candidato; (3) alternativa heurística que prioriza empates. La búsqueda de columnas complementarias es greedy y usa un conjunto candidato limitado; no enumera las 3^14 columnas posibles. Las tres estrategias consumen el máximo de columnas permitido por el presupuesto, a 0,75 € cada una.

Modelos: Elo+forma/goles (features reconstruidas al inicio de cada semana), Poisson independiente y Dixon-Coles (walk-forward por temporada, sin resultados de la temporada objetivo), y detector de empates reentrenado por temporada con pronósticos históricos OOS.

## Holdout 2021/22–2025/26

| Modelo | Estrategia | Presupuesto | Tarjetas | Máx. aciertos medio | Tarjetas 13+ | % 13+ (IC95%) | Tarjetas 14 | % 14 (IC95%) | Gasto simulado |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Detector de empates | Múltiple P13+ + extras greedy | 10 € | 119 | 8.25 | 0 | 0.00% (0.00%–3.13%) | 0 | 0.00% (0.00%–3.13%) | 1160.25 € |
| Detector de empates | Múltiple P13+ + extras greedy | 100 € | 119 | 9.18 | 1 | 0.84% (0.15%–4.61%) | 0 | 0.00% (0.00%–3.13%) | 11870.25 € |
| Detector de empates | Múltiple P13+ + extras greedy | 1000 € | 119 | 10.55 | 7 | 5.88% (2.88%–11.65%) | 1 | 0.84% (0.15%–4.61%) | 118970.25 € |
| Detector de empates | Dobles priorizan empate | 10 € | 119 | 8.23 | 0 | 0.00% (0.00%–3.13%) | 0 | 0.00% (0.00%–3.13%) | 1160.25 € |
| Detector de empates | Dobles priorizan empate | 100 € | 119 | 9.14 | 2 | 1.68% (0.46%–5.92%) | 0 | 0.00% (0.00%–3.13%) | 11870.25 € |
| Detector de empates | Dobles priorizan empate | 1000 € | 119 | 10.55 | 8 | 6.72% (3.45%–12.71%) | 0 | 0.00% (0.00%–3.13%) | 118970.25 € |
| Detector de empates | Sencillas por probabilidad conjunta | 10 € | 119 | 8.28 | 0 | 0.00% (0.00%–3.13%) | 0 | 0.00% (0.00%–3.13%) | 1160.25 € |
| Detector de empates | Sencillas por probabilidad conjunta | 100 € | 119 | 9.45 | 2 | 1.68% (0.46%–5.92%) | 0 | 0.00% (0.00%–3.13%) | 11870.25 € |
| Detector de empates | Sencillas por probabilidad conjunta | 1000 € | 119 | 10.59 | 8 | 6.72% (3.45%–12.71%) | 2 | 1.68% (0.46%–5.92%) | 118970.25 € |
| Dixon-Coles | Múltiple P13+ + extras greedy | 10 € | 119 | 8.42 | 0 | 0.00% (0.00%–3.13%) | 0 | 0.00% (0.00%–3.13%) | 1160.25 € |
| Dixon-Coles | Múltiple P13+ + extras greedy | 100 € | 119 | 9.44 | 3 | 2.52% (0.86%–7.15%) | 0 | 0.00% (0.00%–3.13%) | 11870.25 € |
| Dixon-Coles | Múltiple P13+ + extras greedy | 1000 € | 119 | 10.66 | 13 | 10.92% (6.50%–17.80%) | 0 | 0.00% (0.00%–3.13%) | 118970.25 € |
| Dixon-Coles | Dobles priorizan empate | 10 € | 119 | 8.31 | 0 | 0.00% (0.00%–3.13%) | 0 | 0.00% (0.00%–3.13%) | 1160.25 € |
| Dixon-Coles | Dobles priorizan empate | 100 € | 119 | 9.24 | 1 | 0.84% (0.15%–4.61%) | 0 | 0.00% (0.00%–3.13%) | 11870.25 € |
| Dixon-Coles | Dobles priorizan empate | 1000 € | 119 | 10.61 | 10 | 8.40% (4.63%–14.78%) | 0 | 0.00% (0.00%–3.13%) | 118970.25 € |
| Dixon-Coles | Sencillas por probabilidad conjunta | 10 € | 119 | 8.36 | 0 | 0.00% (0.00%–3.13%) | 0 | 0.00% (0.00%–3.13%) | 1160.25 € |
| Dixon-Coles | Sencillas por probabilidad conjunta | 100 € | 119 | 9.47 | 1 | 0.84% (0.15%–4.61%) | 0 | 0.00% (0.00%–3.13%) | 11870.25 € |
| Dixon-Coles | Sencillas por probabilidad conjunta | 1000 € | 119 | 10.68 | 14 | 11.76% (7.14%–18.78%) | 0 | 0.00% (0.00%–3.13%) | 118970.25 € |
| Elo + forma/goles | Múltiple P13+ + extras greedy | 10 € | 119 | 8.29 | 0 | 0.00% (0.00%–3.13%) | 0 | 0.00% (0.00%–3.13%) | 1160.25 € |
| Elo + forma/goles | Múltiple P13+ + extras greedy | 100 € | 119 | 9.34 | 3 | 2.52% (0.86%–7.15%) | 0 | 0.00% (0.00%–3.13%) | 11870.25 € |
| Elo + forma/goles | Múltiple P13+ + extras greedy | 1000 € | 119 | 10.61 | 10 | 8.40% (4.63%–14.78%) | 2 | 1.68% (0.46%–5.92%) | 118970.25 € |
| Elo + forma/goles | Dobles priorizan empate | 10 € | 119 | 8.24 | 1 | 0.84% (0.15%–4.61%) | 0 | 0.00% (0.00%–3.13%) | 1160.25 € |
| Elo + forma/goles | Dobles priorizan empate | 100 € | 119 | 9.14 | 3 | 2.52% (0.86%–7.15%) | 1 | 0.84% (0.15%–4.61%) | 11870.25 € |
| Elo + forma/goles | Dobles priorizan empate | 1000 € | 119 | 10.55 | 11 | 9.24% (5.24%–15.80%) | 2 | 1.68% (0.46%–5.92%) | 118970.25 € |
| Elo + forma/goles | Sencillas por probabilidad conjunta | 10 € | 119 | 8.26 | 0 | 0.00% (0.00%–3.13%) | 0 | 0.00% (0.00%–3.13%) | 1160.25 € |
| Elo + forma/goles | Sencillas por probabilidad conjunta | 100 € | 119 | 9.43 | 2 | 1.68% (0.46%–5.92%) | 0 | 0.00% (0.00%–3.13%) | 11870.25 € |
| Elo + forma/goles | Sencillas por probabilidad conjunta | 1000 € | 119 | 10.55 | 9 | 7.56% (4.03%–13.75%) | 2 | 1.68% (0.46%–5.92%) | 118970.25 € |
| Poisson independiente | Múltiple P13+ + extras greedy | 10 € | 119 | 8.39 | 0 | 0.00% (0.00%–3.13%) | 0 | 0.00% (0.00%–3.13%) | 1160.25 € |
| Poisson independiente | Múltiple P13+ + extras greedy | 100 € | 119 | 9.31 | 3 | 2.52% (0.86%–7.15%) | 0 | 0.00% (0.00%–3.13%) | 11870.25 € |
| Poisson independiente | Múltiple P13+ + extras greedy | 1000 € | 119 | 10.66 | 13 | 10.92% (6.50%–17.80%) | 0 | 0.00% (0.00%–3.13%) | 118970.25 € |
| Poisson independiente | Dobles priorizan empate | 10 € | 119 | 8.32 | 0 | 0.00% (0.00%–3.13%) | 0 | 0.00% (0.00%–3.13%) | 1160.25 € |
| Poisson independiente | Dobles priorizan empate | 100 € | 119 | 9.24 | 1 | 0.84% (0.15%–4.61%) | 0 | 0.00% (0.00%–3.13%) | 11870.25 € |
| Poisson independiente | Dobles priorizan empate | 1000 € | 119 | 10.61 | 9 | 7.56% (4.03%–13.75%) | 0 | 0.00% (0.00%–3.13%) | 118970.25 € |
| Poisson independiente | Sencillas por probabilidad conjunta | 10 € | 119 | 8.36 | 0 | 0.00% (0.00%–3.13%) | 0 | 0.00% (0.00%–3.13%) | 1160.25 € |
| Poisson independiente | Sencillas por probabilidad conjunta | 100 € | 119 | 9.44 | 1 | 0.84% (0.15%–4.61%) | 0 | 0.00% (0.00%–3.13%) | 11870.25 € |
| Poisson independiente | Sencillas por probabilidad conjunta | 1000 € | 119 | 10.57 | 12 | 10.08% (5.86%–16.80%) | 0 | 0.00% (0.00%–3.13%) | 118970.25 € |

## Total de temporadas fuera de muestra

| Modelo | Estrategia | Presupuesto | Tarjetas | Máx. aciertos medio | Tarjetas 13+ | % 13+ (IC95%) | Tarjetas 14 | % 14 (IC95%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Detector de empates | Múltiple P13+ + extras greedy | 10 € | 443 | 8.40 | 0 | 0.00% (0.00%–0.86%) | 0 | 0.00% (0.00%–0.86%) |
| Detector de empates | Múltiple P13+ + extras greedy | 100 € | 443 | 9.38 | 8 | 1.81% (0.92%–3.52%) | 1 | 0.23% (0.04%–1.27%) |
| Detector de empates | Múltiple P13+ + extras greedy | 1000 € | 443 | 10.68 | 47 | 10.61% (8.07%–13.82%) | 5 | 1.13% (0.48%–2.61%) |
| Detector de empates | Dobles priorizan empate | 10 € | 443 | 8.35 | 1 | 0.23% (0.04%–1.27%) | 0 | 0.00% (0.00%–0.86%) |
| Detector de empates | Dobles priorizan empate | 100 € | 443 | 9.30 | 9 | 2.03% (1.07%–3.82%) | 0 | 0.00% (0.00%–0.86%) |
| Detector de empates | Dobles priorizan empate | 1000 € | 443 | 10.70 | 42 | 9.48% (7.09%–12.57%) | 4 | 0.90% (0.35%–2.30%) |
| Detector de empates | Sencillas por probabilidad conjunta | 10 € | 443 | 8.36 | 0 | 0.00% (0.00%–0.86%) | 0 | 0.00% (0.00%–0.86%) |
| Detector de empates | Sencillas por probabilidad conjunta | 100 € | 443 | 9.48 | 8 | 1.81% (0.92%–3.52%) | 0 | 0.00% (0.00%–0.86%) |
| Detector de empates | Sencillas por probabilidad conjunta | 1000 € | 443 | 10.61 | 47 | 10.61% (8.07%–13.82%) | 6 | 1.35% (0.62%–2.92%) |
| Dixon-Coles | Múltiple P13+ + extras greedy | 10 € | 443 | 8.50 | 0 | 0.00% (0.00%–0.86%) | 0 | 0.00% (0.00%–0.86%) |
| Dixon-Coles | Múltiple P13+ + extras greedy | 100 € | 443 | 9.42 | 10 | 2.26% (1.23%–4.10%) | 0 | 0.00% (0.00%–0.86%) |
| Dixon-Coles | Múltiple P13+ + extras greedy | 1000 € | 443 | 10.75 | 46 | 10.38% (7.88%–13.57%) | 8 | 1.81% (0.92%–3.52%) |
| Dixon-Coles | Dobles priorizan empate | 10 € | 443 | 8.41 | 1 | 0.23% (0.04%–1.27%) | 0 | 0.00% (0.00%–0.86%) |
| Dixon-Coles | Dobles priorizan empate | 100 € | 443 | 9.39 | 7 | 1.58% (0.77%–3.23%) | 0 | 0.00% (0.00%–0.86%) |
| Dixon-Coles | Dobles priorizan empate | 1000 € | 443 | 10.75 | 53 | 11.96% (9.26%–15.32%) | 8 | 1.81% (0.92%–3.52%) |
| Dixon-Coles | Sencillas por probabilidad conjunta | 10 € | 443 | 8.37 | 0 | 0.00% (0.00%–0.86%) | 0 | 0.00% (0.00%–0.86%) |
| Dixon-Coles | Sencillas por probabilidad conjunta | 100 € | 443 | 9.47 | 12 | 2.71% (1.56%–4.67%) | 0 | 0.00% (0.00%–0.86%) |
| Dixon-Coles | Sencillas por probabilidad conjunta | 1000 € | 443 | 10.65 | 52 | 11.74% (9.06%–15.07%) | 8 | 1.81% (0.92%–3.52%) |
| Elo + forma/goles | Múltiple P13+ + extras greedy | 10 € | 443 | 8.41 | 0 | 0.00% (0.00%–0.86%) | 0 | 0.00% (0.00%–0.86%) |
| Elo + forma/goles | Múltiple P13+ + extras greedy | 100 € | 443 | 9.40 | 12 | 2.71% (1.56%–4.67%) | 0 | 0.00% (0.00%–0.86%) |
| Elo + forma/goles | Múltiple P13+ + extras greedy | 1000 € | 443 | 10.67 | 43 | 9.71% (7.29%–12.82%) | 6 | 1.35% (0.62%–2.92%) |
| Elo + forma/goles | Dobles priorizan empate | 10 € | 443 | 8.36 | 1 | 0.23% (0.04%–1.27%) | 0 | 0.00% (0.00%–0.86%) |
| Elo + forma/goles | Dobles priorizan empate | 100 € | 443 | 9.35 | 11 | 2.48% (1.39%–4.39%) | 2 | 0.45% (0.12%–1.63%) |
| Elo + forma/goles | Dobles priorizan empate | 1000 € | 443 | 10.71 | 45 | 10.16% (7.68%–13.32%) | 6 | 1.35% (0.62%–2.92%) |
| Elo + forma/goles | Sencillas por probabilidad conjunta | 10 € | 443 | 8.37 | 1 | 0.23% (0.04%–1.27%) | 0 | 0.00% (0.00%–0.86%) |
| Elo + forma/goles | Sencillas por probabilidad conjunta | 100 € | 443 | 9.47 | 9 | 2.03% (1.07%–3.82%) | 0 | 0.00% (0.00%–0.86%) |
| Elo + forma/goles | Sencillas por probabilidad conjunta | 1000 € | 443 | 10.61 | 50 | 11.29% (8.67%–14.57%) | 7 | 1.58% (0.77%–3.23%) |
| Poisson independiente | Múltiple P13+ + extras greedy | 10 € | 443 | 8.47 | 0 | 0.00% (0.00%–0.86%) | 0 | 0.00% (0.00%–0.86%) |
| Poisson independiente | Múltiple P13+ + extras greedy | 100 € | 443 | 9.38 | 7 | 1.58% (0.77%–3.23%) | 0 | 0.00% (0.00%–0.86%) |
| Poisson independiente | Múltiple P13+ + extras greedy | 1000 € | 443 | 10.74 | 46 | 10.38% (7.88%–13.57%) | 6 | 1.35% (0.62%–2.92%) |
| Poisson independiente | Dobles priorizan empate | 10 € | 443 | 8.42 | 1 | 0.23% (0.04%–1.27%) | 0 | 0.00% (0.00%–0.86%) |
| Poisson independiente | Dobles priorizan empate | 100 € | 443 | 9.39 | 7 | 1.58% (0.77%–3.23%) | 0 | 0.00% (0.00%–0.86%) |
| Poisson independiente | Dobles priorizan empate | 1000 € | 443 | 10.77 | 51 | 11.51% (8.87%–14.82%) | 8 | 1.81% (0.92%–3.52%) |
| Poisson independiente | Sencillas por probabilidad conjunta | 10 € | 443 | 8.37 | 0 | 0.00% (0.00%–0.86%) | 0 | 0.00% (0.00%–0.86%) |
| Poisson independiente | Sencillas por probabilidad conjunta | 100 € | 443 | 9.44 | 11 | 2.48% (1.39%–4.39%) | 0 | 0.00% (0.00%–0.86%) |
| Poisson independiente | Sencillas por probabilidad conjunta | 1000 € | 443 | 10.63 | 51 | 11.51% (8.87%–14.82%) | 6 | 1.35% (0.62%–2.92%) |

## Cómo interpretar el resultado

La comparación principal es el holdout (Holdout 2021/22–2025/26): si un selector gana en temporadas usadas para desarrollar pero no en este periodo, no lo consideramos mejora. Los intervalos de confianza son amplios porque 13+ y 14 son sucesos raros. Aunque el modelo estime mejor las probabilidades, 1.000 € solo aumenta la cobertura; no convierte una frecuencia baja en una garantía de premio.

No se calculan premios ni beneficio: estas tarjetas sintéticas no coinciden con las tarjetas oficiales de SELAE y los premios dependen del escrutinio real y de acertantes compartidos. Para estudiar rentabilidad hace falta enlazar premios a las tarjetas oficiales completas, pero el archivo actual no contiene 14 signos españoles verificables por tarjeta.

## Rendimiento anual de las estrategias elegidas en desarrollo

Para cada presupuesto se elige una combinación de modelo y estrategia usando solo el periodo de desarrollo; la fila se mantiene fija al mostrar temporadas posteriores.

### 10 €: Poisson independiente / Dobles priorizan empate

| Temporada | Tarjetas | Aciertos máximos medios | Tarjetas 13+ | % 13+ | Tarjetas 14 |
|---|---:|---:|---:|---:|---:|
| 09-10 | 28 | 8.29 | 0 | 0.00% | 0 |
| 10-11 | 32 | 9.16 | 1 | 3.12% | 0 |
| 11-12 | 24 | 8.38 | 0 | 0.00% | 0 |
| 12-13 | 32 | 8.34 | 0 | 0.00% | 0 |
| 13-14 | 30 | 7.90 | 0 | 0.00% | 0 |
| 14-15 | 30 | 8.83 | 0 | 0.00% | 0 |
| 15-16 | 29 | 8.48 | 0 | 0.00% | 0 |
| 16-17 | 25 | 8.80 | 0 | 0.00% | 0 |
| 17-18 | 27 | 8.74 | 0 | 0.00% | 0 |
| 18-19 | 29 | 8.28 | 0 | 0.00% | 0 |
| 19-20 | 21 | 8.33 | 0 | 0.00% | 0 |
| 20-21 | 17 | 7.41 | 0 | 0.00% | 0 |
| 21-22 | 23 | 8.65 | 0 | 0.00% | 0 |
| 22-23 | 24 | 8.83 | 0 | 0.00% | 0 |
| 23-24 | 24 | 8.25 | 0 | 0.00% | 0 |
| 24-25 | 21 | 7.76 | 0 | 0.00% | 0 |
| 25-26 | 27 | 8.07 | 0 | 0.00% | 0 |
### 100 €: Dixon-Coles / Sencillas por probabilidad conjunta

| Temporada | Tarjetas | Aciertos máximos medios | Tarjetas 13+ | % 13+ | Tarjetas 14 |
|---|---:|---:|---:|---:|---:|
| 09-10 | 28 | 9.29 | 0 | 0.00% | 0 |
| 10-11 | 32 | 10.31 | 1 | 3.12% | 0 |
| 11-12 | 24 | 9.58 | 2 | 8.33% | 0 |
| 12-13 | 32 | 9.44 | 2 | 6.25% | 0 |
| 13-14 | 30 | 9.20 | 1 | 3.33% | 0 |
| 14-15 | 30 | 9.60 | 1 | 3.33% | 0 |
| 15-16 | 29 | 9.31 | 2 | 6.90% | 0 |
| 16-17 | 25 | 9.72 | 1 | 4.00% | 0 |
| 17-18 | 27 | 9.78 | 1 | 3.70% | 0 |
| 18-19 | 29 | 9.07 | 0 | 0.00% | 0 |
| 19-20 | 21 | 9.48 | 0 | 0.00% | 0 |
| 20-21 | 17 | 8.35 | 0 | 0.00% | 0 |
| 21-22 | 23 | 9.83 | 0 | 0.00% | 0 |
| 22-23 | 24 | 9.71 | 0 | 0.00% | 0 |
| 23-24 | 24 | 9.42 | 0 | 0.00% | 0 |
| 24-25 | 21 | 8.95 | 0 | 0.00% | 0 |
| 25-26 | 27 | 9.41 | 1 | 3.70% | 0 |
### 1000 €: Dixon-Coles / Dobles priorizan empate

| Temporada | Tarjetas | Aciertos máximos medios | Tarjetas 13+ | % 13+ | Tarjetas 14 |
|---|---:|---:|---:|---:|---:|
| 09-10 | 28 | 10.82 | 2 | 7.14% | 0 |
| 10-11 | 32 | 11.12 | 6 | 18.75% | 1 |
| 11-12 | 24 | 10.88 | 4 | 16.67% | 1 |
| 12-13 | 32 | 10.62 | 4 | 12.50% | 1 |
| 13-14 | 30 | 10.67 | 2 | 6.67% | 1 |
| 14-15 | 30 | 11.07 | 7 | 23.33% | 1 |
| 15-16 | 29 | 10.86 | 5 | 17.24% | 2 |
| 16-17 | 25 | 11.12 | 3 | 12.00% | 1 |
| 17-18 | 27 | 10.85 | 2 | 7.41% | 0 |
| 18-19 | 29 | 10.69 | 4 | 13.79% | 0 |
| 19-20 | 21 | 10.57 | 2 | 9.52% | 0 |
| 20-21 | 17 | 10.00 | 2 | 11.76% | 0 |
| 21-22 | 23 | 10.83 | 2 | 8.70% | 0 |
| 22-23 | 24 | 10.96 | 4 | 16.67% | 0 |
| 23-24 | 24 | 10.62 | 2 | 8.33% | 0 |
| 24-25 | 21 | 10.48 | 1 | 4.76% | 0 |
| 25-26 | 27 | 10.19 | 1 | 3.70% | 0 |

## Resultados reales con probabilidad individual inferior al 20% (Holdout 2021/22–2025/26)

Para cada partido se cuenta como sorpresa que el signo real tuviera menos del 20% según el modelo. La columna esperada calcula, con esas probabilidades, cuántos signos de ese tipo deberían salir y la probabilidad Poisson-binomial de ver al menos dos en una tarjeta de 14. Es una aproximación que supone independencia entre partidos.

| Modelo | Tarjetas | Media real de signos <20% | Tarjetas con 2+ | Frecuencia observada | Frecuencia media que esperaba el modelo |
|---|---:|---:|---:|---:|---:|
| Detector de empates | 119 | 0.77 | 24 | 20.17% | 16.84% |
| Dixon-Coles | 119 | 0.66 | 14 | 11.76% | 14.72% |
| Elo + forma/goles | 119 | 0.74 | 23 | 19.33% | 17.02% |
| Poisson independiente | 119 | 0.67 | 14 | 11.76% | 14.65% |

No se calculan premios ni beneficio: estas tarjetas sintéticas no coinciden con las tarjetas oficiales de SELAE y los premios dependen del escrutinio real y de acertantes compartidos.

Detalle por tarjeta: `data\laliga\backtest_quiniela_optimizacion_sp1_sp2_tarjetas.csv`. Resumen: `data\laliga\backtest_quiniela_optimizacion_sp1_sp2_resumen.csv`. Serie por temporada: `data\laliga\backtest_quiniela_optimizacion_sp1_sp2_por_temporada.csv`.
