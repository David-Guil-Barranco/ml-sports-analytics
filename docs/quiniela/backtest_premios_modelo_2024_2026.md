# Backtest de carteras en tarjetas oficiales con premios (2024–2026)

Se reconstruyeron 62 tarjetas completas (14 partidos) de 2024/25 y 2025/26. Para cada tarjeta, las probabilidades se congelan al inicio de la semana futbolística (viernes 00:00): el modelo Elo+forma/goles se reentrena solo con temporadas anteriores y las variables de estado se actualizan solo con partidos de semanas previas. Por tanto, ningún resultado de esa misma tarjeta entra en las predicciones.

El cruce enlazó las 868 posiciones con Primera o Segunda españolas. En 6 posiciones, el signo oficial archivado difiere del resultado del partido jugado; se conservan para liquidar los premios tal como se publicaron, pero se excluyen al medir precisión futbolística. La tasa deportiva de la selección modal fue 48.50%; si se puntúa contra el signo oficial de tarjeta, fue 48.27%. Los signos sustituidos pueden proceder de partidos aplazados y no son resultados de fútbol predecibles.

Se comparan dos formas de construir columnas con dos variantes probabilísticas: (1) las N columnas sencillas de mayor probabilidad conjunta y (2) un sistema compacto asignado para maximizar P(13+) bajo independencia entre partidos, completado con columnas de mayor probabilidad conjunta hasta el presupuesto. Esto no optimiza el valor monetario ni el bote parimutuel. Cada columna cuesta 0,75 €; se deja sin modelar el Pleno al 15, así que el resultado financiero solo suma premios de 10–14 aciertos.

## Resultado histórico por estrategia y presupuesto

| Modelo | Estrategia | Presupuesto | Tarjetas | Máx. aciertos medio | Tarjetas con 13+ | P(13+) media estimada | Coste | Premios 10–14 | Neto | ROI |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Elo | Máxima probabilidad conjunta | 10 € | 62 | 7.85 | 1/62 (1.6%) | 0.47% | 604.50 € | 147.54 € | -456.96 € | -75.6% |
| Elo | Máxima probabilidad conjunta | 100 € | 62 | 9.11 | 1/62 (1.6%) | 2.29% | 6184.50 € | 3402.81 € | -2781.69 € | -45.0% |
| Elo | Máxima probabilidad conjunta | 1000 € | 62 | 10.24 | 3/62 (4.8%) | 9.12% | 61984.50 € | 15804.68 € | -46179.82 € | -74.5% |
| Elo | Sistema optimizado para 13+ | 10 € | 62 | 7.92 | 1/62 (1.6%) | 0.46% | 604.50 € | 101.19 € | -503.31 € | -83.3% |
| Elo | Sistema optimizado para 13+ | 100 € | 62 | 8.89 | 1/62 (1.6%) | 1.84% | 6184.50 € | 3207.40 € | -2977.10 € | -48.1% |
| Elo | Sistema optimizado para 13+ | 1000 € | 62 | 10.31 | 2/62 (3.2%) | 8.26% | 61984.50 € | 15570.45 € | -46414.05 € | -74.9% |
| Elo + forma/goles | Máxima probabilidad conjunta | 10 € | 62 | 8.02 | 1/62 (1.6%) | 0.49% | 604.50 € | 136.31 € | -468.19 € | -77.5% |
| Elo + forma/goles | Máxima probabilidad conjunta | 100 € | 62 | 9.13 | 1/62 (1.6%) | 2.38% | 6184.50 € | 3428.42 € | -2756.08 € | -44.6% |
| Elo + forma/goles | Máxima probabilidad conjunta | 1000 € | 62 | 10.34 | 4/62 (6.5%) | 9.33% | 61984.50 € | 17636.74 € | -44347.76 € | -71.5% |
| Elo + forma/goles | Sistema optimizado para 13+ | 10 € | 62 | 7.95 | 1/62 (1.6%) | 0.49% | 604.50 € | 137.80 € | -466.70 € | -77.2% |
| Elo + forma/goles | Sistema optimizado para 13+ | 100 € | 62 | 8.85 | 1/62 (1.6%) | 1.90% | 6184.50 € | 2899.82 € | -3284.68 € | -53.1% |
| Elo + forma/goles | Sistema optimizado para 13+ | 1000 € | 62 | 10.16 | 2/62 (3.2%) | 8.45% | 61984.50 € | 8302.24 € | -53682.26 € | -86.6% |

## Límites antes de interpretar la rentabilidad

Solo hay 62 tarjetas válidas, repartidas entre dos temporadas, y los premios proceden de un archivo de terceros con validación aritmética básica. La cifra observada de retorno es muy ruidosa y no prueba que una estrategia tenga ventaja futura. Además, los premios 10–14 dependen de recaudación, bote y reparto entre acertantes; no se puede extrapolar un ROI histórico a temporadas futuras con esta muestra. Las seis discrepancias entre el archivo de tarjeta y el resultado real se reflejan en el payout porque los boletos se liquidan con el signo oficial; no aportan evidencia de capacidad predictiva.

El P(13+) calculado suma probabilidades independientes por partido y sirve como estimación del modelo, no como frecuencia observada garantizada. Los modelos y las reglas de selección deben quedar congelados antes de una evaluación prospectiva 2026/27. No se incluyen gastos adicionales de Elige8 ni premios del Pleno al 15.

La comparación contra carteras aleatorias, la distribución predictiva del máximo de aciertos y el benchmark orientativo de cuotas medias están en [`comparacion_baselines_2024_2026.md`](comparacion_baselines_2024_2026.md). Esa ampliación encuentra que el máximo de aciertos observado está dentro de lo que predice el modelo; la comparación con el mercado debe tomarse como orientativa porque las cuotas históricas no incluyen sello horario de cierre de la tarjeta.

Detalle por tarjeta y presupuesto: `data\quiniela\backtest_premios_modelo_por_tarjeta.csv`. Predicciones partido a partido con fecha de corte: `data\quiniela\predicciones_tarjetas_oficiales_walk_forward.csv`. Resumen reproducible: `data\quiniela\backtest_premios_modelo_resumen.csv`.
