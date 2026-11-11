# Comparación de reglas de dobles para Quiniela

Se compararon 443 tarjetas sintéticas cronológicas con 10 partidos de Primera y los 4 primeros de Segunda dentro de cada ventana viernes–jueves. No son boletos oficiales de SELAE: se usan para mantener el universo deportivo que el modelo puede predecir.

Cada partido se pronostica walk-forward con modelos entrenados en temporadas anteriores; el estado de la semana se congela antes de empezar los encuentros de la tarjeta. Se comparan cuatro fuentes de probabilidades (Elo+forma, Poisson, Dixon–Coles y detector de empates), tres presupuestos (10/100/1000 €, 0,75 € por columna) y tres reglas:

1. Selector actual P13+: se toma la salida registrada del backtest anterior, incluida su asignación y sus columnas extra greedy. Es la referencia real ya evaluada.
2. Dobles top-2 por incertidumbre: conserva el número de simples/dobles/triples que cabe en el sistema actual, coloca triples donde el pronóstico es más incierto, dobles donde la segunda probabilidad es mayor, y marca los dos signos más probables. Sus columnas extra usan el mismo relleno de mayor probabilidad conjunta que la regla 3.
3. Regla X: misma asignación que la 2; en un doble, conserva el signo más probable e introduce X en lugar del segundo si P(X) queda a menos de 6% (diferencia absoluta) de ese segundo signo. El umbral se seleccionó solo en desarrollo (11 valores probados); no se ajustó mirando el holdout.

La métrica de jornada es el máximo de aciertos entre todas las columnas compradas. La probabilidad modelada de 13+ supone independencia entre partidos; el recuento final sí se hace contra los resultados reales. La línea base usa exactamente el selector y las extras greedy ya registrados; las nuevas reglas comparten un relleno de mayor probabilidad conjunta. Por tanto, el cambio no aísla al 100% la asignación de dobles: también cambia el método de escoger las columnas extra, y el resultado debe considerarse una primera comparación. Cobertura de empates cuenta si el sistema múltiple principal marcó X en ese partido; las sencillas añadidas no cambian esta métrica. No se calculan premios ni rentabilidad: estas tarjetas no son boletos SELAE verificados.

## Umbral elegido en desarrollo

| Diferencia mínima para introducir X | Tarjetas 13+ del sistema compacto | Tasa |
|---:|---:|---:|
| 0% | 158/3888 | 4.06% |
| 1% | 172/3888 | 4.42% |
| 2% | 166/3888 | 4.27% |
| 3% | 163/3888 | 4.19% |
| 4% | 162/3888 | 4.17% |
| 5% | 168/3888 | 4.32% |
| 6% | 178/3888 | 4.58% |
| 7% | 178/3888 | 4.58% |
| 8% | 172/3888 | 4.42% |
| 9% | 170/3888 | 4.37% |
| 10% | 171/3888 | 4.40% |

## Resumen agregado del holdout

Cada fila agrega los cuatro modelos sobre las mismas 119 tarjetas; son 476 ejecuciones modelo-tarjeta, no 476 jornadas independientes.

| Presupuesto | Regla | Aciertos máximos medio | 13+ (ejecuciones) | Tasa 13+ | 14 | Empates cubiertos |
|---:|---|---:|---:|---:|---:|---:|
| 10 € | Selector actual P13+ | 8.34 | 0/476 | 0.00% | 0 | 14.7% |
| 10 € | Dobles top-2 por incertidumbre | 8.33 | 0/476 | 0.00% | 0 | 16.3% |
| 10 € | X si queda a ≤6% del segundo signo | 8.28 | 0/476 | 0.00% | 0 | 21.8% |
| 100 € | Selector actual P13+ | 9.32 | 10/476 | 2.10% | 0 | 32.2% |
| 100 € | Dobles top-2 por incertidumbre | 9.21 | 8/476 | 1.68% | 0 | 32.5% |
| 100 € | X si queda a ≤6% del segundo signo | 9.22 | 4/476 | 0.84% | 2 | 52.6% |
| 1000 € | Selector actual P13+ | 10.62 | 43/476 | 9.03% | 3 | 56.9% |
| 1000 € | Dobles top-2 por incertidumbre | 10.57 | 37/476 | 7.77% | 1 | 57.7% |
| 1000 € | X si queda a ≤6% del segundo signo | 10.64 | 44/476 | 9.24% | 4 | 64.2% |

A 1000 €, la regla X logró 44/476 ejecuciones con 13+ (9,24%) frente a 43/476 (9,03%) del selector vigente: una sola ejecución neta adicional, diferencia demasiado pequeña para hablar de mejora fiable. Cubrió más empates (64,2% frente a 56,9%). A 100 €, bajó de 10/476 a 4/476 aunque cubrió más X. Dar más cobertura al empate sí funciona mecánicamente, pero no se traduce de forma estable en más 13+.

La comparación emparejada de 13+ a 1000 € encontró 11 tarjeta-modelo donde la regla X mejoró, 10 donde empeoró y 455 empates respecto al selector actual. Por modelo: Dixon–Coles y Poisson quedaron igual (13/119 cada uno); el detector subió de 7 a 9 y Elo+forma bajó de 10 a 9. La ventaja agregada no se replica consistentemente en los cuatro modelos.

## Holdout 2021/22–2025/26

| Modelo | Regla | Presupuesto | Tarjetas | Aciertos máx. medio | Tarjetas 13+ | Tasa 13+ | Tarjetas 14 | Empates cubiertos |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Detector de empates | Dobles top-2 por incertidumbre | 10 € | 119 | 8.24 | 0 | 0.00% | 0 | 20.3% |
| Detector de empates | Selector actual P13+ | 10 € | 119 | 8.25 | 0 | 0.00% | 0 | 19.2% |
| Detector de empates | X si queda a ≤6% del segundo signo | 10 € | 119 | 8.20 | 0 | 0.00% | 0 | 23.3% |
| Detector de empates | Dobles top-2 por incertidumbre | 100 € | 119 | 9.07 | 2 | 1.68% | 0 | 40.9% |
| Detector de empates | Selector actual P13+ | 100 € | 119 | 9.18 | 1 | 0.84% | 0 | 39.7% |
| Detector de empates | X si queda a ≤6% del segundo signo | 100 € | 119 | 9.13 | 1 | 0.84% | 1 | 55.3% |
| Detector de empates | Dobles top-2 por incertidumbre | 1000 € | 119 | 10.53 | 8 | 6.72% | 1 | 59.4% |
| Detector de empates | Selector actual P13+ | 1000 € | 119 | 10.55 | 7 | 5.88% | 1 | 60.0% |
| Detector de empates | X si queda a ≤6% del segundo signo | 1000 € | 119 | 10.61 | 9 | 7.56% | 2 | 64.2% |
| Dixon-Coles | Dobles top-2 por incertidumbre | 10 € | 119 | 8.36 | 0 | 0.00% | 0 | 13.7% |
| Dixon-Coles | Selector actual P13+ | 10 € | 119 | 8.42 | 0 | 0.00% | 0 | 12.1% |
| Dixon-Coles | X si queda a ≤6% del segundo signo | 10 € | 119 | 8.31 | 0 | 0.00% | 0 | 20.8% |
| Dixon-Coles | Dobles top-2 por incertidumbre | 100 € | 119 | 9.31 | 2 | 1.68% | 0 | 30.4% |
| Dixon-Coles | Selector actual P13+ | 100 € | 119 | 9.44 | 3 | 2.52% | 0 | 29.9% |
| Dixon-Coles | X si queda a ≤6% del segundo signo | 100 € | 119 | 9.19 | 1 | 0.84% | 0 | 51.1% |
| Dixon-Coles | Dobles top-2 por incertidumbre | 1000 € | 119 | 10.61 | 10 | 8.40% | 0 | 57.8% |
| Dixon-Coles | Selector actual P13+ | 1000 € | 119 | 10.66 | 13 | 10.92% | 0 | 56.2% |
| Dixon-Coles | X si queda a ≤6% del segundo signo | 1000 € | 119 | 10.64 | 13 | 10.92% | 0 | 63.0% |
| Elo + forma/goles | Dobles top-2 por incertidumbre | 10 € | 119 | 8.33 | 0 | 0.00% | 0 | 19.9% |
| Elo + forma/goles | Selector actual P13+ | 10 € | 119 | 8.29 | 0 | 0.00% | 0 | 16.7% |
| Elo + forma/goles | X si queda a ≤6% del segundo signo | 10 € | 119 | 8.28 | 0 | 0.00% | 0 | 23.7% |
| Elo + forma/goles | Dobles top-2 por incertidumbre | 100 € | 119 | 9.17 | 1 | 0.84% | 0 | 33.8% |
| Elo + forma/goles | Selector actual P13+ | 100 € | 119 | 9.34 | 3 | 2.52% | 0 | 35.2% |
| Elo + forma/goles | X si queda a ≤6% del segundo signo | 100 € | 119 | 9.26 | 1 | 0.84% | 1 | 54.1% |
| Elo + forma/goles | Dobles top-2 por incertidumbre | 1000 € | 119 | 10.52 | 9 | 7.56% | 0 | 57.1% |
| Elo + forma/goles | Selector actual P13+ | 1000 € | 119 | 10.61 | 10 | 8.40% | 2 | 57.8% |
| Elo + forma/goles | X si queda a ≤6% del segundo signo | 1000 € | 119 | 10.58 | 9 | 7.56% | 2 | 64.8% |
| Poisson independiente | Dobles top-2 por incertidumbre | 10 € | 119 | 8.39 | 0 | 0.00% | 0 | 11.4% |
| Poisson independiente | Selector actual P13+ | 10 € | 119 | 8.39 | 0 | 0.00% | 0 | 10.7% |
| Poisson independiente | X si queda a ≤6% del segundo signo | 10 € | 119 | 8.32 | 0 | 0.00% | 0 | 19.4% |
| Poisson independiente | Dobles top-2 por incertidumbre | 100 € | 119 | 9.29 | 3 | 2.52% | 0 | 24.9% |
| Poisson independiente | Selector actual P13+ | 100 € | 119 | 9.31 | 3 | 2.52% | 0 | 24.0% |
| Poisson independiente | X si queda a ≤6% del segundo signo | 100 € | 119 | 9.31 | 1 | 0.84% | 0 | 49.8% |
| Poisson independiente | Dobles top-2 por incertidumbre | 1000 € | 119 | 10.64 | 10 | 8.40% | 0 | 56.6% |
| Poisson independiente | Selector actual P13+ | 1000 € | 119 | 10.66 | 13 | 10.92% | 0 | 53.7% |
| Poisson independiente | X si queda a ≤6% del segundo signo | 1000 € | 119 | 10.73 | 13 | 10.92% | 0 | 64.6% |

## Desarrollo hasta 2020/21

| Modelo | Regla | Presupuesto | Tarjetas | Aciertos máx. medio | Tarjetas 13+ | Tasa 13+ | Tarjetas 14 | Empates cubiertos |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Detector de empates | Dobles top-2 por incertidumbre | 10 € | 324 | 8.40 | 0 | 0.00% | 0 | 19.5% |
| Detector de empates | Selector actual P13+ | 10 € | 324 | 8.46 | 0 | 0.00% | 0 | 19.1% |
| Detector de empates | X si queda a ≤6% del segundo signo | 10 € | 324 | 8.40 | 0 | 0.00% | 0 | 22.6% |
| Detector de empates | Dobles top-2 por incertidumbre | 100 € | 324 | 9.39 | 5 | 1.54% | 1 | 36.2% |
| Detector de empates | Selector actual P13+ | 100 € | 324 | 9.45 | 7 | 2.16% | 1 | 35.1% |
| Detector de empates | X si queda a ≤6% del segundo signo | 100 € | 324 | 9.42 | 6 | 1.85% | 0 | 52.2% |
| Detector de empates | Dobles top-2 por incertidumbre | 1000 € | 324 | 10.66 | 34 | 10.49% | 5 | 55.8% |
| Detector de empates | Selector actual P13+ | 1000 € | 324 | 10.73 | 40 | 12.35% | 4 | 55.0% |
| Detector de empates | X si queda a ≤6% del segundo signo | 1000 € | 324 | 10.75 | 38 | 11.73% | 3 | 63.1% |
| Dixon-Coles | Dobles top-2 por incertidumbre | 10 € | 324 | 8.45 | 1 | 0.31% | 0 | 12.6% |
| Dixon-Coles | Selector actual P13+ | 10 € | 324 | 8.53 | 0 | 0.00% | 0 | 13.1% |
| Dixon-Coles | X si queda a ≤6% del segundo signo | 10 € | 324 | 8.46 | 2 | 0.62% | 0 | 17.8% |
| Dixon-Coles | Dobles top-2 por incertidumbre | 100 € | 324 | 9.37 | 4 | 1.23% | 0 | 25.2% |
| Dixon-Coles | Selector actual P13+ | 100 € | 324 | 9.42 | 7 | 2.16% | 0 | 24.1% |
| Dixon-Coles | X si queda a ≤6% del segundo signo | 100 € | 324 | 9.42 | 6 | 1.85% | 0 | 47.1% |
| Dixon-Coles | Dobles top-2 por incertidumbre | 1000 € | 324 | 10.72 | 35 | 10.80% | 8 | 54.2% |
| Dixon-Coles | Selector actual P13+ | 1000 € | 324 | 10.78 | 33 | 10.19% | 8 | 53.0% |
| Dixon-Coles | X si queda a ≤6% del segundo signo | 1000 € | 324 | 10.77 | 41 | 12.65% | 9 | 62.6% |
| Elo + forma/goles | Dobles top-2 por incertidumbre | 10 € | 324 | 8.43 | 0 | 0.00% | 0 | 18.4% |
| Elo + forma/goles | Selector actual P13+ | 10 € | 324 | 8.45 | 0 | 0.00% | 0 | 17.8% |
| Elo + forma/goles | X si queda a ≤6% del segundo signo | 10 € | 324 | 8.41 | 0 | 0.00% | 0 | 21.8% |
| Elo + forma/goles | Dobles top-2 por incertidumbre | 100 € | 324 | 9.41 | 10 | 3.09% | 1 | 33.8% |
| Elo + forma/goles | Selector actual P13+ | 100 € | 324 | 9.43 | 9 | 2.78% | 0 | 33.6% |
| Elo + forma/goles | X si queda a ≤6% del segundo signo | 100 € | 324 | 9.40 | 8 | 2.47% | 1 | 51.0% |
| Elo + forma/goles | Dobles top-2 por incertidumbre | 1000 € | 324 | 10.69 | 34 | 10.49% | 4 | 54.8% |
| Elo + forma/goles | Selector actual P13+ | 1000 € | 324 | 10.69 | 33 | 10.19% | 4 | 55.3% |
| Elo + forma/goles | X si queda a ≤6% del segundo signo | 1000 € | 324 | 10.73 | 34 | 10.49% | 4 | 62.4% |
| Poisson independiente | Dobles top-2 por incertidumbre | 10 € | 324 | 8.44 | 1 | 0.31% | 0 | 9.4% |
| Poisson independiente | Selector actual P13+ | 10 € | 324 | 8.50 | 0 | 0.00% | 0 | 10.7% |
| Poisson independiente | X si queda a ≤6% del segundo signo | 10 € | 324 | 8.47 | 2 | 0.62% | 0 | 15.5% |
| Poisson independiente | Dobles top-2 por incertidumbre | 100 € | 324 | 9.37 | 5 | 1.54% | 0 | 17.8% |
| Poisson independiente | Selector actual P13+ | 100 € | 324 | 9.40 | 4 | 1.23% | 0 | 17.5% |
| Poisson independiente | X si queda a ≤6% del segundo signo | 100 € | 324 | 9.42 | 4 | 1.23% | 0 | 42.8% |
| Poisson independiente | Dobles top-2 por incertidumbre | 1000 € | 324 | 10.77 | 34 | 10.49% | 8 | 50.9% |
| Poisson independiente | Selector actual P13+ | 1000 € | 324 | 10.76 | 33 | 10.19% | 6 | 47.2% |
| Poisson independiente | X si queda a ≤6% del segundo signo | 1000 € | 324 | 10.79 | 40 | 12.35% | 9 | 62.3% |

## Total

| Modelo | Regla | Presupuesto | Tarjetas | Aciertos máx. medio | Tarjetas 13+ | Tasa 13+ | Tarjetas 14 | Empates cubiertos |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Detector de empates | Dobles top-2 por incertidumbre | 10 € | 324 | 8.40 | 0 | 0.00% | 0 | 19.5% |
| Detector de empates | Dobles top-2 por incertidumbre | 10 € | 119 | 8.24 | 0 | 0.00% | 0 | 20.3% |
| Detector de empates | Selector actual P13+ | 10 € | 324 | 8.46 | 0 | 0.00% | 0 | 19.1% |
| Detector de empates | Selector actual P13+ | 10 € | 119 | 8.25 | 0 | 0.00% | 0 | 19.2% |
| Detector de empates | X si queda a ≤6% del segundo signo | 10 € | 324 | 8.40 | 0 | 0.00% | 0 | 22.6% |
| Detector de empates | X si queda a ≤6% del segundo signo | 10 € | 119 | 8.20 | 0 | 0.00% | 0 | 23.3% |
| Detector de empates | Dobles top-2 por incertidumbre | 100 € | 324 | 9.39 | 5 | 1.54% | 1 | 36.2% |
| Detector de empates | Dobles top-2 por incertidumbre | 100 € | 119 | 9.07 | 2 | 1.68% | 0 | 40.9% |
| Detector de empates | Selector actual P13+ | 100 € | 324 | 9.45 | 7 | 2.16% | 1 | 35.1% |
| Detector de empates | Selector actual P13+ | 100 € | 119 | 9.18 | 1 | 0.84% | 0 | 39.7% |
| Detector de empates | X si queda a ≤6% del segundo signo | 100 € | 324 | 9.42 | 6 | 1.85% | 0 | 52.2% |
| Detector de empates | X si queda a ≤6% del segundo signo | 100 € | 119 | 9.13 | 1 | 0.84% | 1 | 55.3% |
| Detector de empates | Dobles top-2 por incertidumbre | 1000 € | 324 | 10.66 | 34 | 10.49% | 5 | 55.8% |
| Detector de empates | Dobles top-2 por incertidumbre | 1000 € | 119 | 10.53 | 8 | 6.72% | 1 | 59.4% |
| Detector de empates | Selector actual P13+ | 1000 € | 324 | 10.73 | 40 | 12.35% | 4 | 55.0% |
| Detector de empates | Selector actual P13+ | 1000 € | 119 | 10.55 | 7 | 5.88% | 1 | 60.0% |
| Detector de empates | X si queda a ≤6% del segundo signo | 1000 € | 324 | 10.75 | 38 | 11.73% | 3 | 63.1% |
| Detector de empates | X si queda a ≤6% del segundo signo | 1000 € | 119 | 10.61 | 9 | 7.56% | 2 | 64.2% |
| Dixon-Coles | Dobles top-2 por incertidumbre | 10 € | 324 | 8.45 | 1 | 0.31% | 0 | 12.6% |
| Dixon-Coles | Dobles top-2 por incertidumbre | 10 € | 119 | 8.36 | 0 | 0.00% | 0 | 13.7% |
| Dixon-Coles | Selector actual P13+ | 10 € | 324 | 8.53 | 0 | 0.00% | 0 | 13.1% |
| Dixon-Coles | Selector actual P13+ | 10 € | 119 | 8.42 | 0 | 0.00% | 0 | 12.1% |
| Dixon-Coles | X si queda a ≤6% del segundo signo | 10 € | 324 | 8.46 | 2 | 0.62% | 0 | 17.8% |
| Dixon-Coles | X si queda a ≤6% del segundo signo | 10 € | 119 | 8.31 | 0 | 0.00% | 0 | 20.8% |
| Dixon-Coles | Dobles top-2 por incertidumbre | 100 € | 324 | 9.37 | 4 | 1.23% | 0 | 25.2% |
| Dixon-Coles | Dobles top-2 por incertidumbre | 100 € | 119 | 9.31 | 2 | 1.68% | 0 | 30.4% |
| Dixon-Coles | Selector actual P13+ | 100 € | 324 | 9.42 | 7 | 2.16% | 0 | 24.1% |
| Dixon-Coles | Selector actual P13+ | 100 € | 119 | 9.44 | 3 | 2.52% | 0 | 29.9% |
| Dixon-Coles | X si queda a ≤6% del segundo signo | 100 € | 324 | 9.42 | 6 | 1.85% | 0 | 47.1% |
| Dixon-Coles | X si queda a ≤6% del segundo signo | 100 € | 119 | 9.19 | 1 | 0.84% | 0 | 51.1% |
| Dixon-Coles | Dobles top-2 por incertidumbre | 1000 € | 324 | 10.72 | 35 | 10.80% | 8 | 54.2% |
| Dixon-Coles | Dobles top-2 por incertidumbre | 1000 € | 119 | 10.61 | 10 | 8.40% | 0 | 57.8% |
| Dixon-Coles | Selector actual P13+ | 1000 € | 324 | 10.78 | 33 | 10.19% | 8 | 53.0% |
| Dixon-Coles | Selector actual P13+ | 1000 € | 119 | 10.66 | 13 | 10.92% | 0 | 56.2% |
| Dixon-Coles | X si queda a ≤6% del segundo signo | 1000 € | 324 | 10.77 | 41 | 12.65% | 9 | 62.6% |
| Dixon-Coles | X si queda a ≤6% del segundo signo | 1000 € | 119 | 10.64 | 13 | 10.92% | 0 | 63.0% |
| Elo + forma/goles | Dobles top-2 por incertidumbre | 10 € | 324 | 8.43 | 0 | 0.00% | 0 | 18.4% |
| Elo + forma/goles | Dobles top-2 por incertidumbre | 10 € | 119 | 8.33 | 0 | 0.00% | 0 | 19.9% |
| Elo + forma/goles | Selector actual P13+ | 10 € | 324 | 8.45 | 0 | 0.00% | 0 | 17.8% |
| Elo + forma/goles | Selector actual P13+ | 10 € | 119 | 8.29 | 0 | 0.00% | 0 | 16.7% |
| Elo + forma/goles | X si queda a ≤6% del segundo signo | 10 € | 324 | 8.41 | 0 | 0.00% | 0 | 21.8% |
| Elo + forma/goles | X si queda a ≤6% del segundo signo | 10 € | 119 | 8.28 | 0 | 0.00% | 0 | 23.7% |
| Elo + forma/goles | Dobles top-2 por incertidumbre | 100 € | 324 | 9.41 | 10 | 3.09% | 1 | 33.8% |
| Elo + forma/goles | Dobles top-2 por incertidumbre | 100 € | 119 | 9.17 | 1 | 0.84% | 0 | 33.8% |
| Elo + forma/goles | Selector actual P13+ | 100 € | 324 | 9.43 | 9 | 2.78% | 0 | 33.6% |
| Elo + forma/goles | Selector actual P13+ | 100 € | 119 | 9.34 | 3 | 2.52% | 0 | 35.2% |
| Elo + forma/goles | X si queda a ≤6% del segundo signo | 100 € | 324 | 9.40 | 8 | 2.47% | 1 | 51.0% |
| Elo + forma/goles | X si queda a ≤6% del segundo signo | 100 € | 119 | 9.26 | 1 | 0.84% | 1 | 54.1% |
| Elo + forma/goles | Dobles top-2 por incertidumbre | 1000 € | 324 | 10.69 | 34 | 10.49% | 4 | 54.8% |
| Elo + forma/goles | Dobles top-2 por incertidumbre | 1000 € | 119 | 10.52 | 9 | 7.56% | 0 | 57.1% |
| Elo + forma/goles | Selector actual P13+ | 1000 € | 324 | 10.69 | 33 | 10.19% | 4 | 55.3% |
| Elo + forma/goles | Selector actual P13+ | 1000 € | 119 | 10.61 | 10 | 8.40% | 2 | 57.8% |
| Elo + forma/goles | X si queda a ≤6% del segundo signo | 1000 € | 324 | 10.73 | 34 | 10.49% | 4 | 62.4% |
| Elo + forma/goles | X si queda a ≤6% del segundo signo | 1000 € | 119 | 10.58 | 9 | 7.56% | 2 | 64.8% |
| Poisson independiente | Dobles top-2 por incertidumbre | 10 € | 324 | 8.44 | 1 | 0.31% | 0 | 9.4% |
| Poisson independiente | Dobles top-2 por incertidumbre | 10 € | 119 | 8.39 | 0 | 0.00% | 0 | 11.4% |
| Poisson independiente | Selector actual P13+ | 10 € | 324 | 8.50 | 0 | 0.00% | 0 | 10.7% |
| Poisson independiente | Selector actual P13+ | 10 € | 119 | 8.39 | 0 | 0.00% | 0 | 10.7% |
| Poisson independiente | X si queda a ≤6% del segundo signo | 10 € | 324 | 8.47 | 2 | 0.62% | 0 | 15.5% |
| Poisson independiente | X si queda a ≤6% del segundo signo | 10 € | 119 | 8.32 | 0 | 0.00% | 0 | 19.4% |
| Poisson independiente | Dobles top-2 por incertidumbre | 100 € | 324 | 9.37 | 5 | 1.54% | 0 | 17.8% |
| Poisson independiente | Dobles top-2 por incertidumbre | 100 € | 119 | 9.29 | 3 | 2.52% | 0 | 24.9% |
| Poisson independiente | Selector actual P13+ | 100 € | 324 | 9.40 | 4 | 1.23% | 0 | 17.5% |
| Poisson independiente | Selector actual P13+ | 100 € | 119 | 9.31 | 3 | 2.52% | 0 | 24.0% |
| Poisson independiente | X si queda a ≤6% del segundo signo | 100 € | 324 | 9.42 | 4 | 1.23% | 0 | 42.8% |
| Poisson independiente | X si queda a ≤6% del segundo signo | 100 € | 119 | 9.31 | 1 | 0.84% | 0 | 49.8% |
| Poisson independiente | Dobles top-2 por incertidumbre | 1000 € | 324 | 10.77 | 34 | 10.49% | 8 | 50.9% |
| Poisson independiente | Dobles top-2 por incertidumbre | 1000 € | 119 | 10.64 | 10 | 8.40% | 0 | 56.6% |
| Poisson independiente | Selector actual P13+ | 1000 € | 324 | 10.76 | 33 | 10.19% | 6 | 47.2% |
| Poisson independiente | Selector actual P13+ | 1000 € | 119 | 10.66 | 13 | 10.92% | 0 | 53.7% |
| Poisson independiente | X si queda a ≤6% del segundo signo | 1000 € | 324 | 10.79 | 40 | 12.35% | 9 | 62.3% |
| Poisson independiente | X si queda a ≤6% del segundo signo | 1000 € | 119 | 10.73 | 13 | 10.92% | 0 | 64.6% |

## Lectura y límites

La comparación principal es el holdout 2021/22–2025/26. La regla 3 se beneficia del umbral si su mejora se mantiene ahí; una mejora solo en desarrollo sería sobreajuste. La regla 2 y la actual pueden coincidir en muchos partidos porque ambas usan top-2 en cada doble; la diferencia principal es dónde asignan los dobles y triples. La búsqueda de extras es heurística y limitada a columnas candidatas, por lo que tampoco es una optimización matemática global.

Datos por tarjeta: `data\laliga\backtest_reglas_dobles_empate_tarjetas.csv`. Resumen: `data\laliga\backtest_reglas_dobles_empate_resumen.csv`. Curva de umbral: `data\laliga\backtest_reglas_dobles_empate_umbral.csv`.
