# Protocolo del simulador de la Champions League 2026/27 (APROBADO por David el 15/11/2026)

Fecha: 15/11/2026. Estado: aprobado con las decisiones por defecto de la sección 8; a 15/11/2026 no se ha escrito código. David aprobó el 15/11/2026 las seis líneas generales (Wikipedia como fuente, Elo propio sin ClubElo, penaltis 50/50 con ligera ventaja al mejor Elo, validación con 2024/25 y 2025/26, Excel y JSON propios, cuadro reconstruido desde 2025/26). Este documento las concreta; se congela con su huella SHA-256 al aprobarse.

## 1. Qué se quiere
Para cada uno de los 36 equipos de la Champions 2026/27, probabilidad de: acabar en el top 8 (octavos directos), jugar el play-off (9-24), ser eliminado (25-36 o perder el play-off), llegar a octavos, cuartos, semifinales, final y ser campeón; y distribución del puesto en la fase de liga. Hoja especial para los 5 españoles. 10.000 simulaciones.

## 2. Formato (fuente oficial: reglamento UEFA 2026/27, documents.uefa.com)
- Fase de liga: 36 equipos, 8 partidos cada uno, tabla única. 1-8 a octavos; 9-24 play-off a doble partido; 25-36 eliminados.
- Desempates de la fase de liga (art. 18, orden): diferencia de goles, goles a favor, goles a favor fuera, victorias, victorias fuera, puntos/diferencia/goles de los rivales de la fase de liga, puntos disciplinarios, coeficiente de club. Se modelan los cuatro primeros; los demás no son simulables: empate residual al azar y se cuenta cuántas veces ocurre (se informa).
- Play-off: cabezas 9-16 en parejas (9/10, 11/12, 13/14, 15/16) frente a no cabezas 17-24 (17/18, ..., 23/24); sorteo dentro de cada cruce; vuelta en casa del cabeza. Octavos: puestos 1-8 contra los ganadores del play-off por cuadro fijo; cuadro sin reordenar en cuartos y semifinales. Final a partido único (5/06/2027, Madrid).
- **El Anexo B (tabla exacta del cuadro) no se ha podido leer.** Se reconstruye de forma empírica a partir de la 2025/26 (octavos reales de 2025/26 en la BD y Wikipedia) y se contrasta con lo que pueda leerse del reglamento; si la reconstrucción no es unívoca, el simulador usa la regla más simple documentada (cruces por parejas de posición) y se declara como supuesto en el informe y en la hoja Ayuda. Los sorteos reales (aún no hechos para play-off y octavos) se modelan como aleatorios dentro de las restricciones.

## 3. Datos
- Calendario y resultados 2026/27: Wikipedia en inglés («2026–27 UEFA Champions League league phase», CC BY-SA 4.0), UNA petición por ejecución, User-Agent identificado, caché; atribución en el Excel y en la hoja Ayuda. Aceptar guiones largos y el signo menos (U+2212) en los marcadores. Contraste: clasificación recalculada con los resultados; coincide con la de la página.
- Lista de equipos: la de Wikipedia (provisional hasta la admisión final de UEFA); actualización manual si cambia.
- Clubes: tabla `champions_clubes` de la BD (clave nombre normalizado + país), con alias nuevos revisables en JSON; la carga falla con lista si algún club no casa.
- Resultados europeos históricos: `champions_partidos` (BD), 1992/93-2025/26.
- Ligas nacionales: Football-Data 2008/09-2026/27 de Inglaterra, Alemania, Italia, Francia, Portugal, Países Bajos, Bélgica, Escocia, Turquía y Grecia (más las ligas de España ya en la BD). Se descargan una vez con caché. Cubren 28 de los 36 clubes; noruegos, austríacos, azeríes, checos, eslovacos y ucranianos quedan sin liga.

## 4. Fuerza de los clubes (Elo propio)
- Un Elo único para toda Europa, con actualización por partido (diferencia de goles, ventaja de local), alimentado cronológicamente por las ligas nacionales y por todos los partidos de Champions de la BD; los resultados europeos conectan los niveles de las ligas. Forma de actualización y K: las de `elo_v2` como punto de partida, **sin buscar nuevos hiperparámetros** salvo un único parámetro (ancla entre ligas) que se fija con la selección 2009/10-2022/23 y se confirma en 2023/24-2025/26 sin tocarlo.
- Clubes sin liga en Football-Data: arrancan en el nivel medio de «clubes sin liga» y solo se mueven con sus partidos europeos; más incertidumbre, declarada en la hoja Ayuda y en el JSON.
- Para los equipos españoles: se usa además el Elo v2 del proyecto y v4 cuando exista cuota (Football-Data no da cuotas de Champions; por ahora no hay).

## 5. Modelo de partido
- p(1X2) a partir de la diferencia de Elo + ventaja de local (calibrada con los partidos de Champions de la BD solo con datos anteriores a cada temporada). Goles: Poisson con Dixon-Coles (rho congelado del proyecto) calibrado a esa p. Final: sin ventaja de local.
- Eliminatorias a doble partido: se simulan ida y vuelta, suma de goles (sin gol de visitante), prórroga con tasas de la vuelta divididas entre 3, penaltis 50/50 con ligera ventaja al mejor Elo (parámetro fijado a 52/48, no ajustado).
- p fijas durante una simulación (sin actualización del Elo dentro de la simulación), como en las ligas.

## 6. Validación retrospectiva
- Temporadas con el formato nuevo: 2024/25 y 2025/26 solo (dos temporadas; no hay más). Cortes: tras las jornadas 2, 4 y 6 de la fase de liga, y tras el sorteo/primer partido de cada ronda siguiente donde exista cuadro. Solo información anterior a cada corte.
- Métricas: Brier de «top 8», «clasificado a octavos», «campeón» y probabilidad asignada al campeón real (log loss); fiabilidad agregada; comparación con dos referencias: (a) Elo sin simulación (clasificador 0/1 por puntos esperados), (b) probabilidad uniforme dentro de la ronda.
- **Aviso honesto de potencia:** con dos temporadas la validación tiene muy poca potencia estadística (≈ 72 equipos-temporada). Se publica el simulador de todas formas, **con ese aviso visible en el Excel y en el JSON**, siempre que no sea peor que ambas referencias en Brier agregado de «top 8». Si es peor, se publica marcado como «no validado». No se ajusta nada tras ver los resultados.
- La validación del formato antiguo (2003-2023, 32 equipos) no se usa para el cuadro, pero sí puede usarse para validar solo el modelo de partido y el Elo (log loss de partidos de Champions 2009/10-2025/26 con Elo vs frecuencias).

## 7. Salidas
- `outputs/simulacion_champions.json` (propio, `schema_version` 1, ver contrato en AGENTS.md cuando se escriba) y `outputs/simulacion_champions.xlsx` con el mismo estilo que el de ligas: resumen (probabilidades por ronda con barras de datos), tabla de la fase de liga con puesto medio, calendario pendiente con p, hoja «Españoles» y hoja Ayuda (supuestos, cuadro, atribución a Wikipedia CC BY-SA, incertidumbre de clubes sin liga). Nombres de clubes completos con tildes.
- No cambia el contrato del JSON del dashboard de las ligas. Se integra en `actualizar_todo.py` como un paso más (con 1 petición a Wikipedia).
- Tests: desempates y cuadro con casos pequeños, suma de probabilidades por ronda coherente (campeón suma 1), reproducibilidad con semilla, parser de Wikipedia con fixture guardada, fallo claro si un club no casa.

## 8. Decisiones abiertas (por defecto si David no dice otra cosa)
1. Anexo B: reconstrucción empírica desde 2025/26 (por defecto) frente a esperar a poder leer el reglamento.
2. Penaltis al 52/48 para el mejor Elo (por defecto).
3. Si la validación no supera las referencias, se publica «no validado» (por defecto) y no se retrasa la entrega.
