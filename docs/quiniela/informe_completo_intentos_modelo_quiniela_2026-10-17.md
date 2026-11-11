# Informe completo de avances, experimentos y obstáculos de Quiniela

**Fecha de corte: 17 de octubre de 2026**  
**Alcance principal acordado:** predecir 1-X-2 en partidos de Primera (`SP1`) y Segunda (`SP2`) de España, y estudiar cómo construir carteras de Quiniela orientadas a lograr 13 o más aciertos. No se han realizado apuestas reales.

## 1. Resumen ejecutivo

El proyecto ya puede cargar partidos españoles, producir probabilidades 1-X-2 fuera de muestra, comparar modelos de resultados y de goles, y crear columnas de Quiniela con dobles y triples bajo varios presupuestos. Se corrigieron varios problemas relevantes de alcance, atribución y evaluación. Sin embargo, **todavía no encontramos una mejora notable y robusta que justifique afirmar que el modelo vaya a dar 13 o más aciertos de forma fiable, y mucho menos que vaya a ser rentable**.

Los puntos principales son:

- La fuente deportiva contiene 15.156 partidos finalizados de SP1/SP2 entre 2008/09 y 2025/26. El protocolo walk-forward genera 14.314 predicciones para temporadas posteriores a la primera, usando solo información disponible antes de cada encuentro.
- El predictor directo Elo + forma/goles logra 48,57% de acierto, log loss 1,0241 y Brier 0,6142 sobre esos partidos. El modelo Dixon-Coles basado en goles acierta el 48,71%, pero sus log loss y Brier son ligeramente peores: 1,0255 y 0,6153.
- Dixon-Coles estima una probabilidad media de empate parecida a la frecuencia observada, pero casi nunca asigna a X la probabilidad más alta en un partido. Eso es un problema de **ordenar los empates partido a partido**, no algo que se arregle aumentando todas las X por igual.
- La calibración global con temperatura o sesgo por signo no mejoró los resultados. Una logística no lineal y gradient boosting tampoco superaron al detector de empates existente.
- El modelo de goles dinámico —que actualiza ataque y defensa tras cada fecha— mostró una mejora pequeña al ordenar empates en el diagnóstico posterior, pero no mejoró de forma consistente las métricas globales ni las carteras de 13+. No se ha promovido como modelo nuevo.
- Para medir 13+ en tarjetas de 14 partidos solo con ligas españolas se construyeron tarjetas **sintéticas**: 10 partidos SP1 y 4 SP2 por ventana semanal. Se evaluaron 443 tarjetas walk-forward; 119 corresponden a 2021/22–2025/26. No son tarjetas oficiales de SELAE y no permiten calcular premios reales.
- En esas 119 tarjetas, el selector greedy global produjo 13+ en 15 jornadas de 1.000 €, frente a 14 con sencillas por probabilidad conjunta. La diferencia de una tarjeta es pequeña y compatible con el ruido de una muestra tan corta. No hubo ningún 14.
- La asignación de dobles para empates cubrió más empates en otra prueba de bloques, pero no implica que aumente premios o 13+ de forma estable.
- La principal experiencia de una jornada real, la jornada 12 de 2026/27, tuvo un error de atribución: el primer boleto presentado se alimentó con probabilidades externas basadas principalmente en cuotas. Una simulación propia posterior sí se generó, pero con una versión antigua Elo-only y tarjetas cuyo tipo de competición no estaba verificado. Ninguna de las dos sirve como prueba definitiva del sistema actual.

La conclusión es prudente: hay un sistema de análisis reproducible y cierta señal predictiva, pero los experimentos no demuestran una ventaja de Quiniela rentable. El siguiente estándar de progreso debe ser mejorar en un bloque futuro no consultado, con probabilidades y fuente de modelo guardadas para cada boleto.

## 2. Alcance: qué se quiso predecir y qué se descartó

Al principio se trabajó con el histórico de tarjetas de Quiniela. El usuario aclaró que la pregunta central no era si un partido aparecía en el boleto oficial, sino **predecir los resultados de todos los partidos de Primera y Segunda cuyos resultados conocemos** y medir después el acierto. Esa precisión cambió el conjunto de evaluación.

El alcance actual de los experimentos principales es:

1. Partidos de Primera y Segunda españolas, identificados como `SP1` y `SP2` en Football-Data.
2. Resultados 1-X-2; no se usan cuotas para entrenar los modelos de Quiniela.
3. Predicciones temporalmente ordenadas: la predicción debe preceder al resultado evaluado.
4. Para las pruebas de cartera de 14 signos, tarjetas sintéticas con 10 encuentros de Primera y 4 de Segunda dentro de una misma ventana semanal.

Se dejaron fuera del modelo español las competiciones europeas, copas, selecciones, fútbol femenino, otras ligas y encuentros sin una asignación fiable a SP1/SP2. Un experimento anterior de 22 divisiones internacionales queda como antecedente técnico y **no** como evidencia válida para el objetivo actual.

## 3. Datos y problemas de enlace

### 3.1 Partidos de Primera y Segunda

Se reunieron CSV Football-Data SP1/SP2 para las temporadas 2008/09–2025/26. Hay 15.156 partidos completos. La temporada 2008/09 sirve de inicialización; se evaluaron 14.314 encuentros de las temporadas 2009/10–2025/26 con predicciones walk-forward.

Los ficheros incluyen fecha, equipos y marcador. Los modelos no necesitan que un partido figure en una tarjeta histórica de Quiniela para evaluarlo: producen la predicción y luego la contrastan con el marcador real del archivo de liga.

### 3.2 Histórico de tarjetas oficiales y `UNKNOWN`

El archivo maestro de Quiniela tiene 15.484 filas válidas para los signos 1–14 en el intervalo revisado. En 15.344 aparece la competición como `UNKNOWN`. Esto impide asumir que todos los partidos de esas tarjetas eran de Primera o Segunda.

Se probaron enlaces con libros de partidos y se verificaron algunos por fecha, equipos y marcador. Se encontraron 1.143 coincidencias en un cruce amplio de libros, pero eso representaba **cobertura del cruce de archivos**, no el porcentaje de partidos de Quiniela que eran partidos de liga. Ninguna tarjeta entera de 14 partidos quedó verificada como SP1/SP2. Al restringir a partidos enlazables de los archivos españoles, la muestra fue todavía menor y tampoco produjo tarjetas completas.

Por tanto, se dejó de usar el histórico oficial de Quiniela para medir la exactitud general de los partidos españoles. Se mantuvo para pruebas históricas de tarjetas, claramente etiquetadas como alcance no certificado, y se usaron los resultados de Football-Data para la evaluación individual SP1/SP2.

### 3.3 Temporadas incompletas y coste

En el histórico local de Quiniela 2025/26 faltaban dos jornadas (40 y 41) frente al índice consultado. No se inventaron ni rellenaron esos datos. En los cálculos de columnas se empleó provisionalmente un coste de 0,75 € por columna: 13 columnas por 9,75 €, 133 por 99,75 € y 1.333 por 999,75 €. No se ha validado ese coste para todas las temporadas históricas.

## 4. Evolución de los modelos de 1-X-2

### 4.1 Elo y regresión logística directa

La primera familia estima probabilidades de 1, X y 2 desde ratings Elo de local y visitante. La logística multinomial convierte la diferencia de ratings y su magnitud en probabilidades. Es un modelo directo de signo: no estima primero un marcador exacto.

La versión posterior añadió información reciente de goles y puntos mediante promedios exponenciales. El estado de los equipos se actualiza después de resultados ya terminados; los partidos simultáneos se predicen juntos para no usar entre sí sus marcadores.

Resultados principales sobre los 14.314 partidos walk-forward de SP1/SP2:

| Modelo | Acierto | Log loss ↓ | Brier ↓ |
|---|---:|---:|---:|
| Elo + forma/goles | 48,57% | 1,0241 | 0,6142 |
| Elo + forma/goles + corrección de clases | 48,70% | 1,0243 | 0,6143 |
| Elo | 48,67% | 1,0253 | 0,6151 |
| Frecuencia histórica por división | 46,05% | 1,0632 | 0,6420 |

La corrección de clases mejora apenas la exactitud y empeora un poco las métricas probabilísticas. No se considera una mejora sustancial. Elo + forma/goles gana a la frecuencia base en las métricas agregadas, pero alrededor del 48,6% de acierto no significa que una tarjeta de 14 sea fácil: para lograr 13+ hay que acertar casi todos los partidos a la vez.

### 4.2 Modelo de goles Poisson y Dixon-Coles

Se creó una segunda familia que estima goles de local y visitante a partir de fuerzas de ataque y defensa, ventaja local y tendencia temporal. La distribución de marcadores (0–10 goles por equipo) se calcula con Poisson; sumar las celdas de victoria local, empate y victoria visitante produce las probabilidades 1-X-2.

Dixon-Coles ajusta las probabilidades de 0-0, 0-1, 1-0 y 1-1 con un parámetro `rho`, aprendido solo de predicciones de marcador anteriores fuera de muestra. Cada temporada se predice con temporadas previas; regularización y `rho` no usan los resultados de la temporada objetivo.

Resultados totales, mismos 14.314 partidos:

| Modelo | Acierto | Log loss ↓ | Brier ↓ | Recall X como signo máximo | % de picks X |
|---|---:|---:|---:|---:|---:|
| Poisson independiente | 48,75% | 1,0255 | 0,6153 | 0,05% | 0,07% |
| Poisson Dixon-Coles | 48,71% | 1,0255 | 0,6153 | 0,25% | 0,26% |
| Elo + forma/goles | 48,57% | 1,0241 | 0,6142 | 3,19% | 2,80% |

La corrección Dixon-Coles no basta para que X sea el signo más probable en los partidos correctos. El modelo Poisson puede acertar un poco más por clase máxima en conjunto, pero puntúa peor probabilísticamente que Elo + forma/goles.

### 4.3 Prototipo de marcador en el histórico de Quiniela

Se probó un Poisson de marcador dentro del pipeline basado en tarjetas históricas. En 2025/26 obtuvo 50,0% de acierto, log loss 1,0226 y Brier 0,6126. Elo + forma/goles obtuvo 50,8%, 1,0061 y 0,6010. El marcador exacto modal coincidió solo en el 11,5%.

Esta prueba tiene un alcance diferente y más débil: las etiquetas de competición de las tarjetas eran `UNKNOWN`, y el histórico usado no se pudo verificar como SP1/SP2 completo. El resultado apunta a que ese prototipo no mejoró el directo, pero no debe mezclarse con el benchmark estricto de ligas SP1/SP2.

### 4.4 Experimento de 22 divisiones, luego excluido

Se cargaron 38.779 partidos de 22 divisiones internacionales de cinco temporadas. En el subconjunto de 896 partidos enlazables con tarjetas, el modelo global tuvo 50,6% de acierto frente a 51,8% del modelo anterior; log loss y Brier también fueron peores. La versión por competición rindió aún peor.

Este experimento se descartó para el objetivo de Quiniela española por dos motivos: mezcla ligas y países, y no se enlaza con la mayoría de filas del histórico. El dato de cobertura del cruce no indicaba cuántos partidos eran de liga; solo cuántas filas se consiguieron emparejar con los archivos disponibles. No se usa para sacar conclusiones del modelo SP1/SP2.

## 5. Por qué el modelo parecía no predecir empates

Es importante distinguir tres conceptos:

- **Frecuencia real de X:** qué porcentaje de partidos termina empatado.
- **Probabilidad media de X:** promedio de las probabilidades que el modelo asigna a X.
- **Pick X:** porcentaje de partidos en los que `P(X)` supera simultáneamente a `P(1)` y `P(2)`.

En Dixon-Coles, durante el diagnóstico 2021/22–2025/26, los empates reales fueron 27,84% y la probabilidad media asignada a X fue 27,92%. Eso es compatible con una buena calibración marginal. Sin embargo, X fue la clase de mayor probabilidad solo en el 0,19% de los partidos. Tener una probabilidad media de empate cercana a la frecuencia no implica que el modelo ordene bien qué encuentros concretos son los más propensos al empate.

### 5.1 Detector binario de empates

Se implementó un segundo modelo que primero estima X frente a no-X y luego reparte la probabilidad restante entre 1 y 2 conservando su proporción base. Usa probabilidades Elo y Dixon-Coles, goles esperados, diferencia entre fuerzas y variables de forma. Cada temporada se entrena solo con pronósticos históricos fuera de muestra de temporadas anteriores.

En 13.472 partidos de su evaluación walk-forward:

| Modelo | Acierto 1-X-2 | Log loss ↓ | Brier ↓ | Recall X al elegir signo | Picks X |
|---|---:|---:|---:|---:|---:|
| Elo + forma/goles | 48,64% | 1,0236 | 0,6139 | 2,88% | 2,57% |
| Dixon-Coles | 48,72% | 1,0252 | 0,6152 | 0,27% | 0,27% |
| Detector de empates | 48,60% | 1,0232 | 0,6134 | 3,10% | 2,84% |

En la ordenación de empates, el detector alcanzó PR-AUC 0,2993 frente a 0,2991 para Elo + forma/goles y 0,2947 para Dixon-Coles; la tasa real de X era 27,33%. Entre el 20% de partidos con mayor probabilidad de empate, terminó en X aproximadamente el 30,2% (recall cercano al 22%). La ventaja sobre la tasa base existe, pero es pequeña.

En SP1 el detector de empates predijo pocas X máximas; SP2 concentró más. Esto refleja diferencias en la distribución de resultados y también la limitación de la señal disponible.

### 5.2 Calibración general

Se compararon en un protocolo temporal:

1. Dixon-Coles sin modificar.
2. Escalado de temperatura, que ajusta la confianza global.
3. Sesgo regularizado por clase, que ajusta frecuencias generales de 1/X/2.

Las temporadas de validación recibían calibradores ajustados solo con pronósticos previos. En desarrollo, sobre 8.420 encuentros:

| Método | Acierto | Log loss ↓ | Brier ↓ | X real | P(X) media | Picks X |
|---|---:|---:|---:|---:|---:|---:|
| Sin calibrar | 48,63% | 1,0235 | 0,6141 | 27,35% | 26,42% | 0,15% |
| Temperatura | 48,63% | 1,0238 | 0,6143 | 27,35% | 26,17% | 0,15% |
| Sesgo por signo | 48,60% | 1,0239 | 0,6144 | 27,35% | 26,24% | 0,14% |

El modelo sin calibrar quedó mejor en log loss y Brier; no se aplicó ningún ajuste. En el diagnóstico 2021/22–2025/26, temperatura apenas movió log loss de 1,031651 a 1,031644 y no cambió el acierto; el sesgo por signo tuvo 47,98% frente a 48,22% y tampoco resolvió la selección de empates. Así se confirmó que aumentar globalmente X no era la solución.

### 5.3 Modelos no lineales

Se comparó el detector actual con:

- Regresión logística con curvas e interacciones para goles esperados, equilibrio entre probabilidades y fuerzas.
- Gradient boosting poco profundo.

En el bloque de diagnóstico 2021/22–2025/26, ambos rindieron peor al ordenar empates entre el 20% superior:

| Modelo | Precisión X en top 20% | Recall de todos los empates dentro de top 20% | PR-AUC X | Log loss 1-X-2 ↓ |
|---|---:|---:|---:|---:|
| Detector actual | 30,71% | 22,01% | 0,3100 | 1,0269 |
| Logística con curvas | 28,81% | 20,67% | 0,2970 | 1,0293 |
| Gradient boosting | 30,12% | 21,55% | 0,3067 | 1,0280 |

La selección del modelo se hizo con desarrollo hasta 2020/21, no con el diagnóstico. El detector actual siguió siendo la referencia. Unos puntos porcentuales de precisión en ese top-20 no equivalen a una gran ventaja: la frecuencia total de empate ronda el 28–30%.

### 5.4 Modelo de goles dinámico

Como último intento se diseñó un modelo que actualiza las fuerzas de ataque y defensa de cada equipo después de cada fecha. La predicción de una fecha se calcula antes de usar cualquier resultado de esa fecha. Los promedios locales y visitantes se ponderan por recencia y se contraen hacia la media de liga.

Se probaron nueve combinaciones de vida media (180, 365 y 730 días) y fuerza del prior (4, 10 y 20 partidos). La configuración seleccionada solo con validación 2015/16–2020/21 fue vida media 730 días y prior de 4 partidos. En el diagnóstico posterior, su precisión en el top-20 de empates fue 32,42%, frente a 31,00% del detector actual; el recall fue 23,29% frente a 22,27%. Sin embargo, PR-AUC solo mejoró de 0,3071 a 0,3092; log loss 1-X-2 empeoró de 1,0269 a 1,0279. Los cambios son pequeños y mixtos.

La misma configuración dio 10 tarjetas con 13+ de 119 usando 1.000 € en una prueba de cartera posterior, frente a 13/119 con el sistema Dixon-Coles + selector de 13+. Con 100 € ambos tuvieron 3/119, y con 10 € ninguno alcanzó 13+. No constituye una mejora de la Quiniela.

## 6. Sistemas de dobles/triples y carteras

### 6.1 Primer selector: combinaciones por cobertura

El selector toma probabilidades por partido, arma un sistema múltiple y asigna dobles/triples a los signos de mayor probabilidad o incertidumbre, según la variante. La búsqueda beam tiene anchura limitada y por eso no explora todas las asignaciones. Las columnas sencillas restantes se eligen mediante ganancia marginal de cobertura entre un conjunto de candidatos.

El cálculo de cobertura del sistema final es exacto **condicionado a las probabilidades de cada partido y a la hipótesis de independencia**: para 14 signos, una columna cubre el resultado exacto y los 28 resultados que difieren en un partido, lo que da 13 o más. La búsqueda de las columnas no es un óptimo global sobre las 3^14 columnas.

### 6.2 Backtest inicial con 353 tarjetas Quiniela

Se evaluaron tarjetas históricas 2021/22–2025/26 con los primeros 14 signos. Pero la competición no estaba certificada por partido, así que podían mezclarse partidos fuera de SP1/SP2.

| Presupuesto | Columnas por tarjeta | Máximo medio de aciertos | Tarjetas con 13+ |
|---:|---:|---:|---:|
| 10 € | 13 | 8,52 | 2/353 (0,57%) |
| 100 € | 133 | 9,42 | 5/353 (1,42%) |
| 1.000 € | 1.333 | 10,76 | 44/353 (12,46%) |

En la temporada de prueba 2025/26, las frecuencias observadas fueron 1/74, 2/74 y 9/74. El modelo había asignado probabilidades medias de 0,96%, 3,23% y 12,18%. La coincidencia a 1.000 € es alentadora como comprobación de calibración, pero solo son 74 tarjetas y el dominio no está confirmado como solo SP1/SP2.

Se intentó estimar rentabilidad con una pequeña muestra de escrutinios y premios. Para categorías 10–13 se usaron medianas de solo 10 jornadas, con selección no aleatoria; muchos premios reales de 14 no se localizaron. Las cifras resultantes (incluido un escenario que parecía positivo en 10 € y negativo en 1.000 €) **no son ROI histórico observado** y no deben tomarse como evidencia de beneficio. La recaudación, premios oficiales y reparto con otros acertantes no están completos.

### 6.3 Tarjetas sintéticas solo SP1/SP2

Para cumplir el alcance acordado, se formaron 443 tarjetas cronológicas de 14 signos: todos los 10 partidos SP1 y los cuatro primeros de SP2 por fecha en la semana viernes-jueves. 324 sirven para desarrollo hasta 2020/21 y 119 para el periodo 2021/22–2025/26.

Estas tarjetas permiten medir máximos de aciertos y 13+ sin mezclar otros países/competiciones. Pero no son boletos oficiales: sus selecciones de partidos no replican necesariamente las tarjetas de SELAE, y no se pueden liquidar como premios reales. Por ello son un banco de pruebas del modelo de cobertura, no un backtest financiero de Quiniela.

El backtest comparó cuatro probabilidades (Elo + forma/goles, Poisson, Dixon-Coles y detector de empates) y tres estrategias: sencillas por probabilidad conjunta; múltiple 13+ con sencillas greedy; y dobles que priorizan empates. En el holdout 119, algunos resultados relevantes:

| Modelo / estrategia | Presupuesto | 13+ | Máximo medio |
|---|---:|---:|---:|
| Dixon-Coles, sencillas por probabilidad conjunta | 1.000 € | 14/119 (11,76%) | 10,68 |
| Dixon-Coles, múltiple P13+ + extras greedy | 1.000 € | 13/119 (10,92%) | 10,66 |
| Dixon-Coles, dobles priorizan empate | 1.000 € | 10/119 (8,40%) | 10,61 |
| Detector de empates, sencillas por probabilidad conjunta | 1.000 € | 8/119 (6,72%) | 10,59 |

En los presupuestos de 10 € no hubo 13+ en ninguna de estas configuraciones en 119 jornadas. A 100 €, las tasas observadas fueron generalmente 1–3 jornadas de 119. Los intervalos de confianza son muy amplios.

### 6.4 Búsqueda greedy global de columnas

Se probó otra estrategia, que elige cada nueva columna por la masa exacta de probabilidad que añade a los resultados cubiertos con 13+. La búsqueda está limitada a las 2.000 columnas candidatas de mayor probabilidad conjunta; no enumera las 3^14 columnas.

Con Dixon-Coles en el mismo conjunto de 119 tarjetas:

| Estrategia | Presupuesto | Tarjetas 13+ | Probabilidad media estimada P(13+) | Máximo medio |
|---|---:|---:|---:|---:|
| Greedy global P(13+) | 10 € | 0/119 | 0,52% | 8,58 |
| Greedy global P(13+) | 100 € | 1/119 | 2,92% | 9,97 |
| Greedy global P(13+) | 1.000 € | 15/119 (12,61%) | 10,87% | 10,87 |
| Sencillas por probabilidad conjunta | 10 € | 0/119 | 0,49% | 8,36 |
| Sencillas por probabilidad conjunta | 100 € | 1/119 | 2,41% | 9,47 |
| Sencillas por probabilidad conjunta | 1.000 € | 14/119 (11,76%) | 9,78% | 10,68 |

El selector greedy añadió una jornada de 13+ a 1.000 € en este bloque, con intervalos de Wilson solapados (7,79–19,76% frente a 7,14–18,78%). No hubo 14 en ninguna de las dos estrategias. La diferencia no es evidencia concluyente de mejora.

El 10,87% es una media de probabilidad estimada por el modelo, no una tasa de premios. Para una tarjeta individual sigue habiendo aproximadamente un 89% de probabilidad estimada de no conseguir 13+ con esa cartera.

### 6.5 Dobles orientados a empates

Se comparó asignar los dobles a partidos con mayor P(X) frente al asignador que busca maximizar 13+. En 1.020 bloques no solapados de 14 partidos SP1/SP2, cubrir empates reales aumentó:

| Presupuesto por bloque | Empates cubiertos por sistema 13+ | Empates cubiertos por dobles P(X) | Bloques con 13+ (base → P(X)) |
|---:|---:|---:|---:|
| 10 € | 19,07% | 24,62% | 7 → 9 de 1.020 |
| 100 € | 38,37% | 55,70% | 19 → 25 de 1.020 |
| 1.000 € | 57,06% | 62,99% | 73 → 78 de 1.020 |

La prueba es favorable a la cobertura de X en términos de “marcar X en un partido que efectivamente empató”. Los incrementos de bloques con 13+ fueron de solo 2, 6 y 5. Como son bloques sintéticos y no premios oficiales, esto no demuestra mayor rentabilidad. Además, cubrir X tiene coste de oportunidad: el doble deja fuera otro signo que también puede ser real.

## 7. Jornada 12 de 2026/27: incidente de atribución y simulación propia

La tarjeta real de 14 signos fue `X 2 1 X 1 1 X X 1 1 1 1 2 1`; Rayo–Athletic se suspendió con 0-0 y el empate se mantuvo como signo válido. El Pleno al 15 Real Madrid–Villarreal acabó 1-0.

El boleto presentado antes del partido **no se generó con el predictor propio**: se usaron probabilidades publicadas por otra página, basadas principalmente en cuotas, y se entregaron al selector. El Pleno 2-0 también era una referencia externa. Atribuirlo al “sistema” sin distinguir la fuente fue incorrecto.

El boleto externo obtuvo máximos de 9, 10 y 11 aciertos con los presupuestos de 10, 100 y 1.000 €. En el último se cobraron 31,28 € de referencia por ocho columnas con 11 aciertos, frente a 999,75 € de coste; neto aproximado −968,47 €. Esta pérdida corresponde a ese boleto externo, no mide el modelo propio.

Más tarde se hizo una simulación con Elo-only propio y un selector antiguo. Obtuvo máximos 10, 10 y 11, sin 13+. Pero el histórico de tarjeta seguía teniendo competición `UNKNOWN`, la versión era anterior, y la simulación no debe considerarse evaluación válida del modelo actual de SP1/SP2.

## 8. Simulación de 15 partidos de 17–19 de octubre de 2026

Se generó una simulación con los partidos SP1/SP2 proporcionados, excluyendo Deportivo–Levante. Se trataron los 15 partidos como signos 1-X-2. Las predicciones se congelaron antes de Espanyol–Atlético y usaron resultados disponibles hasta el 12 de octubre. Se compararon Elo + forma/goles, Poisson independiente, Dixon-Coles y detector de empates para presupuestos de 10, 100 y 1.000 €.

Las probabilidades se calcularon por el modelo propio y las cuotas no se usaron como entrada. Las carteras indicaron probabilidades modeladas P(13+/15) en torno a 1,6–2,3% para 10 €, 5,0–6,4% para 100 € y 17,7–19,6% para 1.000 €, dependiendo del modelo. Se trató como 15 signos y **no** se modeló el marcador exacto del Pleno al 15. El informe guarda probabilidades y marcas de todos los partidos.

Esta salida era una predicción, no una evaluación. La cobertura de 15 signos tampoco equivale exactamente a la estructura oficial de 14 signos más el Pleno. No se usa como prueba de calidad ni de rentabilidad sin contrastar cada resultado real, el coste y los premios correspondientes.

## 9. Obstáculos y cambios de metodología

### 9.1 Competiciones desconocidas y conjunto equivocado

Se intentó primero enlazar la Quiniela con archivos de 22 divisiones. La etiqueta `UNKNOWN` hizo parecer que solo una fracción de los partidos eran de liga, pero ese porcentaje medía solo cuántas filas podían cruzarse. La corrección fue dejar de inferir el alcance desde las tarjetas y evaluar los partidos SP1/SP2 directamente.

### 9.2 Comparaciones de muestras distintas

En diferentes pruebas aparecen cifras de 353 tarjetas, 443 tarjetas sintéticas, 119 tarjetas de holdout, 1.020 bloques y 14.314 partidos. No deben sumarse ni compararse como si fueran el mismo experimento:

- 353: tarjetas Quiniela históricas; competición por fila no certificada.
- 443: tarjetas sintéticas 10 SP1 + 4 SP2 para medir rendimiento de cartera, con 324 de desarrollo y 119 posteriores.
- 119: subconjunto 2021/22–2025/26 de tarjetas sintéticas, usado varias veces en análisis posteriores.
- 1.020: bloques de 14 partidos de liga, prueba de cobertura de empates, no tarjetas oficiales.
- 14.314: predicciones individuales de partidos SP1/SP2, walk-forward.

### 9.3 Holdout reutilizado

2021/22–2025/26 se declaró holdout en pruebas anteriores, pero posteriormente se examinó para jornadas con sorpresas, tarjetas, estrategias y empates. Sigue siendo útil como diagnóstico retrospectivo, pero ya no es un conjunto virgen sobre el que elegir sin sesgo. La muestra futura 2026/27 debe reservarse para comprobar decisiones nuevas.

### 9.4 Resultados raros y tamaño de muestra

La probabilidad de 13+ es baja, en especial con 10–100 €. Cero éxitos en 119 tarjetas no implica probabilidad exactamente cero; las bandas de confianza son amplias. Una diferencia de una o unas pocas tarjetas entre dos estrategias no demuestra que una sea superior. Tampoco se debe confundir máxima media de aciertos con tasa de 13+: una cartera puede mejorar el promedio y, aun así, tener menos jornadas que cruzan el umbral.

### 9.5 Independencia y aproximación de cartera

Las coberturas de P(13+) multiplican probabilidades de partidos como si fueran independientes. La asignación de dobles/triples usa búsqueda beam o greedy limitada. No se modelan correlaciones entre partidos, noticias compartidas, sesgo de selección de boletos populares ni reparto de premios. Maximizar P(13+) tampoco es lo mismo que maximizar el valor esperado del premio.

### 9.6 Premios no completos

Los archivos locales de partidos no incluyen escrutinios completos por jornada. Los premios usados en ejemplos eran una muestra pequeña; la mayoría de importes de 14 no se localizaron. Cualquier neto estimado con medianas es ilustrativo. No se puede afirmar que la estrategia habría ganado dinero consistentemente.

### 9.7 Entorno de Python

El entorno virtual del proyecto no tenía `pandas` ni `pip`. Se preparó `pip` con `ensurepip`, se solicitó acceso de red cuando PyPI no resolvía desde el sandbox y se instaló pandas 3.0.6 en `.venv`. Los análisis recientes se ejecutaron con el intérprete del proyecto. Este problema de entorno quedó resuelto.

## 10. Qué está implementado y qué no

### Implementado

- Carga de resultados históricos SP1/SP2 y evaluación walk-forward.
- Predictor directo Elo + forma/goles.
- Modelo de marcador Poisson y Dixon-Coles.
- Detector binario de empate con entrenamiento temporal sobre pronósticos OOS.
- Experimentos de calibración global, logística no lineal, gradient boosting y actualización dinámica de ataque/defensa.
- Generación de sistemas 1-X-2 con dobles/triples y sencillas complementarias bajo presupuestos de referencia.
- Backtests por partido, tarjetas sintéticas y bloques para cobertura de empates.
- Tablas de probabilidades y sistemas para una jornada concreta.

### Pendiente o incompleto

- Ninguna estrategia ha demostrado una ventaja persistente de 13+ en nuevas temporadas.
- No hay evaluación oficial de tarjetas completas solo SP1/SP2: el calendario oficial no coincide con nuestras tarjetas sintéticas.
- Pleno al 15 no integrado como pronóstico de marcador exacto, coste y premio.
- No existe un histórico exhaustivo y validado de premios y escrutinios por jornada.
- El selector no es una optimización global; el modelo de independencia puede sesgar la probabilidad de cobertura.
- Las simulaciones de jornadas deben registrar de forma automática la procedencia de probabilidades (modelo, cuotas, web), fecha de corte y versión del selector.
- La jornada 12 propia debe regenerarse desde una única versión aprobada si se quiere comparar con el sistema vigente; la salida antigua no es compatible directamente.

## 11. Conclusiones técnicas

1. **Probabilidades marginales de empate:** Dixon-Coles no subestima la frecuencia media de X en el último bloque; sí ofrece poca discriminación entre partidos. Un sesgo global de clase no resolvió esa falta de orden.
2. **Modelo de resultados frente a modelo de goles:** el enfoque de goles proporciona marcadores interpretables, pero su versión por temporada no superó las métricas probabilísticas del modelo directo; la versión dinámica tuvo mejoras pequeñas y mixtas.
3. **Selector de cartera:** greedy P(13+) fue ligeramente mejor que sencillas top en un bloque de 119 a 1.000 €, pero la diferencia fue una tarjeta. La estrategia de dobles X cubre más empates y en bloques sintéticos elevó algo la frecuencia de 13+, pero aún no alcanza evidencia estable.
4. **Rentabilidad:** no estimable con confianza desde estos datos. No se han colocado apuestas.
5. **Resultado del último intento:** ningún candidato reciente justifica reemplazar el sistema actual. Por rigor, no se etiqueta como mejora lo que solo es una diferencia pequeña de muestra.

## 12. Próximo protocolo recomendado

Si se continúa, propongo fijar una versión base y registrar antes de cada jornada predicciones y decisiones, sin reoptimizarla al conocer el resultado:

1. Mantener Elo + forma/goles y Dixon-Coles como comparadores congelados.
2. Mantener el detector actual de empates como candidato de cobertura; no subir X globalmente.
3. Antes de la jornada, guardar por partido probabilidades 1/X/2, versión, fecha de corte, modelo y selección de dobles/triples.
4. Tras los partidos, calcular métricas probabilísticas (log loss/Brier), acierto por signo, ranking de empates, máxima de aciertos por cartera y 13+/14.
5. No ajustar con una jornada recién observada; esperar una secuencia suficiente y comparar contra los mismos pronósticos base.
6. Para hablar de beneficios, recoger el boleto oficial, precio real, premios y acertantes por categoría; separar los importes observados de cualquier imputación.

No se debería usar “ganarle a la Quiniela” o “ganar dinero de forma consistente” hasta tener un bloque nuevo grande, con protocolo previamente fijado, resultados completos y pagos oficiales.

## 13. Índice de archivos principales

### Evaluación de modelos y empates

- [Backtest individual SP1/SP2](../laliga/evaluacion_modelo_sp1_sp2.md)
- [Modelos Poisson y Dixon-Coles](../laliga/evaluacion_poisson_sp1_sp2_walk_forward.md)
- [Detector de empates](../laliga/evaluacion_detector_empates.md)
- [Calibración Dixon-Coles](../laliga/calibracion_dixon_coles.md)
- [Comparación de detectores no lineales](../laliga/mejora_detector_empates.md)
- [Modelo de goles dinámico](../laliga/goles_dinamicos_empates.md)

### Sistemas y resultados

- [Backtest de tarjetas sintéticas SP1/SP2](../laliga/backtest_quiniela_optimizacion_sp1_sp2.md)
- [Cartera greedy para 13+](../laliga/backtest_cartera_greedy_global_13plus.md)
- [Asignación de dobles que priorizan empate](../laliga/backtest_dobles_priorizan_empate.md)
- [Backtest histórico de Quiniela (alcance no verificado)](backtest_14_signos.md)
- [Informe anterior de avances y obstáculos](informe_avances_y_obstaculos.md)
- [Jornada 12, retrospectiva externa](analisis_jornada_12_2026-27.md)
- [Jornada 12, simulación propia antigua](simulacion_jornada_12_modelo_propio.md)
- [Simulación de 15 partidos de octubre de 2026](../laliga/quiniela_jornada_2026-10-17.md)

### Datos detallados

- `data/laliga/predicciones_sp1_sp2_walk_forward.csv`
- `data/laliga/predicciones_poisson_sp1_sp2_walk_forward.csv`
- `data/laliga/predicciones_detector_empates_walk_forward.csv`
- `data/laliga/backtest_quiniela_optimizacion_sp1_sp2_tarjetas.csv`
- `data/laliga/backtest_cartera_greedy_global_13plus_holdout.csv`
- `data/laliga/evaluacion_calibracion_dixon_coles.csv`
- `data/laliga/evaluacion_detector_empates_mejorado.csv`
- `data/laliga/evaluacion_goles_dinamicos_empates.csv`

