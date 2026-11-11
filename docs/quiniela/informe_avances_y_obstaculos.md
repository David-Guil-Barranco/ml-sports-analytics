# Informe de avances y obstáculos del proyecto

**Fecha de corte: 14 de octubre de 2026**

## Resumen ejecutivo

El trabajo reciente se ha centrado en convertir el proyecto de predicción deportiva en un sistema reproducible para La Quiniela. Ya existe un predictor probabilístico de los primeros 14 signos, evaluado jornada a jornada, una comparación con una variante que estima goles, y un selector de dobles/triples que busca maximizar la probabilidad de obtener al menos 13 aciertos bajo sus supuestos.

Los resultados muestran señal predictiva frente a una referencia simple de frecuencias, pero aún no demuestran que el sistema pueda ganar dinero de forma consistente. El modelo actual para Quiniela predice directamente 1-X-2 a partir de los equipos, Elo y forma reciente; el experimento que primero estima goles y después deriva 1-X-2 rindió algo peor en la última temporada de prueba. La selección de sistemas es aproximada, supone independencia entre partidos y optimiza probabilidad de acierto, no premio esperado.

También se corrigió un error de atribución importante: el boleto que se presentó inicialmente para la jornada 12 de 2026/27 se generó con probabilidades externas basadas principalmente en cuotas y no con el predictor propio. La retrospectiva posterior dejó esto documentado. Se hizo además una simulación separada con el modelo del proyecto, pero su informe de jornada 12 es una versión anterior basada en Elo y en el selector antiguo; no representa la versión actual y debe regenerarse antes de volver a usarla como resultado vigente.

Se probó un candidato con 22 divisiones (38.779 partidos, 2021/22–2025/26), pero ese experimento mezclaba países y no se debe usar para la Quiniela española. El nuevo candidato de alcance solicitado usa solo los archivos de Primera y Segunda (`SP1`/`SP2`): 4.210 partidos y 3.368 pronósticos walk-forward. En 835 partidos enlazables con el modelo anterior, el candidato español obtuvo 50,7% frente a 51,5% de acierto, y peores log loss/Brier. Sigue como experimento, no reemplaza al predictor anterior. El detalle por temporada/división está en `docs/quiniela/evaluacion_modelo_sp1_sp2.md`.

## Alcance del proyecto

El repositorio contiene tres líneas de trabajo:

1. **La Quiniela:** modelado de los primeros 14 signos y sistemas con dobles/triples para distintos presupuestos. El Pleno al 15 todavía no está integrado en el predictor ni en el cálculo de cobertura.
2. **LaLiga 1-X-2:** modelos de clasificación y un modelo alternativo de marcador Poisson, con comparación frente a cuotas de mercado.
3. **Tenis:** componentes preexistentes para predicción ATP, mercados over/under y gestión de capital. No son el foco de los experimentos recientes de Quiniela y no se han reevaluado aquí.

## Qué se ha implementado en Quiniela

### Datos históricos y evaluación temporal

Se preparó `data/quiniela/historical_quiniela_master.csv`, con tarjetas históricas distribuidas por el repositorio público QuinielaProData. La evaluación excluye el partido 15 y trabaja con los primeros 14 signos. El backtest produce cada tarjeta antes de incorporar sus resultados; después actualiza el estado de los equipos para la siguiente tarjeta.

El conjunto cubre las temporadas 2008/09 en adelante, aunque la comparación reciente se concentra en las temporadas 2021/22–2025/26. Para 2025/26 hay 74 tarjetas locales frente a 76 en el índice histórico consultado: faltan las jornadas 40 y 41 y no se han rellenado. Esa temporada se reservó como prueba fuera de muestra para evaluar mejoras; no se usó para ajustar los parámetros de la variante mejorada.

Las cuotas históricas de Football-Data se conservaron y se preparó un CSV reducido. **No se usan como entradas del predictor actual de Quiniela.** La cobertura de cuotas al cruzarlas con los partidos de las tarjetas es insuficiente para pronosticar siempre las 14 casillas; por eso se eligió un modelo basado en resultados históricos de los propios equipos.

### Predictor 1-X-2 directo

La primera versión usa rating Elo por equipo y una regresión logística multinomial propia que transforma la diferencia de ratings y su magnitud en probabilidades de victoria local, empate y victoria visitante.

La variante más reciente añade promedios exponenciales de goles y puntos recientes por equipo a las señales de Elo. Es el predictor de referencia para los backtests actuales. No estima primero el marcador exacto: predice directamente las tres probabilidades 1-X-2.

En el backtest de 353 tarjetas (2021/22–2025/26, 4.942 signos), la variante Elo+goles+forma obtuvo 51,1% de acierto, log loss 1,0037 y Brier multiclase 0,5989. La referencia de frecuencia simple obtuvo 45,2%, 1,0663 y 0,6444, respectivamente. En 2025/26, que se trató como temporada de prueba para comparar modelos, Elo+goles+forma logró 50,8% de acierto, frente al 50,1% de Elo; el log loss fue 1,0061 frente a 1,0118.

Estas métricas evalúan probabilidades de signos individuales, no rentabilidad ni premios de Quiniela. La diferencia con la referencia es prometedora, pero no basta para concluir que exista una ventaja económica.

### Experimento de goles y marcador Poisson

Se implementó un prototipo separado que estima goles esperados de local y visitante a partir de goles marcados/encajados, construye una matriz Poisson de marcadores 0–10 y suma sus celdas para obtener P(1), P(X) y P(2). Se ajustaron parámetros con 2023/24 y 2024/25, dejando 2025/26 para la evaluación final.

En 2025/26 obtuvo 50,0% de acierto, log loss 1,0226 y Brier 0,6126, por detrás de Elo+goles+forma (50,8%, 1,0061 y 0,6010). El marcador modal exacto coincidió en 11,5% de los partidos. Por tanto, el prototipo está implementado y evaluado, pero **no sustituye al predictor directo actual**.

### Selección de dobles, triples y columnas

El usuario pidió orientar la cartera a maximizar la probabilidad de 13 o más aciertos y escoger los dobles/triples según los partidos donde más cobertura aportan.

El selector actual:

- Forma primero un sistema múltiple completo dentro del presupuesto, con la combinación de dobles y triples que más masa de probabilidad modelada cubre para el objetivo 13+.
- Ordena los signos de cada partido por probabilidad y cubre los primeros dos o tres en cada doble/triple.
- Usa una búsqueda beam de anchura 48 para asignar las posiciones de dobles/triples; es una búsqueda aproximada, no exhaustiva.
- Añade columnas sencillas sobrantes mediante una ganancia marginal de cobertura 13+ calculada dentro de un conjunto limitado de candidatas.
- Calcula la cobertura del boleto resultante bajo independencia entre los 14 partidos.

Para un sistema fijo, el cálculo de cobertura 13+ usa la probabilidad de que la tarjeta real difiera de los signos cubiertos en cero o en un solo partido. Esa cobertura es exacta bajo independencia para el sistema considerado. La búsqueda del sistema y de las sencillas adicionales es aproximada.

Con el precio provisional de 0,75 € por columna, los presupuestos usados son 13 columnas por 9,75 €, 133 por 99,75 € y 1.333 por 999,75 €. Sus sistemas completos son, respectivamente, 12, 128 y 1.296 columnas; las restantes son sencillas adicionales.

### Entrenamiento con todos los partidos y estado temporal

Se añadió `src/quiniela/modelo_todos_partidos.py`, que carga todos los resultados de los libros Football-Data disponibles en `data/quiniela/football_data/` (22 divisiones, cinco temporadas), sin usar cuotas. Genera predicciones walk-forward por temporada: cada temporada se pronostica con temporadas anteriores y cada encuentro se predice antes de actualizar los estados; los partidos con el mismo horario se pronostican juntos. La forma (goles y puntos) se descuenta con el tiempo transcurrido —vida media provisional de 35 días— y Elo regresa paulatinamente a 1500 —vida media provisional de 365 días—. Los estados de equipos se separan por país, pero se mantienen entre divisiones del mismo país para que ascensos/descensos no borren el historial.

El 20,9% del antiguo informe era porcentaje de filas de Quiniela que se lograban enlazar con los archivos disponibles, no la fracción de partidos que eran de liga. El master etiqueta `UNKNOWN` en 15.344/15.484 filas 1–14. Para la evaluación nueva se restringieron los datos a SP1/SP2 y se comprobó que 835 filas coinciden por fecha, equipos y marcador; ninguna tarjeta completa de 14 queda cubierta. Así que se puede evaluar el pronóstico partido a partido en ese subconjunto, pero no afirmar cómo habría rendido una tarjeta completa bajo el alcance Primera/Segunda.

## Resultados del backtest de sistemas

En las 353 tarjetas de 2021/22–2025/26:

| Presupuesto nominal | Columnas/jornada | Media de máximo de aciertos | Tarjetas con 13+ | Probabilidad 13+ media del modelo |
|---:|---:|---:|---:|---:|
| 10 € | 13 | 8,52 | 2/353 (0,57%) | 0,92% |
| 100 € | 133 | 9,42 | 5/353 (1,42%) | 3,10% |
| 1.000 € | 1.333 | 10,76 | 44/353 (12,46%) | 11,80% |

En 2025/26, el promedio de probabilidad estimada 13+ fue 0,96%, 3,23% y 12,18% para los tres presupuestos; las frecuencias observadas fueron 1/74, 2/74 y 9/74. La concordancia es razonable en el presupuesto de 1.000 €, pero 74 jornadas son una muestra pequeña y no garantizan calibración futura.

El nuevo selector de 13+ no ha demostrado todavía una mejora empírica clara frente al selector anterior. En 2025/26 ambos dieron los mismos números de jornadas con 13+ (1, 2 y 9 según presupuesto). En el histórico agregado, el sistema de 100 € obtuvo cinco jornadas con 13+ frente a seis del selector anterior. Por tanto, se ha alineado el objetivo del algoritmo con lo solicitado, pero falta demostrar que la nueva asignación de cobertura mejora resultados reales.

## Jornada 12 de 2026/27: retrospectiva y corrección

La tarjeta real de los primeros 14 signos quedó `X 2 1 X 1 1 X X 1 1 1 1 2 1`. Rayo–Athletic se suspendió con 0–0 y el empate se mantuvo como signo válido. El Pleno al 15 terminó Real Madrid 1–0 Villarreal.

El boleto que se presentó antes de esa jornada **no procedía del predictor propio**: se usaron probabilidades publicadas por una página externa, basadas principalmente en cuotas, y se pasaron al selector de dobles/triples. El Pleno 2–0 también se dio como referencia externa. Presentarlo sin esa distinción fue incorrecto y se reconoció en el análisis retrospectivo.

Con ese boleto externo, los máximos fueron 9/14, 10/14 y 11/14 para presupuestos de 10, 100 y 1.000 €. No hubo premio en los dos primeros; el de 1.000 € obtuvo ocho columnas con 11, con un cobro total de referencia de 31,28 € y una pérdida de 968,47 € sobre 999,75 € jugados. El Pleno tampoco acertó. Este resultado mide aquel boleto externo, no al predictor propio.

Existe una simulación posterior de la jornada 12 con el modelo del proyecto, pero corresponde a la versión antigua Elo-only y al selector anterior. Aunque se modificó el código de simulación para llamar al selector nuevo, los CSV e informe guardados no se regeneraron. Por ello no se incluyen aquí sus cifras como evaluación actual del modelo. Debe rehacerse desde las predicciones Elo+goles+forma y el selector 13+ actual.

## Premios y rentabilidad

Se buscó una muestra de escrutinios y premios y se prepararon archivos de referencia. Los datos históricos locales no contienen premios ni recaudación completos por categoría. En el informe de backtest se aplicaron medianas de una muestra pequeña y no aleatoria para categorías de 10–13 aciertos; solo algunos premios de 14 se pudieron enlazar con jornadas concretas.

Las cifras de cobro/neto que salen de esa muestra son **escenarios ilustrativos, no ROI histórico observado**. No deben usarse para afirmar que la estrategia habría ganado dinero. También queda pendiente validar el coste real de cada columna en cada temporada, los premios oficiales por jornada/categoría y el reparto del fondo con otros acertantes.

No se han realizado apuestas reales.

## Trabajo de LaLiga relacionado

Además de Quiniela, se integraron cuotas 1-X-2 de Football-Data para los 69 partidos disputados en las jornadas 1–7 de LaLiga 2026/27. Se evaluaron modelos XGBoost con cuotas como entradas y se compararon con el mercado sin margen. En esa muestra, XGBoost obtuvo 53,6% de acierto, log loss 0,9769 y Brier 0,5823, por detrás del mercado (55,1%, 0,9434 y 0,5592). La simulación plana a cuota Bet365 dio −3,74% para el pick más probable del modelo. La estrategia de valor estimado tuvo un resultado aún peor y es muy sensible a errores de calibración.

También se implementó un modelo Poisson de ataque/defensa que estima goles y deriva 1-X-2 sumando probabilidades de marcadores. En la temporada completa 2025/26 fuera de muestra obtuvo 51,8% de acierto, log loss 0,9869 y Brier 0,5863, frente a 54,5%, 0,9641 y 0,5715 del mercado sin margen. Una liquidación plana hipotética dio −1,17% frente a +1,97% del mercado. En las jornadas 1–7 de 2026/27 la muestra secundaria fue más favorable al Poisson (58,0%, +13,14% hipotético), pero solo comprende 69 partidos y no compensa la prueba completa peor. No hubo apuestas reales.

También se generó un archivo de probabilidades y marcadores previstos para los partidos de la jornada 8 de 2026/27 (`data/laliga/predicciones_jornada_8_2026-27.csv`). Es una salida de predicción, no una evaluación: sin comparar sus resultados posteriores no permite medir acierto ni rentabilidad.

Estos experimentos responden a una línea distinta: aquí sí se compararon probabilidades con cuotas y se simularon picks 1-X-2. Para la estrategia de Quiniela, el modelo actual no usa cuotas ni busca batir a las casas.

## Obstáculos y límites principales

1. **Calidad/cobertura de datos:** el archivo maestro es una distribución pública de datos históricos, no una extracción directa de SELAE. La temporada 2025/26 tiene dos jornadas faltantes en el CSV local.
2. **Competición no identificada:** los partidos de Quiniela aparecen como `UNKNOWN` respecto a competición; una tarjeta puede mezclar Primera, Segunda y otros partidos. Esto dificulta estimar tasas de goles comparables y limita el Poisson.
3. **Cruce de cuotas incompleto:** las fuentes de cuotas cubren solo parte de las casillas de Quiniela; por eso no se usan en el modelo completo de 14 signos.
4. **Muestra pequeña para eventos raros:** 13+ (y especialmente 14) ocurre pocas veces. Las 353 tarjetas no bastan para demostrar una probabilidad o rentabilidad estable.
5. **Supuesto de independencia:** el selector combina probabilidades de partidos independientemente; no modela correlaciones, efectos de jornada ni dependencia entre resultados.
6. **Optimización aproximada:** la asignación de dobles/triples explora una parte del espacio y la selección de sencillas usa un conjunto de candidatas limitado. No es una optimización global de todas las carteras posibles.
7. **Objetivo no monetario:** se busca P(13+) y no el valor esperado del premio. El premio depende de la recaudación, categoría, bote y número de acertantes, elementos aún incompletos.
8. **Pleno al 15 ausente:** no se modela ni se añade al coste/cobertura de los boletos actuales.
9. **Informe jornada 12 desactualizado:** los ficheros guardados de la simulación propia usan la versión anterior y necesitan regenerarse.
10. **Riesgo de atribución:** la confusión inicial entre probabilidades externas y salida del modelo propio mostró que los boletos deben guardar la procedencia exacta de sus probabilidades y el modelo/selector utilizados.

## Próximas mejoras recomendadas

1. Regenerar la simulación de jornada 12 con Elo+goles+forma y el selector actual de 13+, guardando probabilidades, dobles/triples, columnas y métricas.
2. Ampliar y auditar el cruce de partidos y etiquetas de competición: el mapeo automático solo cubre una fracción de las tarjetas; no forzar coincidencias de nombres ni aceptar cruces con marcadores contradictorios.
3. Mejorar el candidato de todos los partidos para el dominio de Quiniela; comparar tasas base, calibración y parámetros en partidos idénticos antes de adoptarlo.
4. Asegurar que cada salida incluya fuente de datos, modelo, fecha de corte, probabilidades por partido, algoritmo de cartera y coste.
5. Completar/validar los premios históricos contra escrutinios oficiales y recalcular rentabilidad con costes por temporada; separar claramente datos observados de imputaciones.
6. Comparar estrategias en walk-forward: sencillas top, dobles por mayor incertidumbre, sistema completo y selector 13+, usando idénticos partidos y presupuestos.
7. Reservar 2026/27 completa como prueba futura: después de haber analizado temporadas históricas y 2025/26, evitar seguir ajustando sobre las mismas temporadas sin una muestra nueva.
8. Incorporar el Pleno al 15 solo como módulo separado, con sus probabilidades de goles y su coste/premio explícitos.

## Archivos principales

- [Backtest de los 14 signos y sistemas](backtest_14_signos.md)
- [Comparación de modelos para Quiniela](evaluacion_mejoras_modelo_quiniela.md)
- [Experimento Poisson de marcadores para Quiniela](evaluacion_scoreline_quiniela.md)
- [Evaluación del candidato entrenado con todos los partidos](evaluacion_todos_partidos.md)
- [Mapa verificado de competiciones para partidos de Quiniela](../../data/quiniela/mapeo_competiciones_verificado.csv)
- [Histórico enriquecido con competición resuelta donde se pudo verificar](../../data/quiniela/historical_quiniela_competition_enriched.csv)
- [Retrospectiva de la jornada 12](analisis_jornada_12_2026-27.md)
- [Procedencia y cobertura de datos](../../data/quiniela/README.md)
- [Código del backtest y selector](../../src/quiniela/backtest_14_signos.py)
- [Código del experimento de goles](../../src/quiniela/evaluar_scoreline_quiniela.py)
- [Evaluación 1-X-2 de LaLiga](../evaluacion_modelo_1x2_2026-27.md)
- [Evaluación Poisson de LaLiga](../evaluacion_scoreline_1x2_2025-26_holdout.md)
