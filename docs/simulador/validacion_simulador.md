# Validación retrospectiva del simulador de ligas

Generado por `python -m simulador.validar --informe`; no editar a mano. Protocolo: `docs/protocolo_simulador.md` (sección 6).

## 1. Qué se ha hecho

- Temporadas 2012-13 a 2025-26 (14), Primera y Segunda, cortes tras las jornadas 10, 19, 28: 84 cortes calculados de 84 previstos; simulaciones por corte: [10000].
- Información usada en cada corte: resultados con fecha <= fecha de corte (la fecha del último partido con `jornada_aprox` <= J de la BD); partidos pendientes = los de esa temporada con fecha posterior (el calendario real, tomado de `partidos`).
- p de cada pendiente: **v2 reentrenado a la fecha de corte** (`predecir_v2.predecir`: Elo, forma y Poisson/DC con el estado a esa fecha; los modelos se ajustan con las temporadas completas anteriores). **v4_M2 solo en la jornada siguiente al corte** y solo si el partido tiene cuota media (Avg, apertura) en la BD; M2 se ajusta con las temporadas anteriores (SP1+SP2). Si hay menos de 1500 partidos previos con cuota, no se usa v4 (solo v2). No se han usado las predicciones walk-forward.
- **Optimismo declarado:** los parámetros de Elo v2 (`params_elo_v2.json`), los hiperparámetros de XGBoost y el rho de Dixon-Coles (`rho_dc_v2.json`, estimado con 2025/26) se fijaron con el histórico completo, incluidos los años que aquí se validan: ligera ventaja de información. Las cuotas de Football-Data no traen hora de captura (limitación ya conocida del mercado histórico). El playoff de ascenso no se valida (no hay en la BD quién ganó cada playoff); solo la clasificación de liga.
- Referencias (sin entrenar nada con ellas): (a) puntos actuales + puntos esperados con las mismas p (sin ruido) y (b) proyección lineal de los puntos por partido jugado. Ambas dan una clasificación única, es decir, probabilidades 0/1 por zona (su Brier es la tasa de error de clasificación).
- Métrica principal: Brier de las probabilidades de zona (SP1: título, Europa 1-7, descenso 18-20; SP2: ascenso 1-2, playoff 3-6, descenso 19-22), promediado por equipo, luego entre zonas, cortes y divisiones; una cifra por temporada. IC95 % por bootstrap sobre las temporadas.

## 2. Brier agregado y comparación con las referencias

| Referencia | Δ Brier medio (simulador - referencia) | IC95 % | Temporadas con mejora | Temporadas no peor | Veredicto |
|---|---|---|---|---|---|
| a_puntos_esperados | -0.0369 | [-0.0437, -0.0294] | 14/14 | 14/14 | cumple (IC95 % excluye 0) |
| b_proyeccion_lineal | -0.0399 | [-0.0444, -0.0352] | 14/14 | 14/14 | cumple (IC95 % excluye 0) |

Brier medio del simulador 0.0676; referencia (a) 0.1045; referencia (b) 0.1075.

**Conclusión según el criterio del protocolo: CUMPLE** (supera a ambas referencias en Brier agregado: IC95 % del Δ excluye 0 o, como mínimo, no peor en al menos 10 de las 14 temporadas).

## 3. Detalle por división, zona y corte

| División | Zona | Brier simulador | Brier (a) | Brier (b) | Brier ingenuo (frecuencia de zona) |
|---|---|---|---|---|---|
| SP1 | descenso | 0.0724 | 0.1167 | 0.1048 | 0.1275 |
| SP1 | europa | 0.0569 | 0.0857 | 0.1024 | 0.2275 |
| SP1 | titulo | 0.0211 | 0.0286 | 0.0286 | 0.0475 |
| SP2 | ascenso | 0.0535 | 0.0823 | 0.0909 | 0.0826 |
| SP2 | descenso | 0.0897 | 0.1277 | 0.1364 | 0.1488 |
| SP2 | playoff | 0.1122 | 0.1861 | 0.1818 | 0.1488 |

| División | Corte (jornada) | Brier simulador | Brier (a) | Brier (b) |
|---|---|---|---|---|
| SP1 | 10 | 0.0622 | 0.0952 | 0.1024 |
| SP1 | 19 | 0.0529 | 0.0786 | 0.0833 |
| SP1 | 28 | 0.0352 | 0.0571 | 0.0500 |
| SP2 | 10 | 0.1072 | 0.1688 | 0.1883 |
| SP2 | 19 | 0.0806 | 0.1277 | 0.1255 |
| SP2 | 28 | 0.0674 | 0.0996 | 0.0952 |

### Brier agregado por temporada

| Temporada | Simulador | (a) | (b) | Δ vs (a) | Δ vs (b) |
|---|---|---|---|---|---|
| 2012-13 | 0.0772 | 0.1263 | 0.1308 | -0.0491 | -0.0536 |
| 2013-14 | 0.0886 | 0.1409 | 0.1354 | -0.0523 | -0.0468 |
| 2014-15 | 0.0833 | 0.1268 | 0.1318 | -0.0434 | -0.0485 |
| 2015-16 | 0.0639 | 0.0934 | 0.1157 | -0.0296 | -0.0518 |
| 2016-17 | 0.0523 | 0.0611 | 0.0808 | -0.0088 | -0.0285 |
| 2017-18 | 0.0625 | 0.1030 | 0.0929 | -0.0406 | -0.0305 |
| 2018-19 | 0.0677 | 0.0949 | 0.1106 | -0.0272 | -0.0429 |
| 2019-20 | 0.0770 | 0.1207 | 0.1101 | -0.0437 | -0.0331 |
| 2020-21 | 0.0572 | 0.0732 | 0.0939 | -0.0160 | -0.0367 |
| 2021-22 | 0.0592 | 0.0833 | 0.0843 | -0.0241 | -0.0251 |
| 2022-23 | 0.0633 | 0.1106 | 0.1056 | -0.0473 | -0.0423 |
| 2023-24 | 0.0574 | 0.0869 | 0.0869 | -0.0294 | -0.0294 |
| 2024-25 | 0.0658 | 0.1207 | 0.1101 | -0.0549 | -0.0443 |
| 2025-26 | 0.0712 | 0.1212 | 0.1157 | -0.0500 | -0.0444 |

## 4. Log loss de la posición final exacta

Simulador frente a una distribución uniforme sobre los puestos (suelo de probabilidad = 0,5 / nº de simulaciones).

| División | Corte | Log loss simulador | Log loss uniforme |
|---|---|---|---|
| SP1 | 10 | 2.231 | 2.996 |
| SP1 | 19 | 2.073 | 2.996 |
| SP1 | 28 | 1.712 | 2.996 |
| SP2 | 10 | 2.861 | 3.091 |
| SP2 | 19 | 2.536 | 3.091 |
| SP2 | 28 | 2.287 | 3.091 |

## 5. Fiabilidad (todas las zonas, divisiones y cortes)

Frecuencia observada por tramo de probabilidad prevista; IC95 % por bootstrap de temporadas.

| Tramo de p | n | p media prevista | Frecuencia observada | IC95 % |
|---|---|---|---|---|
| [0.00, 0.02) | 2504 | 0.003 | 0.003 | [0.001, 0.005] |
| [0.02, 0.05) | 440 | 0.034 | 0.043 | [0.020, 0.075] |
| [0.05, 0.10) | 441 | 0.073 | 0.075 | [0.060, 0.090] |
| [0.10, 0.20) | 494 | 0.146 | 0.140 | [0.111, 0.166] |
| [0.20, 0.35) | 486 | 0.273 | 0.267 | [0.240, 0.301] |
| [0.35, 0.50) | 298 | 0.422 | 0.416 | [0.372, 0.457] |
| [0.50, 0.65) | 180 | 0.567 | 0.594 | [0.521, 0.668] |
| [0.65, 0.80) | 136 | 0.716 | 0.654 | [0.563, 0.732] |
| [0.80, 0.90) | 74 | 0.851 | 0.905 | [0.842, 0.968] |
| [0.90, 0.95) | 36 | 0.928 | 0.972 | [0.921, 1.000] |
| [0.95, 0.98) | 25 | 0.967 | 0.960 | [0.870, 1.000] |
| [0.98, 1.00) | 178 | 0.998 | 1.000 | [1.000, 1.000] |

## 6. Puntos esperados al final frente a los reales (error absoluto medio por equipo)

| División | Corte | Simulador (media de simulaciones) | Referencia (a) |
|---|---|---|---|
| SP1 | 10 | 5.86 | 5.86 |
| SP1 | 19 | 4.66 | 4.66 |
| SP1 | 28 | 3.20 | 3.20 |
| SP2 | 10 | 7.44 | 7.44 |
| SP2 | 19 | 5.36 | 5.36 |
| SP2 | 28 | 3.97 | 3.98 |

## 7. Auditoría de entradas

- Partidos pendientes con p de v2: 17759; con p de v4_M2: 870; cortes con M2 disponible: 84 de 84.
- Empates residuales rotos al azar en las simulaciones (total de los cortes): 1431.
- Error máximo de calibración de las tasas Poisson respecto de p(1X2): 9.43e-11.

## 8. Desempates frente a clasificaciones reales

Detalle en `docs/simulador/verificacion_desempates.md`: 32 de 34 clasificaciones finales 2009/10-2025/26 idénticas puesto a puesto (pts, GF, GC); las 2 restantes se listan allí con su causa.

## 9. Playoff de ascenso de Segunda (reglas verificadas)

Fuente: laliga.com, noticia «¿Quiénes juegan el play-off de ascenso?» (temporada 2025/26): participan del 3.º al 6.º; semifinales 3.º-6.º y 4.º-5.º; eliminatorias a ida y vuelta, la ida en el campo del peor clasificado de liga y la vuelta en el del mejor; final entre los ganadores con factor campo para el mejor clasificado; los goles fuera de casa no valen doble (eliminados en 2022) y no hay penaltis; si el global sigue empatado tras la prórroga de 30 minutos pasa el mejor clasificado de la liga regular. Segunda fuente (goal.com, eliminatoria Eibar-Oviedo): confirma prórroga de dos tiempos de 15' y que, si persiste el empate, pasa el mejor clasificado. **Desviación respecto del texto del protocolo** (que decía «eliminatoria única»): la fuente oficial dice ida y vuelta; se ha seguido la fuente. La prórroga se simula con las tasas de goles del partido de vuelta divididas entre 3 (30' de 90'). No hay validación retrospectiva del playoff.

