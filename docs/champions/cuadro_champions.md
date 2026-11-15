# Cuadro de eliminatorias de la Champions reconstruido desde 2024/25 y 2025/26

Informe generado por `python -m champions.cuadro` (src/champions/cuadro.py) con los resultados de `champions_partidos` de la BD. No editar a mano.

El Anexo B del reglamento UEFA no se ha podido leer; este es el cuadro que se deduce de las dos temporadas disputadas con el formato nuevo.

## 2024-25

- Empates sin resolver con los criterios 1-5 en la clasificación final: 0.
- Play-off, pares (puesto del cabeza, puesto del no cabeza): [(9, 24), (10, 23), (11, 22), (12, 21), (13, 19), (14, 20), (15, 18), (16, 17)]. Grupos 9/10-23/24, 11/12-21/22, 13/14-19/20, 15/16-17/18: se cumplen.
- Octavos, (puesto del cabeza de serie, grupo de play-off del rival; 3 = 15-18, 2 = 13/14-19/20, 1 = 11/12-21/22, 0 = 9/10-23/24): [(1, 3), (2, 3), (3, 2), (4, 2), (5, 1), (6, 1), (7, 0), (8, 0)]. Regla de bandas: se cumple.
- Cuartos, pares de puestos de octavos que se encuentran: [(1, 8), (2, 7), (3, 5), (4, 6)]. Bloques {1,2}x{7,8} y {3,4}x{5,6}: se cumplen.
- Semifinales, bloques de los cuartos que se enfrentan: [('A', 'B'), ('A', 'B')]. Un cruce A contra uno B: se cumple.
- En cuartos y semifinales, el mejor clasificado de la fase de liga juega la vuelta en casa en 2 de 6 eliminatorias.

## 2025-26

- Empates sin resolver con los criterios 1-5 en la clasificación final: 0.
- Play-off, pares (puesto del cabeza, puesto del no cabeza): [(9, 24), (10, 23), (11, 21), (12, 22), (13, 20), (14, 19), (15, 17), (16, 18)]. Grupos 9/10-23/24, 11/12-21/22, 13/14-19/20, 15/16-17/18: se cumplen.
- Octavos, (puesto del cabeza de serie, grupo de play-off del rival; 3 = 15-18, 2 = 13/14-19/20, 1 = 11/12-21/22, 0 = 9/10-23/24): [(1, 3), (2, 3), (3, 2), (4, 2), (5, 1), (6, 1), (7, 0), (8, 0)]. Regla de bandas: se cumple.
- Cuartos, pares de puestos de octavos que se encuentran: [(1, 7), (2, 8), (3, 6), (4, 5)]. Bloques {1,2}x{7,8} y {3,4}x{5,6}: se cumplen.
- Semifinales, bloques de los cuartos que se enfrentan: [('A', 'B'), ('A', 'B')]. Un cruce A contra uno B: se cumple.
- En cuartos y semifinales, el mejor clasificado de la fase de liga juega la vuelta en casa en 5 de 6 eliminatorias.

## Conclusión (calculada)

- Reglas de bloques (play-off, bandas de octavos, bloques de cuartos y cruce A-B en semifinales) coherentes en las dos temporadas: **sí**.
- El emparejamiento concreto de cuartos es distinto en las dos temporadas; por eso el simulador lo trata como sorteo uniforme dentro de cada bloque.
- Certeza: media. Son solo dos temporadas y no se ha podido contrastar con el reglamento. La vuelta en casa de cuartos y semifinales no sigue el puesto en la fase de liga; el simulador la sortea.
- Restricciones por asociación en los sorteos (equipos de un mismo país) no están modeladas.
