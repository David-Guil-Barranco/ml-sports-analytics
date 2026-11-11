# Backtest de dobles priorizados para empates

Se comparan dos estrategias sobre 1,020 bloques no solapados de 14 partidos consecutivos de Primera/Segunda, con predicciones walk-forward disponibles antes de cada partido. No son tarjetas oficiales: el archivo de Quiniela no permite verificar 14 partidos SP1/SP2 completos por jornada. Los resultados deben leerse como prueba de asignación de cobertura en bloques de 14 partidos de liga.

Estrategia base: asignador existente que maximiza la probabilidad modelada de 13+ al elegir simples/dobles/triples. Estrategia X: conserva el número de dobles y triples que ese asignador permite para el presupuesto; fija los triples en los partidos con mayor incertidumbre, coloca los dobles restantes en los partidos con mayor P(X) del detector, y cada doble cubre X junto con el signo más probable entre 1 y 2. El coste usa 0,75 € por columna. Se comparan las columnas del sistema múltiple, sin añadir sencillas extra.

Se mide cuántos empates reales están cubiertos (el sistema marcó X en ese partido), aciertos máximos de la cartera, frecuencia de 13+ y coste. Estas cifras no son rentabilidad ni predicción de premios.

## Resultados agregados

| Presupuesto por bloque | Estrategia | Coste medio | Aciertos máximos medios | Empates reales cubiertos (total) | % de empates cubiertos | Bloques con 13+ |
|---:|---|---:|---:|---:|---:|---:|
| 10 € | Dobles/triples optimizados para 13+ | 9.00 € | 8.07 | 746 | 19.07% | 7/1020 |
| 10 € | Dobles dirigidos a los partidos con mayor P(X) | 9.00 € | 8.08 | 963 | 24.62% | 9/1020 |
| 100 € | Dobles/triples optimizados para 13+ | 96.00 € | 8.95 | 1501 | 38.37% | 19/1020 |
| 100 € | Dobles dirigidos a los partidos con mayor P(X) | 96.00 € | 8.96 | 2179 | 55.70% | 25/1020 |
| 1000 € | Dobles/triples optimizados para 13+ | 972.00 € | 10.42 | 2232 | 57.06% | 73/1020 |
| 1000 € | Dobles dirigidos a los partidos con mayor P(X) | 972.00 € | 10.43 | 2464 | 62.99% | 78/1020 |

## Interpretación

El backtest pregunta si gastar dobles en partidos con mayor P(X) cubre más empates reales. Es una prueba de selección retrospectiva, no prueba una mejora del premio: cubrir empates puede desplazar dobles que mejoraban la opción de 13+, y no se modelan premios, reparto con otros acertantes, Pleno al 15 ni jornadas oficiales completas.

Tarjetas sintéticas: `data\laliga\backtest_dobles_empate_tarjetas.csv`. Asignación partido a partido (presupuesto 100 €): `data\laliga\backtest_dobles_empate_asignacion.csv`.
