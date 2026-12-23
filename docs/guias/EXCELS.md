# Guía de los Excel

> [!NOTE]
> Los tres libros viven en `EXCELS/` (ignorada por git) y los genera el código. Cada día GitHub Actions regenera los del simulador y la Champions, y `sincronizar_github.ps1` los copia al PC. Si un Excel está abierto al copiarlo, se guarda otro con la fecha en el nombre. Las capturas son de la temporada 2026/27 a 3 de diciembre de 2026.

| Libro | Lo genera | Se actualiza |
|---|---|---|
| [`simulacion_temporada.xlsx`](#1-simulador-de-primera-y-segunda) | `python -m simulador` (`src/simulador/excel.py`) | Cada día (GitHub Actions) |
| [`simulacion_champions.xlsx`](#2-simulador-de-la-champions) | `python -m champions` (`src/champions/excel.py`) | Cada día (GitHub Actions) |
| [`Quiniela_seguimiento.xlsx`](#3-seguimiento-de-la-quiniela) | `src/quiniela/seguimiento_excel.py` | Martes y viernes a las 18:00, y al sincronizar |

Todos siguen las mismas reglas: **las celdas amarillas se pueden cambiar** (listas desplegables) y todo lo demás se recalcula solo con fórmulas de Excel. En el simulador de Primera y Segunda hay además **barras deslizables** (sin macros): funcionan en Excel de ordenador; en el móvil o en otros programas se escribe el número en la celda amarilla que las acompaña. Las capturas de Resumen y Equipo son anteriores a las barras. Las hojas grises `Datos_*` alimentan las gráficas y no hace falta tocarlas. Cada libro trae una hoja **Ayuda** que explica cómo leerlo, con qué datos y con qué limitaciones.

---

## 1. Simulador de Primera y Segunda

`EXCELS/simulacion_temporada.xlsx` cuenta lo que queda de temporada simulado 10.000 veces. Cada partido pendiente se juega con la probabilidad del Mercado calibrado (v4) si hay cuota, o con la de Elo + XGBoost + goles (v2) si no. La gracia del libro es que **se puede volver atrás en el tiempo**: hay una simulación guardada tras cada jornada terminada, así que se puede ver qué se esperaba de un equipo después de la jornada 10 y compararlo con lo que pasó.

### Resumen Primera / Resumen Segunda

<p align="center"><img src="../img/excel/excel_sim_resumen.png" width="900" alt="Hoja Resumen Primera: probabilidad de título, Champions, Europa y descenso de cada equipo"></p>

Primero la **clasificación** (puesto, partidos, ganados, empatados, perdidos, goles, puntos y forma) y, a la derecha de cada equipo, **cómo puede acabar**: puntos esperados, puesto medio y la probabilidad de cada zona con barras (título, Champions 1.º-4.º, Europa League/Conference 5.º-7.º y descenso; en Segunda, ascenso directo, playoff, ascenso total y descenso).

Una **barra** recorre las jornadas ya jugadas (a la derecha del todo, hoy) y la lista **Tabla** elige la clasificación (general, como local, como visitante o últimos 5 partidos). «Tabla» solo cambia la clasificación; las probabilidades son siempre de la temporada completa. El color del puesto marca la zona (solo en la general). También se ve el rango de puntos en el que acaba 9 de cada 10 veces, cuántos puestos subirá o bajará y, con otra barra, la probabilidad de llegar a los puntos que se marquen. Debajo, con cuántos puntos se consigue cada objetivo. El rango y la probabilidad de llegar solo existen para «Hoy».

Desplazando a la derecha están **los próximos 5 partidos** de cada equipo (desde hoy), con la probabilidad de ganar, coloreados por dificultad, y los puntos esperados en ellos.

### Cambios

<p align="center"><img src="../img/excel/excel_sim_cambios.png" width="900" alt="Hoja Cambios: equipos que más ganan o pierden opciones en una jornada"></p>

Eliges una jornada y te dice **quién ha ganado y quién ha perdido más opciones** en cada zona respecto a la jornada anterior, con el resultado que lo explica («Derrota 0-1 ante Rayo Vallecano (casa)»). Primero sale lo más destacado y después un bloque por zona. Solo aparecen los cambios de 3 puntos porcentuales o más (1 punto en los puntos esperados), porque por debajo puede ser ruido de la simulación. El cambio suma dos efectos: los resultados de la jornada y las nuevas probabilidades de los partidos que quedan.

### Posiciones

<p align="center"><img src="../img/excel/excel_sim_posiciones.png" width="900" alt="Hoja Posiciones: mapa de calor de la probabilidad de acabar en cada puesto"></p>

Un mapa de calor con la probabilidad de que cada equipo acabe en cada puesto, del 1.º al último. Cada fila suma 100 %, las celdas por debajo del 0,5 % se dejan en blanco y unas líneas verticales separan las zonas. Tiene una lista desplegable por división para ver cualquier jornada.

### Equipo

<p align="center"><img src="../img/excel/excel_sim_equipo.png" width="900" alt="Hoja Equipo: ficha, distribución de puestos y evolución jornada a jornada"></p>

La ficha de un equipo: se elige el equipo en la lista y la jornada con la barra. Arriba, puesto, puntos, puntos esperados, probabilidad de cada zona, la probabilidad de llegar a los puntos marcados con otra barra, y dos gráficas: su distribución de puestos finales, coloreada por zonas, y su trayectoria de puntos con lo que puede pasar hasta el final. Debajo, **su evolución jornada a jornada** desde el inicio de la temporada (puesto, puntos, puntos esperados y probabilidad de cada zona), sus próximos partidos y sus **notas de 0 a 100** por faceta (goles, ocasiones, tiros, córners...), con las de sus rivales y la diferencia: cada partido se compara con todos los de su división (50 es lo normal) y una barra elige cuántos de los últimos partidos cuentan.

### Puntos necesarios

Se elige equipo y objetivo (campeón, Champions, Europa, ascenso, playoff, salvarse). Muestra los puntos finales con los que se consigue al 50, 75 y 95 %, y una tabla con, para cada total de puntos, cuántos le faltan, la probabilidad de lograr el objetivo acabando con ellos (calculada con todos los equipos de la división) y la de que ese equipo llegue.

### Rendimiento

Puntos reales frente a los que Elo + XGBoost + goles (v2) esperaba antes de cada partido. El modelo es prudente, así que los de arriba tienden a salir en positivo y los de abajo en negativo. Las probabilidades de los partidos ya jugados se guardan en `data/simulador/jornadas_2026_27/p_prepartido.csv` (lo escribe GitHub). La hoja los compara también con lo que pedían las cuotas de cierre y las ocasiones de cada partido.

### Calculadora Primera / Calculadora Segunda

Para probar resultados que aún no están en los datos. Se escriben los goles en las celdas amarillas y la clasificación de la derecha cambia al momento (desempate aproximado: puntos, diferencia de goles y goles a favor).

Para ver cómo cambian las probabilidades: guardar el Excel y hacer doble clic en `calculadora.cmd`, en la raíz del proyecto (usa WSL, tarda 1-2 minutos). Repite la simulación con y sin esos resultados, actualizando el modelo con ellos, y abre `EXCELS/calculadora_probabilidades.xlsx`: la clasificación resultante, con las probabilidades y cuánto cambian; lo supuesto, en la pestaña «Tus resultados». Cierra ese archivo antes de repetir.

Nada se guarda en la base de datos, los CSV ni el registro. Lo escrito se borra cuando se regenera el Excel (cada actualización o sincronización). La calculadora usa la base de datos local: conviene haberla actualizado (`actualizar_todo.py`).

### Calendario y Ayuda

- **Calendario**: todos los partidos de la temporada. Los jugados aparecen en gris con su resultado y los pendientes con P(1), P(X), P(2) y la fuente de la probabilidad.
- **Ayuda**: cómo leer cada hoja, qué significa una probabilidad, de dónde sale cada partido (v4 o v2), cómo se simulan los goles y los desempates, el playoff de Segunda, las limitaciones y los datos de la ejecución (número de simulaciones, semilla, último resultado y huella de las entradas).

---

## 2. Simulador de la Champions

`EXCELS/simulacion_champions.xlsx` simula 10.000 veces la fase de liga pendiente y todas las eliminatorias con el Elo europeo propio (ver la [guía completa](GUIA_COMPLETA.md#10-simulador-de-la-champions)).

### Resumen (clasificación y cómo puede acabar)

Como en las hojas Resumen de Primera y Segunda (3-9 de diciembre de 2026): primero la **clasificación de la fase de liga** (puesto, partidos, ganados, empatados, perdidos, goles, puntos y forma) y, a la derecha de cada club, puntos esperados, puesto medio y la probabilidad de octavos directos (1.º-8.º), play-off (9.º-24.º) y eliminado (25.º-36.º); al final, sus **próximos 5 partidos** con la probabilidad de ganar y los puntos esperados en ellos. Dos listas desplegables: **Situación** (hoy o tras cualquier jornada ya jugada, e «Inicio de temporada») y **Tabla** (general, como local, como visitante, últimos 5). Las predicciones de la derecha son siempre de la fase de liga completa.

### Probabilidades

Los 36 clubes con país, puesto y puntos actuales, puesto medio final y la probabilidad de cada desenlace: top 8, play-off, eliminado, octavos, cuartos, semifinales, final y campeón. Los clubes en rojo no tienen liga en Football-Data, por lo que su Elo es más incierto. (Antes esta tabla era la hoja Resumen.)

### Cambios

Lista desplegable de jornada: los 5 clubes que más suben y bajan en octavos directos, en seguir vivo (top 24) y en eliminado (umbral de 3 puntos porcentuales) y en puntos esperados (1 punto), con sus resultados de esa jornada. El cambio mezcla resultados y nuevas probabilidades de los partidos pendientes.

### Puntos necesarios, Equipo y Rendimiento

- **Puntos necesarios**: se elige club y objetivo (octavos directos o seguir vivo). Da los puntos con los que se consigue al 50, 75 y 95 % y, para cada total (máximo 24), la probabilidad de lograrlo acabando con él (con los 36 clubes) y la de que ese club llegue.
- **Equipo**: ficha del club elegido (puesto, puntos, Elo, probabilidad de cada ronda), sus próximos partidos y su **evolución tras cada jornada** (puesto, puntos, puntos esperados, probabilidad de octavos directos y de seguir vivo, con gráfica).
- **Rendimiento**: puntos reales frente a los esperados antes de cada partido con lo que se sabía entonces (Elo de la víspera de cada jornada).

Los datos de las situaciones pasadas salen de una simulación por jornada cerrada (`data/champions/jornadas_2026_27/JNN.json`, reconstruida con el Elo y los resultados hasta el último día de esa jornada; `python -m champions.jornadas`). **Solo las escribe GitHub** (`python -m champions --guardar-jornadas` en la tarea diaria); en local, `--dir` para pruebas. Sin ellas el Excel funciona, pero solo con «Hoy».

### Españoles

<p align="center"><img src="../img/excel/excel_ucl_espanoles.png" width="760" alt="Hoja Españoles: los clubes españoles en la Champions"></p>

Las mismas probabilidades, solo para los clubes españoles, con tres cifras de conjunto: la probabilidad de que al menos un español sea campeón y el número esperado de españoles en octavos y en el top 8.

### Cuadro

<p align="center"><img src="../img/excel/excel_ucl_cuadro.png" width="760" alt="Hoja Cuadro: reglas de la fase de liga y de las eliminatorias"></p>

Las reglas que usa la simulación, fase por fase: quién pasa directo, cómo se cruza el play-off, cómo se reconstruyó el cuadro de octavos con 2024/25 y 2025/26, cómo se sortean cuartos y semifinales, prórroga y penaltis, y lo que **no** se modela (restricciones de los sorteos). También dice cuántas simulaciones acabaron con empates que los criterios no resuelven.

### Fase de liga, Calendario pendiente y Ayuda

- **Fase de liga**: mapa de calor con la probabilidad de cada club de acabar en cada uno de los 36 puestos (1-8 octavos directos, 9-24 play-off, 25-36 eliminado), con puesto medio, puntos actuales y esperados; con lista desplegable de situación (hoy o tras cada jornada).
- **Calendario pendiente**: los partidos que quedan de la fase de liga, con fecha y hora, P(1), P(X), P(2) y los goles esperados de cada equipo. Tiene filtros.
- **Ayuda**: qué es la simulación, avisos, supuestos, la cautela con los clubes sin liga, el estado de la validación y las fuentes con su licencia (Wikipedia, CC BY-SA 4.0).

---

### Calculadora

Como las de las ligas, para la fase de liga: se escriben goles, la tabla de 36 cambia al momento y `calculadora.cmd` añade a `calculadora_probabilidades.xlsx` la pestaña «Champions» (top 8, pasar de fase, cuartos y campeón).

## Mi quiniela

`EXCELS/mi_quiniela.xlsx` (`src/quiniela/excel_mi_quiniela.py`, lo genera la sincronización local). Se marca el signo, doble o triple de cada uno de los 14 partidos y las fórmulas dan el coste, los aciertos esperados, la probabilidad de acertar 10 o más hasta 14 y en qué partido un doble mejora más las opciones. Conserva los signos mientras la jornada sea la misma. No incluye el Pleno al 15. Los partidos sin modelo usan el % del público.

## 3. Seguimiento de la Quiniela

`EXCELS/Quiniela_seguimiento.xlsx` es el cuaderno de juego: **los pronósticos los pone David** y el script se encarga de todo lo demás. No hay capturas porque contiene apuestas y premios reales.

| Hoja | Qué hace |
|---|---|
| **Resumen y Pronóstico** | La jornada abierta: los 14 partidos y el Pleno al 15, donde se escriben los signos (fijos, dobles o triples). Explica la **reducción oficial 2.ª de 7 dobles al 13**: 16 apuestas (12 €) en lugar de 128, con la garantía de tener 13 aciertos si se aciertan todos los fijos y los dobles. |
| **Desarrollo 16 Apuestas** | La matriz completa de las 16 columnas de la reducción, construida con fórmulas a partir de los signos del Resumen. Si no hay exactamente 7 dobles, se queda en blanco. |
| **Simulador de Cobertura** | Se introduce el resultado real (o uno hipotético) y calcula cuántos aciertos tendría cada una de las 16 columnas. |
| **Historial** | Una fila por partido de cada jornada jugada, agrupada y plegable por jornada: mis signos, el resultado real (lo rellena el script desde SELAE), si es acierto o fallo, los pronósticos de ChatGPT, Claude y Gemini para comparar, qué IA acertó, un diagnóstico de la sorpresa y el **% de lo que apostó el público** en cada signo. |
| **Balance** | Una fila por jornada: sistema jugado, apuestas y coste, mejor columna, número de columnas con 14, 13, 12, 11 y 10 aciertos, Pleno al 15, **premio según el escrutinio oficial de SELAE** y beneficio. |

**Qué hace el script en cada ejecución** (`python src/quiniela/seguimiento_excel.py`, programado los martes y viernes a las 18:00 y ejecutado también al sincronizar):

1. Busca en la API de SELAE los resultados de las jornadas con resultados pendientes, rellena «Resultado real» y recalcula el Balance con los premios oficiales.
2. Añade la jornada abierta al Historial y escribe los porcentajes del público, que se refrescan mientras la jornada siga abierta.
3. Copia al Historial los signos escritos en «Resumen y Pronóstico». Mientras la jornada está abierta, un cambio en el Resumen sobrescribe el Historial; una vez cerrada, ya no se toca.
4. Antes de guardar deja una copia en `EXCELS/copias_seguridad/`. Si el libro está abierto, lo avisa en el log y lo intenta en la siguiente ejecución.

Las probabilidades del modelo para la jornada no están en este libro: salen de `predecir_jornada.py` en `outputs/jornada_actual.json` y `.csv` (ver la [guía de uso](GUIA_DE_USO.md#predecir-una-jornada-de-quiniela)).
