# Prueba del sistema de 5 fijos + 9 dobles en 9 columnas

## Qué sistema encontramos

La descripción coincide con un sistema reducido tipo rueda/código de cobertura. SELAE publica reducidas oficiales distintas: por ejemplo, 4 triples en 9 apuestas garantiza al menos 13 cuando los cuatro resultados caen dentro del pronóstico, con 11,11% de opciones de 14. Eso no es lo mismo que cinco fijos + nueve dobles. En fuentes de sistemas comerciales sí aparecen 9 dobles reducidos a 62 apuestas al 13, y sistemas más baratos al 11; por tanto, los porcentajes recordados de 5/20/80% no se deben atribuir automáticamente a una tabla oficial de nueve apuestas. Una referencia matemática describe justamente los diseños como cobertura de bolas en distancia de Hamming.

## Implementación probada

En cada tarjeta, el modelo elige como cinco fijos los partidos con mayor probabilidad para su signo modal. Los nueve restantes se juegan a sus dos signos más probables. Hay 512 patrones posibles dentro de esos dobles. Se escogen nueve columnas con una búsqueda voraz de cobertura: maximiza la masa de probabilidad de patrones binarios a distancia de Hamming 0 o 1, que equivale a cubrir 14 o 13 aciertos bajo la condición de que los cinco fijos sean correctos y que ningún partido salga en el tercer signo excluido. La puntuación usa las probabilidades condicionales del modelo en cada doble. Después el backtest calcula por separado las probabilidades incondicionales, permitiendo fallos en fijos y signos excluidos. No se usa el resultado de la jornada para construir la tabla.

La referencia es nueve columnas de mayor probabilidad conjunta, con el mismo coste de 6,75 € por tarjeta. Se liquida contra el signo archivado de la Quiniela y premios 10–14; no se incluye Pleno al 15. Los resultados de fútbol aplazados usan el signo oficial archivado para el premio. Para la precisión deportiva, se informan también tarjetas sin aplazados.

## Resultado histórico

| Muestra | Tarjetas | Máx. aciertos medio sistema | Máx. aciertos medio top-9 | Tarjetas 13+ sistema | Tarjetas 13+ top-9 | P(13+) media sistema | P(13+) media top-9 | Premios sistema | Premios top-9 | Neto sistema | Neto top-9 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Todas | 62 | 8.15 | 7.82 | 1 | 1 | 0.33% | 0.38% | 2087.74 € | 111.31 € | 1669.24 € | -307.19 € |
| Sin tarjetas con aplazados | 56 | 8.05 | 7.77 | 1 | 1 | 0.33% | 0.37% | 2084.20 € | 111.31 € | 1706.20 € | -266.69 € |

## Sensibilidad a una sola jornada

El balance positivo del sistema reducido está concentrado en una única tarjeta: 2024/25 J7, donde obtuvo 14 aciertos y cobró 2066.74 €. Al excluir solo esa jornada, el neto acumulado del sistema pasa a -390.75 € en 61 tarjetas; el top-9 pasa a -369.45 €. Sin ese premio, ninguna estrategia logró 13+ en estas tarjetas. Por tanto, el ROI positivo de la reducida es un único resultado excepcional y no evidencia de ventaja repetible.


## La tabla y sus garantías condicionales

Si suponemos que los cinco fijos salen bien, pero dejamos que los otros nueve partidos puedan terminar en cualquiera de los tres signos, el modelo estima 0.24% para 14 exactos, 3.22% para 13 o más y 42.23% para 11 o más. Incluso con esos cinco fijos correctos, la probabilidad media de que los nueve resultados queden dentro de los dobles elegidos es solo 5.9%. Si además condicionamos a que todos estén dentro de los dobles y suponemos equiprobables los 512 patrones, las coberturas combinatorias son 1.8%, 16.8% y 83.8%. Ponderadas por el propio modelo dentro de esos dobles suben a 4.0%, 30.4% y 92.6%. La gran diferencia entre ambas cifras muestra por qué hay que expresar con mucho cuidado las garantías condicionales.

El diseño no crea probabilidades: concentra nueve columnas en patrones cercanos. El método voraz no demuestra encontrar la tabla óptima global; es una heurística reproducible. La muestra sigue siendo de 62 tarjetas y los premios son del archivo de terceros. Se necesita backtest prospectivo congelado antes de considerar cualquier uso con dinero.

Detalle reproducible: `data/quiniela/backtest_5fijos_9dobles_9columnas.csv`; resumen por presencia de aplazados: `data/quiniela/resumen_5fijos_9dobles_9columnas.csv`.
