# Premios históricos y signos poco populares

## Qué se ha incorporado

Se recopilaron 67 fichas de jornadas de 2024/25 y 2025/26 del [archivo de ApuestaQuiniela](https://www.apuestaquiniela.es/quiniela). Se conservan 62 con los 14 resultados y las cifras de recaudación/premios utilizables: 32 de 2024/25 y 30 de 2025/26. Los datos están en [`premios_apuestaquiniela_2024_2026.csv`](../../data/quiniela/premios_apuestaquiniela_2024_2026.csv).

El archivo reúne por jornada el número de apuestas, recaudación y bote, ganadores y premio unitario por categoría (14–10 aciertos), número de empates y popularidad LAE de los signos que efectivamente salieron. Para cada jornada también cuenta cuántos de esos 14 signos reales fueron elegidos por menos del 10%, 15% y 20% de los boletos según los porcentajes LAE publicados.

Se excluyeron cinco fichas:

- 2024/25, jornadas 57 y 63, y 2025/26, jornada 44: los ganadores multiplicados por el premio unitario superaban los fondos que mostraba la ficha.
- 2025/26, jornada 46: ocho de los 14 partidos no tenían resultado ni porcentajes visibles.
- 2025/26, jornada 40: figuraban cero euros de recaudación y premios pese a millones de apuestas recibidas.

La fuente es un archivo de terceros, no una descarga directa de SELAE. La página atribuye a SELAE los porcentajes de popularidad; las cifras de premio se sometieron a validaciones aritméticas básicas, no se cotejaron una por una con boletines oficiales. La cobertura no es un censo completo de las dos temporadas. Hay más detalle en [`data/quiniela/README.md`](../../data/quiniela/README.md).

## Señal descriptiva observada

En las 62 jornadas válidas:

- Hubo una media de **1,26 signos reales** con popularidad inferior al 15% por tarjeta.
- El premio mediano de 13 aciertos fue **3.188,36 €** por apuesta ganadora. La media (14.625,16 €) es mucho mayor por unas pocas jornadas de premio excepcional; por eso la mediana describe mejor una jornada típica.
- La correlación de rangos de Spearman entre el número de signos reales por debajo del 15% y el premio unitario de 13 fue **+0,760**.
- La correlación entre ese número de signos poco populares y el número de ganadores de 13 fue **−0,753**.
- La correlación entre la popularidad media de los signos reales y el premio de 13 fue **−0,865**.

La dirección es intuitiva: cuando salen más signos que pocos boletos marcaron, suele haber menos ganadores de categorías altas y el premio por ganador puede crecer. Pero el premio también depende de la recaudación, el bote, cuántas columnas acertaron y las reglas de reparto. Un premio alto aislado no significa que una estrategia tuviera valor esperado positivo.

## Qué no demuestra

Este resumen usa los signos que ya ocurrieron. No mide si el predictor podía anticipar cuáles serían los signos impopulares. Tampoco cruza todavía los premios con predicciones **fuera de muestra** del modelo, con apuestas concretas, coste de columnas ni retorno neto. Las correlaciones son exploratorias; las jornadas no son observaciones independientes perfectas y dos temporadas dan poca base para generalizar.

## Primer backtest temporal de tarjetas y premios

Se reconstruyeron predicciones para las 62 tarjetas completas (868 partidos), con un corte común al inicio de la semana de la tarjeta. El modelo usa Elo+forma/goles y una variante Elo; ambos se ajustan solo con temporadas anteriores. El estado de forma/ratings se calcula antes de actualizar los resultados de esa semana. Para partidos aplazados se recalculó el estado en la fecha original de la tarjeta, evitando usar información posterior. Diez partidos se jugaron en otra semana y en seis de ellos el signo archivado de la tarjeta difiere del resultado del encuentro jugado. Para liquidar el premio se usa el signo archivado; para medir la precisión futbolística se usa el marcador real.

La selección modal Elo+forma/goles acertó **48,50%** de los 868 signos deportivos (48,27% frente a los signos archivados, incluidos los sustituidos). Es una tasa de acierto por partido, no una medida de rentabilidad.

Se simularon dos estrategias: las columnas sencillas de mayor probabilidad conjunta y un sistema múltiple que asigna dobles/triples para maximizar la probabilidad modelada de 13+, completándolo con columnas de mayor probabilidad. Con el precio SELAE de 0,75 € por apuesta, los presupuestos de 10/100/1.000 € permitieron 13/133/1.333 columnas sencillas por tarjeta como máximo. En este primer análisis se liquidaron únicamente las categorías de 10 a 14 aciertos; no se modeló el Pleno al 15.

| Modelo | Estrategia | Presupuesto | Coste acumulado | Premios 10–14 | Neto | ROI | Tarjetas con 13+ |
|---|---|---:|---:|---:|---:|---:|---:|
| Elo+forma/goles | Máxima probabilidad conjunta | 10 € | 604,50 € | 136,31 € | −468,19 € | −77,5% | 1/62 |
| Elo+forma/goles | Máxima probabilidad conjunta | 100 € | 6.184,50 € | 3.428,42 € | −2.756,08 € | −44,6% | 1/62 |
| Elo+forma/goles | Máxima probabilidad conjunta | 1.000 € | 61.984,50 € | 17.636,74 € | −44.347,76 € | −71,5% | 4/62 |
| Elo+forma/goles | Sistema optimizado para 13+ | 10 € | 604,50 € | 137,80 € | −466,70 € | −77,2% | 1/62 |
| Elo+forma/goles | Sistema optimizado para 13+ | 100 € | 6.184,50 € | 2.899,82 € | −3.284,68 € | −53,1% | 1/62 |
| Elo+forma/goles | Sistema optimizado para 13+ | 1.000 € | 61.984,50 € | 8.302,24 € | −53.682,26 € | −86,6% | 2/62 |

Esto **no demuestra que el modelo vaya a perder esas cantidades en el futuro**, ni que alguna de las estrategias sea rentable: son solo 62 tarjetas de dos temporadas, los premios provienen de un archivo de terceros no cotejado uno por uno con boletines oficiales, y en 1.000 € la muestra de premios excepcionales es especialmente ruidosa. Sí demuestra que, con estas tarjetas, estos premios y estas reglas de cartera, no hay evidencia de ventaja; el sistema de dobles/triples no mejoró consistentemente al de columnas conjuntas. Los resultados detallados y el código reproducible están en [`backtest_premios_modelo_2024_2026.md`](backtest_premios_modelo_2024_2026.md) y [`backtest_tarjetas_oficiales_premios.py`](../../src/quiniela/backtest_tarjetas_oficiales_premios.py).

## Reproducir

Desde la raíz del proyecto:

```powershell
python src/quiniela/analizar_premios_historicos.py
```

El script vuelve a calcular los resúmenes y las correlaciones a partir del CSV.
