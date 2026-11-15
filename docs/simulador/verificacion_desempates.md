# Contraste de los desempates con las clasificaciones finales reales (generado por `python -m simulador.verificar`)

No edites este archivo a mano.

**Verdad de referencia:** orden de las tablas finales de la Wikipedia inglesa (`La Liga` y `Segunda División` de cada temporada, wikitexto cacheado en `data/externos/wikipedia_clasificaciones/`, licencia CC BY-SA 4.0). La BD local no guarda clasificaciones oficiales. Se compara la secuencia (puntos, goles a favor, goles en contra) por puesto, sin nombres de equipo; los puntos son 3·G+E de la tabla (sin sanciones de puntos) para que coincidan con los resultados de `partidos`.

- Temporadas-división comparadas: 34. Resultados de partidos usados: los de `partidos` (BD).
- Desempate del protocolo (mini-liga una sola vez, luego DG y GF generales): **32 de 34** clasificaciones idénticas puesto a puesto.
- Variante recursiva (repetir la mini-liga entre los que sigan empatados; no es el protocolo): 32 de 34.
- Si solo se usara puntos, diferencia de goles y goles a favor generales (sin enfrentamiento directo): 7 de 34.
- Tablas de la Wikipedia cuyo conjunto (pts, GF, GC) no coincide con el de la BD: 2.
- Discrepancias de orden con el MISMO conjunto de (pts, GF, GC) en BD y Wikipedia (atribuibles a los desempates): 0; con conjunto distinto (la diferencia está en los datos de partidos de la BD frente a la Wikipedia, no en el orden): 2.
- Empates residuales rotos al azar (todas las temporadas): 0.

## Discrepancias (protocolo)

### SP2 2013-14
- Puestos con (pts, GF, GC) distintos: [3, 7, 10, 15, 16, 19]; mismas tablas como conjunto: False; ajustes de puntos en la Wikipedia: ninguno; empates al azar: 0.
  - puesto 3: simulador (66, 60, 47) vs Wikipedia (66, 60, 46)
  - puesto 7: simulador (61, 46, 43) vs Wikipedia (61, 47, 43)
  - puesto 10: simulador (59, 52, 59) vs Wikipedia (59, 52, 58)
  - puesto 15: simulador (51, 46, 49) vs Wikipedia (51, 52, 50)
  - puesto 16: simulador (51, 52, 50) vs Wikipedia (51, 46, 49)
  - puesto 19: simulador (50, 39, 56) vs Wikipedia (50, 38, 56)
### SP2 2020-21
- Puestos con (pts, GF, GC) distintos: [15, 17]; mismas tablas como conjunto: False; ajustes de puntos en la Wikipedia: ninguno; empates al azar: 0.
  - puesto 15: simulador (49, 32, 39) vs Wikipedia (50, 37, 43)
  - puesto 17: simulador (48, 34, 43) vs Wikipedia (48, 32, 42)

## Resumen por temporada

| División | Temporada | Idéntica | Puestos distintos | Ajustes de puntos (Wikipedia) | Empates al azar | Distintos sin enfrentamiento directo |
|---|---|---|---|---|---|---|
| SP1 | 2009-10 | sí | 0 |  | 0 | 0 |
| SP1 | 2010-11 | sí | 0 |  | 0 | 4 |
| SP1 | 2011-12 | sí | 0 |  | 0 | 3 |
| SP1 | 2012-13 | sí | 0 |  | 0 | 0 |
| SP1 | 2013-14 | sí | 0 |  | 0 | 2 |
| SP1 | 2014-15 | sí | 0 | {'ALM': -3} | 0 | 5 |
| SP1 | 2015-16 | sí | 0 |  | 0 | 6 |
| SP1 | 2016-17 | sí | 0 |  | 0 | 0 |
| SP1 | 2017-18 | sí | 0 |  | 0 | 3 |
| SP1 | 2018-19 | sí | 0 |  | 0 | 4 |
| SP1 | 2019-20 | sí | 0 |  | 0 | 0 |
| SP1 | 2020-21 | sí | 0 |  | 0 | 2 |
| SP1 | 2021-22 | sí | 0 |  | 0 | 2 |
| SP1 | 2022-23 | sí | 0 |  | 0 | 4 |
| SP1 | 2023-24 | sí | 0 |  | 0 | 2 |
| SP1 | 2024-25 | sí | 0 |  | 0 | 8 |
| SP1 | 2025-26 | sí | 0 |  | 0 | 5 |
| SP2 | 2009-10 | sí | 0 |  | 0 | 8 |
| SP2 | 2010-11 | sí | 0 |  | 0 | 0 |
| SP2 | 2011-12 | sí | 0 |  | 0 | 0 |
| SP2 | 2012-13 | sí | 0 |  | 0 | 6 |
| SP2 | 2013-14 | NO | 6 |  | 0 | 10 |
| SP2 | 2014-15 | sí | 0 |  | 0 | 2 |
| SP2 | 2015-16 | sí | 0 |  | 0 | 2 |
| SP2 | 2016-17 | sí | 0 |  | 0 | 3 |
| SP2 | 2017-18 | sí | 0 |  | 0 | 6 |
| SP2 | 2018-19 | sí | 0 | {'REU': -21} | 0 | 0 |
| SP2 | 2019-20 | sí | 0 |  | 0 | 2 |
| SP2 | 2020-21 | NO | 2 |  | 0 | 8 |
| SP2 | 2021-22 | sí | 0 |  | 0 | 4 |
| SP2 | 2022-23 | sí | 0 |  | 0 | 4 |
| SP2 | 2023-24 | sí | 0 |  | 0 | 3 |
| SP2 | 2024-25 | sí | 0 |  | 0 | 8 |
| SP2 | 2025-26 | sí | 0 |  | 0 | 2 |
