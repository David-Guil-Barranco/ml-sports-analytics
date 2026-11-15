# Validación retrospectiva del simulador de la Champions

Informe generado por `python -m champions.validar` (src/champions/validar.py). Todas las cifras salen de código; no editar a mano. Protocolo: `docs/protocolo_champions.md`, sección 6.

## Aviso de potencia

Solo hay dos temporadas con el formato de 36 equipos (2024-25, 2025-26): 72 equipos-temporada y 2 campeones. Con tan pocos datos la validación tiene muy poca potencia estadística: no puede detectar diferencias pequeñas ni demostrar calibración. Los intervalos de abajo (bootstrap por equipo-temporada) son orientativos y suponen independencia entre cortes de un mismo equipo-temporada, que no se cumple del todo.

## Qué se ha hecho

Cada corte usa solo información anterior: Elo europeo hasta esa fecha, ajuste de p(1X2) con temporadas anteriores, resultados jugados hasta el corte y, desde el corte C4, los cruces ya sorteados (reales). Las simulaciones son 10.000 por corte. Ancla del Elo fijada antes de esta validación: 0.4. Referencias: (a) Elo sin simulación (clasificador 0/1 con puntos esperados y Elo), (b) probabilidad uniforme dentro de la ronda. No se ha ajustado nada tras ver los resultados.

Cortes: C1 = tras la jornada 2; C2 = tras la jornada 4; C3 = tras la jornada 6; C4 = fase de liga acabada, play-off sorteado; C5 = play-off jugado, octavos sorteados; C6 = cuartos sorteados; C7 = semifinales sorteadas; C8 = final sorteada.

## Resultado agregado (cortes C1-C3, ambas temporadas)

| evento | n | Brier simulador | Brier Elo sin simulación | Brier uniforme | IC95 % (sim - Elo) | IC95 % (sim - uniforme) |
|---|---|---|---|---|---|---|
| top 8 (octavos directos) | 216 | 0,1167 | 0,1759 | 0,1728 | [-0,0946, -0,0270] | [-0,1081, -0,0055] |
| clasificado a octavos | 216 | 0,1514 | 0,2130 | 0,2469 | [-0,1059, -0,0211] | [-0,1484, -0,0392] |

Campeón (todos los cortes, equipos vivos): Brier simulador 0,0456, Elo sin simulación 0,0802, uniforme 0,0428 (n = 324).

**Veredicto según la regla del protocolo: publicable (no es peor que ambas referencias en el Brier de top 8).**

La referencia (a) es un clasificador 0/1 y por eso su Brier es muy sensible a cada acierto; la comparación con ella exagera la ventaja de un modelo probabilístico (mismo caveat que en el simulador de las ligas).

## Por temporada y corte

| temporada | corte | evento | n | Brier sim | Brier Elo | Brier unif |
|---|---|---|---|---|---|---|
| 2024-25 | C1 | top8 | 36 | 0,1294 | 0,1667 | 0,1728 |
| 2024-25 | C1 | octavos | 36 | 0,1677 | 0,2222 | 0,2469 |
| 2024-25 | C1 | campeon | 36 | 0,0318 | 0,0556 | 0,0270 |
| 2024-25 | C2 | top8 | 36 | 0,1152 | 0,1667 | 0,1728 |
| 2024-25 | C2 | octavos | 36 | 0,1971 | 0,3333 | 0,2469 |
| 2024-25 | C2 | campeon | 36 | 0,0308 | 0,0556 | 0,0270 |
| 2024-25 | C3 | top8 | 36 | 0,0615 | 0,1111 | 0,1728 |
| 2024-25 | C3 | octavos | 36 | 0,1462 | 0,2778 | 0,2469 |
| 2024-25 | C3 | campeon | 36 | 0,0311 | 0,0556 | 0,0270 |
| 2024-25 | C4 | octavos_po | 16 | 0,2534 | 0,5000 | 0,2500 |
| 2024-25 | C4 | campeon | 24 | 0,0408 | 0,0833 | 0,0399 |
| 2024-25 | C5 | campeon | 16 | 0,0558 | 0,1250 | 0,0586 |
| 2024-25 | C6 | campeon | 8 | 0,0860 | 0,0000 | 0,1094 |
| 2024-25 | C7 | campeon | 4 | 0,2259 | 0,5000 | 0,1875 |
| 2024-25 | C8 | campeon | 2 | 0,2252 | 0,0000 | 0,2500 |
| 2025-26 | C1 | top8 | 36 | 0,1402 | 0,1667 | 0,1728 |
| 2025-26 | C1 | octavos | 36 | 0,1570 | 0,1667 | 0,2469 |
| 2025-26 | C1 | campeon | 36 | 0,0200 | 0,0000 | 0,0270 |
| 2025-26 | C2 | top8 | 36 | 0,1255 | 0,2222 | 0,1728 |
| 2025-26 | C2 | octavos | 36 | 0,1200 | 0,1667 | 0,2469 |
| 2025-26 | C2 | campeon | 36 | 0,0257 | 0,0556 | 0,0270 |
| 2025-26 | C3 | top8 | 36 | 0,1287 | 0,2222 | 0,1728 |
| 2025-26 | C3 | octavos | 36 | 0,1205 | 0,1111 | 0,2469 |
| 2025-26 | C3 | campeon | 36 | 0,0250 | 0,0556 | 0,0270 |
| 2025-26 | C4 | octavos_po | 16 | 0,2574 | 0,3750 | 0,2500 |
| 2025-26 | C4 | campeon | 24 | 0,0452 | 0,0833 | 0,0399 |
| 2025-26 | C5 | campeon | 16 | 0,0726 | 0,1250 | 0,0586 |
| 2025-26 | C6 | campeon | 8 | 0,1243 | 0,2500 | 0,1094 |
| 2025-26 | C7 | campeon | 4 | 0,2568 | 0,5000 | 0,1875 |
| 2025-26 | C8 | campeon | 2 | 0,3343 | 1,0000 | 0,2500 |

## Probabilidad asignada al campeón real (log loss)

| temporada | campeón | corte | p simulador | -ln p simulador | p uniforme (vivos) | -ln p uniforme |
|---|---|---|---|---|---|---|
| 2024-25 | Paris Saint-Germain | C1 | 0,0189 | 3,969 | 0,0278 | 3,584 |
| 2024-25 | Paris Saint-Germain | C2 | 0,0141 | 4,262 | 0,0278 | 3,584 |
| 2024-25 | Paris Saint-Germain | C3 | 0,0125 | 4,382 | 0,0278 | 3,584 |
| 2024-25 | Paris Saint-Germain | C4 | 0,0859 | 2,455 | 0,0417 | 3,178 |
| 2024-25 | Paris Saint-Germain | C5 | 0,1177 | 2,140 | 0,0625 | 2,773 |
| 2024-25 | Paris Saint-Germain | C6 | 0,2431 | 1,414 | 0,1250 | 2,079 |
| 2024-25 | Paris Saint-Germain | C7 | 0,1873 | 1,675 | 0,2500 | 1,386 |
| 2024-25 | Paris Saint-Germain | C8 | 0,5254 | 0,644 | 0,5000 | 0,693 |
| 2025-26 | Paris Saint-Germain | C1 | 0,2033 | 1,593 | 0,0278 | 3,584 |
| 2025-26 | Paris Saint-Germain | C2 | 0,1150 | 2,163 | 0,0278 | 3,584 |
| 2025-26 | Paris Saint-Germain | C3 | 0,1356 | 1,998 | 0,0278 | 3,584 |
| 2025-26 | Paris Saint-Germain | C4 | 0,0578 | 2,851 | 0,0417 | 3,178 |
| 2025-26 | Paris Saint-Germain | C5 | 0,0339 | 3,384 | 0,0625 | 2,773 |
| 2025-26 | Paris Saint-Germain | C6 | 0,1275 | 2,060 | 0,1250 | 2,079 |
| 2025-26 | Paris Saint-Germain | C7 | 0,1639 | 1,808 | 0,2500 | 1,386 |
| 2025-26 | Paris Saint-Germain | C8 | 0,4218 | 0,863 | 0,5000 | 0,693 |

Si la probabilidad simulada del campeón fuera 0 se usa el suelo 0,000050 (la mitad de 1/n_sims).

## Fiabilidad agregada (top 8 y octavos, C1-C3)

| tramo de p | n | p media | frecuencia observada |
|---|---|---|---|
| [0.0, 0.05) | 161 | 0,009 | 0,037 |
| [0.05, 0.2) | 59 | 0,116 | 0,186 |
| [0.2, 0.4) | 50 | 0,300 | 0,340 |
| [0.4, 0.6) | 41 | 0,496 | 0,512 |
| [0.6, 0.8) | 52 | 0,706 | 0,615 |
| [0.8, 0.95) | 42 | 0,884 | 0,738 |
| [0.95, 1.0) | 27 | 0,983 | 0,963 |

## Empates residuales de la fase de liga (criterios no simulables)

| temporada | corte | simulaciones con algún empate sin resolver | empate entre 8.º y 9.º | empate entre 24.º y 25.º |
|---|---|---|---|---|
| 2024-25 | C1 | 198 | 6 | 3 |
| 2024-25 | C2 | 243 | 4 | 6 |
| 2024-25 | C3 | 211 | 9 | 5 |
| 2025-26 | C1 | 239 | 6 | 5 |
| 2025-26 | C2 | 187 | 2 | 6 |
| 2025-26 | C3 | 190 | 4 | 3 |
