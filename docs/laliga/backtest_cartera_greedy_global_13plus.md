# Cartera greedy para maximizar 13+

Evaluación temporal sobre 119 tarjetas sintéticas de 14 partidos del holdout 2021/22–2025/26. El modelo Dixon-Coles se mantiene fijo porque fue el seleccionado con temporadas anteriores para el presupuesto de 1.000 €. Se comparan columnas sencillas de mayor probabilidad conjunta con una cartera greedy que maximiza masa de probabilidad de resultados cubiertos a 13 o 14 signos.

Cada columna cubre su resultado exacto y los 28 vectores que difieren en un signo. La búsqueda escoge iterativamente la columna que más probabilidad nueva añade, entre las 2,000 columnas candidatas de mayor probabilidad conjunta. La ganancia marginal de P(13+) se calcula exactamente bajo independencia entre partidos; la solución es greedy y está restringida al conjunto candidato, así que no es el óptimo matemático sobre las 3^14 columnas.

## Resultados holdout

| Estrategia | Presupuesto | Tarjetas | Máx. aciertos medio | Tarjetas 13+ | % 13+ (IC95%) | Tarjetas 14 | P(13+) media estimada | Gasto total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Greedy global P(13+) | 10 € | 119 | 8.58 | 0 | 0.00% (0.00%–3.13%) | 0 | 0.52% | 1160.25 € |
| Greedy global P(13+) | 100 € | 119 | 9.97 | 1 | 0.84% (0.15%–4.61%) | 0 | 2.92% | 11870.25 € |
| Greedy global P(13+) | 1000 € | 119 | 10.87 | 15 | 12.61% (7.79%–19.76%) | 0 | 10.87% | 118970.25 € |
| Sencillas por probabilidad conjunta | 10 € | 119 | 8.36 | 0 | 0.00% (0.00%–3.13%) | 0 | 0.49% | 1160.25 € |
| Sencillas por probabilidad conjunta | 100 € | 119 | 9.47 | 1 | 0.84% (0.15%–4.61%) | 0 | 2.41% | 11870.25 € |
| Sencillas por probabilidad conjunta | 1000 € | 119 | 10.68 | 14 | 11.76% (7.14%–18.78%) | 0 | 9.78% | 118970.25 € |

## Dos o más signos reales con probabilidad inferior al 20%

| Modelo | Tarjetas | Media de signos <20% | Tarjetas con 2+ | Frecuencia observada | Frecuencia esperada por el modelo |
|---|---:|---:|---:|---:|---:|
| Detector de empates | 119 | 0.77 | 24 | 20.17% | 16.84% |
| Dixon-Coles | 119 | 0.66 | 14 | 11.76% | 14.72% |
| Elo + forma/goles | 119 | 0.74 | 23 | 19.33% | 17.02% |
| Poisson independiente | 119 | 0.67 | 14 | 11.76% | 14.65% |

Las frecuencias no muestran por sí solas una jornada imposible: dos o más resultados inferiores al 20% ocurren en varias tarjetas y el modelo espera una proporción parecida. La incertidumbre sigue siendo considerable con 119 tarjetas.

Detalle reproducible por tarjeta y presupuesto: `data\laliga\backtest_cartera_greedy_global_13plus_holdout.csv`.
