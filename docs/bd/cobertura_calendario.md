# Cobertura del calendario 2026/27 (fase 3)

Informe generado por `src/bd/calendario/informe_calendario.py` (no editar a mano). Tabla `calendario` de `data/bd/futbol.sqlite`, cargada con `python src/bd/calendario/cargar_calendario.py` desde la caché de `python src/bd/calendario/descargar_calendario.py`.

## Fuentes y licencias

| division | fuente | captura_desde | captura_hasta |
|---|---|---|---|
| SP1 | openfootball/espana (1-liga.txt) | 2026-11-15T15:56:36Z | 2026-11-15T15:56:36Z |
| SP2 | TheSportsDB eventsround | 2026-11-15T15:56:37Z | 2026-11-15T16:02:51Z |

- SP1: CC0 1.0 (dominio público), openfootball/espana
- SP2: Dato comunitario de TheSportsDB (API gratuita con clave pública 123); sin licencia abierta explícita, solo uso personal/no comercial

| division | ejemplo_url |
|---|---|
| SP1 | https://raw.githubusercontent.com/openfootball/espana/master/2026-27/1-liga.txt |
| SP2 | https://www.thesportsdb.com/api/v1/json/123/eventsround.php?id=4400&r=1&s=2026-2027 |

- Primera: las horas de openfootball se interpretan como hora de España (Europe/Madrid) y se guardan en UTC; los partidos sin hora quedan con `hora_utc` vacío.
- Segunda: `hora_utc` es el `strTimestamp` de TheSportsDB y `fecha` su `dateEventLocal` (fecha en España).

## Resumen

| division | equipos | partidos | esperado | jornadas | desde | hasta | jugados | programados | aplazados | otros | con_hora | fuente |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SP1 | 20 | 380 | 380 | 38 | 2026-08-15 | 2027-05-30 | 69 | 311 | 0 | 0 | 87 | openfootball/espana (1-liga.txt) |
| SP2 | 22 | 462 | 462 | 42 | 2026-08-14 | 2027-06-06 | 147 | 311 | 3 | 1 | 462 | TheSportsDB eventsround |

## Validaciones

Reglas duras (equipos, partidos = equipos x (equipos - 1), jornadas, cada par local-visitante una vez, cada equipo con la mitad de sus partidos en casa, cada equipo una vez por jornada):

- Todas se cumplen.

### SP1: partidos por equipo

- Equipos: 20; partidos por equipo (mín-máx): 38-38; en casa (mín-máx): 19-19; fuera (mín-máx): 19-19.
- Pares local-visitante que faltan: 0.
- Jornadas incompletas: 0.

### SP2: partidos por equipo

- Equipos: 22; partidos por equipo (mín-máx): 42-42; en casa (mín-máx): 21-21; fuera (mín-máx): 21-21.
- Pares local-visitante que faltan: 0.
- Jornadas incompletas: 0.

## Contraste con los partidos jugados (`partidos`, Football-Data)

| division | jugados_en_partidos | encontrados_en_calendario | sin_calendario | misma_fecha | fecha_distinta | con_marcador_en_fuente | marcador_coincide | marcador_distinto | calendario_no_jugado |
|---|---|---|---|---|---|---|---|---|---|
| SP1 | 119 | 119 | 0 | 102 | 17 | 69 | 69 | 0 | 50 |
| SP2 | 140 | 140 | 0 | 139 | 1 | 140 | 140 | 0 | 0 |

`jugados_en_partidos` = resultados de 2026-27 ya cargados desde Football-Data; `con_marcador_en_fuente` = de ellos, los que la fuente del calendario también trae con marcador.

### Discrepancias (fecha, marcador, estado o ausencia en el calendario)

| division | jornada | local | visitante | fecha_partidos | fecha_calendario | marcador_partidos | marcador_calendario | estado_calendario |
|---|---|---|---|---|---|---|---|---|
| SP1 | 6 | Levante | Ath Bilbao | 2026-10-21 | 2026-10-21 | 3-1 |  | programado |
| SP1 | 8 | Malaga | Espanol | 2026-10-09 | 2026-10-09 | 1-1 |  | programado |
| SP1 | 8 | Alaves | Ath Madrid | 2026-10-10 | 2026-10-10 | 1-2 |  | programado |
| SP1 | 8 | Barcelona | Getafe | 2026-10-10 | 2026-10-10 | 3-0 |  | programado |
| SP1 | 8 | Real Madrid | Villarreal | 2026-10-10 | 2026-10-10 | 1-0 |  | programado |
| SP1 | 8 | Elche | Celta | 2026-10-11 | 2026-10-11 | 0-0 |  | programado |
| SP1 | 8 | Sociedad | La Coruna | 2026-10-11 | 2026-10-11 | 3-2 |  | programado |
| SP1 | 8 | Betis | Osasuna | 2026-10-11 | 2026-10-11 | 5-2 |  | programado |
| SP1 | 8 | Santander | Valencia | 2026-10-11 | 2026-10-11 | 2-2 |  | programado |
| SP1 | 8 | Levante | Sevilla | 2026-10-12 | 2026-10-12 | 3-3 |  | programado |
| SP1 | 9 | La Coruna | Levante | 2026-10-16 | 2026-10-16 | 1-1 |  | programado |
| SP1 | 9 | Espanol | Ath Madrid | 2026-10-17 | 2026-10-17 | 0-1 |  | programado |
| SP1 | 9 | Villarreal | Elche | 2026-10-17 | 2026-10-17 | 0-0 |  | programado |
| SP1 | 9 | Betis | Barcelona | 2026-10-17 | 2026-10-17 | 2-5 |  | programado |
| SP1 | 9 | Valencia | Ath Bilbao | 2026-10-17 | 2026-10-17 | 0-0 |  | programado |
| SP1 | 9 | Osasuna | Santander | 2026-10-18 | 2026-10-18 | 2-0 |  | programado |
| SP1 | 9 | Celta | Alaves | 2026-10-18 | 2026-10-18 | 2-1 |  | programado |
| SP1 | 9 | Malaga | Sociedad | 2026-10-18 | 2026-10-18 | 2-5 |  | programado |
| SP1 | 9 | Real Madrid | Sevilla | 2026-10-18 | 2026-10-18 | 4-1 |  | programado |
| SP1 | 9 | Getafe | Vallecano | 2026-10-19 | 2026-10-19 | 1-1 |  | programado |
| SP1 | 10 | Alaves | Malaga | 2026-10-23 | 2026-10-25 | 1-1 |  | programado |
| SP1 | 10 | Vallecano | Elche | 2026-10-24 | 2026-10-25 | 0-3 |  | programado |
| SP1 | 10 | Santander | Espanol | 2026-10-24 | 2026-10-25 | 2-1 |  | programado |
| SP1 | 10 | Valencia | Villarreal | 2026-10-24 | 2026-10-25 | 1-2 |  | programado |
| SP1 | 10 | Ath Madrid | La Coruna | 2026-10-24 | 2026-10-25 | 1-0 |  | programado |
| SP1 | 10 | Ath Bilbao | Getafe | 2026-10-25 | 2026-10-25 | 4-0 |  | programado |
| SP1 | 10 | Celta | Betis | 2026-10-25 | 2026-10-25 | 0-0 |  | programado |
| SP1 | 10 | Sociedad | Levante | 2026-10-25 | 2026-10-25 | 2-1 |  | programado |
| SP1 | 10 | Barcelona | Real Madrid | 2026-10-25 | 2026-10-25 | 1-2 |  | programado |
| SP1 | 10 | Sevilla | Osasuna | 2026-10-26 | 2026-10-25 | 2-0 |  | programado |
| SP1 | 11 | Villarreal | Espanol | 2026-10-30 | 2026-11-01 | 0-1 |  | programado |
| SP1 | 11 | Levante | Ath Madrid | 2026-10-31 | 2026-11-01 | 0-2 |  | programado |
| SP1 | 11 | Vallecano | Celta | 2026-10-31 | 2026-11-01 | 3-0 |  | programado |
| SP1 | 11 | Betis | Malaga | 2026-10-31 | 2026-11-01 | 2-1 |  | programado |
| SP1 | 11 | Barcelona | Alaves | 2026-10-31 | 2026-11-01 | 6-1 |  | programado |
| SP1 | 11 | Getafe | Sevilla | 2026-11-01 | 2026-11-01 | 3-1 |  | programado |
| SP1 | 11 | Santander | Real Madrid | 2026-11-01 | 2026-11-01 | 0-3 |  | programado |
| SP1 | 11 | Elche | Valencia | 2026-11-01 | 2026-11-01 | 0-1 |  | programado |
| SP1 | 11 | Ath Bilbao | Sociedad | 2026-11-01 | 2026-11-01 | 2-1 |  | programado |
| SP1 | 11 | La Coruna | Osasuna | 2026-11-02 | 2026-11-01 | 2-1 |  | programado |
| SP1 | 12 | Sevilla | Alaves | 2026-11-06 | 2026-11-08 | 0-0 |  | programado |
| SP1 | 12 | Malaga | Santander | 2026-11-07 | 2026-11-08 | 1-2 |  | programado |
| SP1 | 12 | Espanol | La Coruna | 2026-11-07 | 2026-11-08 | 0-0 |  | programado |
| SP1 | 12 | Osasuna | Ath Bilbao | 2026-11-07 | 2026-11-08 | 1-1 |  | programado |
| SP1 | 12 | Valencia | Real Madrid | 2026-11-07 | 2026-11-08 | 0-3 |  | programado |
| SP1 | 12 | Elche | Betis | 2026-11-08 | 2026-11-08 | 0-2 |  | programado |
| SP1 | 12 | Sociedad | Vallecano | 2026-11-08 | 2026-11-08 | 1-0 |  | programado |
| SP1 | 12 | Celta | Levante | 2026-11-08 | 2026-11-08 | 0-0 |  | programado |
| SP1 | 12 | Villarreal | Getafe | 2026-11-08 | 2026-11-08 | 2-0 |  | programado |
| SP1 | 12 | Ath Madrid | Barcelona | 2026-11-08 | 2026-11-08 | 1-2 |  | programado |
| SP2 | 8 | Sabadell | Andorra | 2026-10-04 | 2026-10-03 | 0-0 | 0-0 | jugado |

### Marcados como jugados en la fuente pero sin resultado en `partidos`

| division | jornada | fecha | local | visitante | resultado_fuente |
|---|---|---|---|---|---|
| SP2 | 14 | 2026-11-13 | Leganes | Burgos | 3-1 |
| SP2 | 14 | 2026-11-14 | Oviedo | Girona | 1-2 |
| SP2 | 14 | 2026-11-14 | Valladolid | Castellon | 0-1 |
| SP2 | 14 | 2026-11-14 | Almeria | Andorra | 2-1 |
| SP2 | 14 | 2026-11-14 | Mallorca | Cordoba | 3-3 |
| SP2 | 14 | 2026-11-14 | Sociedad B | Sp Gijon | 2-2 |
| SP2 | 14 | 2026-11-15 | Tenerife | Ceuta | 2-0 |

## Partidos aplazados o fuera de su jornada

Se listan los marcados como aplazados y los de fecha posterior al inicio de la jornada siguiente.

| division | jornada | fecha | local | visitante | estado | inicio_jornada_siguiente |
|---|---|---|---|---|---|---|
| SP1 | 1 | 2026-08-25 | Valencia | Betis | jugado | 2026-08-20 |
| SP1 | 1 | 2026-08-26 | Real Madrid | Sociedad | jugado | 2026-08-20 |
| SP1 | 1 | 2026-08-27 | Celta | Osasuna | jugado | 2026-08-20 |
| SP1 | 1 | 2026-08-27 | Barcelona | Ath Bilbao | jugado | 2026-08-20 |
| SP1 | 5 | 2026-09-11 | Sevilla | Valencia | jugado | 2026-09-03 |
| SP1 | 5 | 2026-09-12 | Santander | Alaves | jugado | 2026-09-03 |
| SP1 | 5 | 2026-09-12 | Osasuna | Espanol | jugado | 2026-09-03 |
| SP1 | 5 | 2026-09-12 | Ath Bilbao | Elche | jugado | 2026-09-03 |
| SP1 | 5 | 2026-09-12 | Real Madrid | Vallecano | jugado | 2026-09-03 |
| SP1 | 5 | 2026-09-13 | Celta | Malaga | jugado | 2026-09-03 |
| SP1 | 5 | 2026-09-13 | Levante | Barcelona | jugado | 2026-09-03 |
| SP1 | 5 | 2026-09-13 | Getafe | La Coruna | jugado | 2026-09-03 |
| SP1 | 5 | 2026-09-13 | Sociedad | Ath Madrid | jugado | 2026-09-03 |
| SP1 | 5 | 2026-09-14 | Villarreal | Betis | jugado | 2026-09-03 |
| SP1 | 6 | 2026-10-21 | Levante | Ath Bilbao | programado | 2026-09-18 |
| SP2 | 13 | 2026-11-06 | Castellon | Eibar | aplazado | 2026-11-13 |
| SP2 | 13 | 2026-11-07 | Granada | Tenerife | aplazado | 2026-11-13 |
| SP2 | 13 | 2026-11-08 | Andorra | Mallorca | aplazado | 2026-11-13 |

## Pendientes para el simulador

Vista `partidos_pendientes` (calendario sin resultado en `partidos`); por división: `SELECT * FROM partidos_pendientes WHERE competicion_id = 'SP1'` o `cargar_calendario.partidos_pendientes(con, 'SP1')`.

| division | pendientes | primera_jornada | desde | hasta |
|---|---|---|---|---|
| SP1 | 261 | 8 | 2026-10-10 | 2027-05-30 |
| SP2 | 322 | 13 | 2026-11-06 | 2027-06-06 |

- Total en calendario: 842; jugados según `partidos`: 259.
