# Cobertura de la Champions League en la base de datos local (fase 2)

Informe generado por `src/bd/champions/informe_champions.py` (no editar a mano). Base: `data/bd/futbol.sqlite`; se recrea con `python src/bd/champions/cargar_champions.py` (después de `python src/bd/cargar.py`, que reconstruye la BD entera y borra estas tablas).

## Resumen

| ambito | partidos | temporadas | primera | ultima | desde | hasta |
|---|---|---|---|---|---|---|
| fase principal | 4127 | 34 | 1992-93 | 2025-26 | 1992-09-16 | 2026-05-30 |
| clasificatoria | 1826 | 26 | 1992-93 | 2025-26 | 1992-08-19 | 2025-08-27 |

- Clubes: 404 (55 países); españoles: 15; enlazados con `equipos`: 15.
- Fuentes y licencia: footballcsv/europe-champions-league (3774 partidos), openfootball/champions-league (2179 partidos). Licencia registrada en cada partido: CC0 1.0 (dominio público).
- `goles_*` es el marcador a los 90 minutos; la prórroga guarda el marcador total tras ella y los penaltis la tanda.
- `local` es el primer club citado por la fuente: en las finales (campo neutral) no implica sede.

## Partidos de la fase principal por temporada frente a lo esperado

Esperado según el formato de la época (justificación en la tabla siguiente).

| temporada | partidos | esperado | diferencia | clasificatoria | fuente_principal |
|---|---|---|---|---|---|
| 1992-93 | 74 | 74 | 0 | 8 | footballcsv |
| 1993-94 | 75 | 75 | 0 | 20 | footballcsv |
| 1994-95 | 61 | 61 | 0 | 16 | footballcsv |
| 1995-96 | 61 | 61 | 0 | 16 | footballcsv |
| 1996-97 | 61 | 61 | 0 | 16 | footballcsv |
| 1997-98 | 85 | 85 | 0 | 62 | footballcsv |
| 1998-99 | 85 | 85 | 0 | 64 | footballcsv |
| 1999-00 | 157 | 157 | 0 | 78 | footballcsv |
| 2000-01 | 157 | 157 | 0 | 80 | footballcsv |
| 2001-02 | 157 | 157 | 0 | 80 | footballcsv |
| 2002-03 | 157 | 157 | 0 | 80 | footballcsv |
| 2003-04 | 125 | 125 | 0 | 80 | footballcsv |
| 2004-05 | 125 | 125 | 0 | 80 | footballcsv |
| 2005-06 | 125 | 125 | 0 | 84 | footballcsv |
| 2006-07 | 125 | 125 | 0 | 82 | footballcsv |
| 2007-08 | 125 | 125 | 0 | 88 | footballcsv |
| 2008-09 | 125 | 125 | 0 | 88 | footballcsv |
| 2009-10 | 125 | 125 | 0 | 88 | footballcsv |
| 2010-11 | 125 | 125 | 0 | 88 | footballcsv |
| 2011-12 | 125 | 125 | 0 | 88 | openfootball |
| 2012-13 | 125 | 125 | 0 | 88 | openfootball |
| 2013-14 | 125 | 125 | 0 | 88 | openfootball |
| 2014-15 | 125 | 125 | 0 | 90 | openfootball |
| 2015-16 | 125 | 125 | 0 | 92 | openfootball |
| 2016-17 | 125 | 125 | 0 | 0 | openfootball |
| 2017-18 | 125 | 125 | 0 | 0 | openfootball |
| 2018-19 | 125 | 125 | 0 | 0 | openfootball |
| 2019-20 | 119 | 119 | 0 | 0 | openfootball |
| 2020-21 | 125 | 125 | 0 | 0 | openfootball |
| 2021-22 | 125 | 125 | 0 | 0 | openfootball |
| 2022-23 | 125 | 125 | 0 | 0 | openfootball |
| 2023-24 | 125 | 125 | 0 | 0 | openfootball |
| 2024-25 | 189 | 189 | 0 | 90 | openfootball |
| 2025-26 | 189 | 189 | 0 | 92 | openfootball |

### Discrepancias de totales

- ninguna: todas las temporadas cuadran con el formato esperado.

### Formatos esperados

| temporadas | n_temporadas | partidos | composicion |
|---|---|---|---|
| 1992-93 | 1 | 74 | Ronda 1 (16 eliminatorias a doble partido = 32, más 1 partido de desempate), Ronda 2 (8 x 2 = 16), 2 grupos de 4 (2 x 12 = 24) y final |
| 1993-94 | 1 | 75 | Ronda 1 (32), Ronda 2 (16), 2 grupos de 4 (24), 2 semifinales a partido único y final |
| 1994-95 a 1996-97 | 3 | 61 | 4 grupos de 4 (4 x 12 = 48), cuartos (4 x 2 = 8), semifinales (2 x 2 = 4) y final |
| 1997-98 a 1998-99 | 2 | 85 | 6 grupos de 4 (6 x 12 = 72), cuartos (8), semifinales (4) y final |
| 1999-00 a 2002-03 | 4 | 157 | primera fase de 8 grupos (96), segunda fase de 4 grupos (48), cuartos (8), semifinales (4) y final |
| 2003-04 a 2023-24 (salvo 2019-20) | 20 | 125 | 8 grupos de 4 (96), octavos (16), cuartos (8), semifinales (4) y final |
| 2019-20 | 1 | 119 | 8 grupos (96), octavos a doble partido (16) y, por la pandemia, cuartos, semifinales y final a partido único (4 + 2 + 1) |
| 2024-25 a 2025-26 | 2 | 189 | fase liga de 36 equipos (144), playoff de acceso (16), octavos (16), cuartos (8), semifinales (4) y final |

### Cobertura de la clasificatoria

- Temporadas con clasificatoria: 26 de 34.
- Sin clasificatoria: 2016-17, 2017-18, 2018-19, 2019-20, 2020-21, 2021-22, 2022-23, 2023-24 (ninguna de las dos fuentes la trae en esas temporadas; footballcsv llega hasta 2015-16 y openfootball solo la publica desde 2024-25).
- Los descansos (HT) de la clasificatoria de footballcsv son siempre 0-0 en la fuente (relleno): no se cargan (quedan NULL).
- Partidos con descanso NULL: 112 de la fase principal (openfootball no da el descanso en algunos partidos).

## Clubes

Clave = nombre normalizado + país (`real madrid|ESP`); los españoles con equivalente en `equipos` usan su clave interna (`Ath Madrid|ESP`) y `equipo_id`. Los alias están en `src/bd/champions/alias_clubes.json`.

### Clubes españoles

| clave | nombre | equipo_id | partidos | primera | ultima |
|---|---|---|---|---|---|
| Real Madrid|ESP | Real Madrid CF | Real Madrid | 347 | 1995-96 | 2025-26 |
| Barcelona|ESP | FC Barcelona | Barcelona | 329 | 1992-93 | 2025-26 |
| Ath Madrid|ESP | Atlético Madrid | Ath Madrid | 157 | 1996-97 | 2025-26 |
| Valencia|ESP | Valencia CF | Valencia | 122 | 1999-00 | 2019-20 |
| Sevilla|ESP | Sevilla FC | Sevilla | 70 | 2007-08 | 2023-24 |
| La Coruna|ESP | Deportivo La Coruna | La Coruna | 62 | 2000-01 | 2004-05 |
| Villarreal|ESP | Villarreal CF | Villarreal | 52 | 2005-06 | 2025-26 |
| Ath Bilbao|ESP | Athletic Club | Ath Bilbao | 24 | 1998-99 | 2025-26 |
| Sociedad|ESP | Real Sociedad | Sociedad | 24 | 2003-04 | 2023-24 |
| Malaga|ESP | Málaga CF | Malaga | 12 | 2012-13 | 2012-13 |
| Celta|ESP | Celta Vigo | Celta | 10 | 2003-04 | 2003-04 |
| Mallorca|ESP | RCD Mallorca | Mallorca | 10 | 1999-00 | 2001-02 |
| Betis|ESP | Real Betis | Betis | 8 | 2005-06 | 2005-06 |
| Girona|ESP | Girona FC | Girona | 8 | 2024-25 | 2024-25 |
| Osasuna|ESP | CA Osasuna | Osasuna | 2 | 2006-07 | 2006-07 |

Clubes españoles sin equivalente en `equipos` (creados solo en `champions_clubes`): ninguno (todos existen en `equipos`).

### Presencia española por temporada (fase principal)

| temporada | partidos_con_club_espanol | clubes_espanoles |
|---|---|---|
| 1992-93 | 4 | 1 |
| 1993-94 | 12 | 1 |
| 1994-95 | 8 | 1 |
| 1995-96 | 8 | 1 |
| 1996-97 | 8 | 1 |
| 1997-98 | 17 | 2 |
| 1998-99 | 20 | 3 |
| 1999-00 | 47 | 3 |
| 2000-01 | 53 | 4 |
| 2001-02 | 51 | 4 |
| 2002-03 | 56 | 4 |
| 2003-04 | 38 | 4 |
| 2004-05 | 28 | 4 |
| 2005-06 | 39 | 4 |
| 2006-07 | 26 | 3 |
| 2007-08 | 34 | 4 |
| 2008-09 | 39 | 4 |
| 2009-10 | 34 | 4 |
| 2010-11 | 31 | 3 |
| 2011-12 | 36 | 4 |
| 2012-13 | 42 | 4 |
| 2013-14 | 39 | 4 |
| 2014-15 | 39 | 4 |
| 2015-16 | 45 | 5 |
| 2016-17 | 41 | 4 |
| 2017-18 | 39 | 4 |
| 2018-19 | 34 | 4 |
| 2019-20 | 34 | 4 |
| 2020-21 | 36 | 4 |
| 2021-22 | 47 | 5 |
| 2022-23 | 30 | 4 |
| 2023-24 | 47 | 5 |
| 2024-25 | 44 | 4 |
| 2025-26 | 56 | 5 |

## Contraste entre fuentes (solape 2011-12 a 2015-16, fase principal)

Se empareja cada partido de openfootball (fuente cargada) con el de footballcsv por clubes y fecha (±1 día, admitiendo local y visitante invertidos) y se comparan FT, descanso, prórroga y penaltis.

| estado | partidos |
|---|---|
| coincide | 585 |
| coincide_sin_ht | 38 |
| discrepa | 2 |

`coincide_sin_ht`: todo coincide salvo que openfootball no trae descanso (footballcsv sí). Total contrastado: 625; partidos del solape en la BD: 625.

### Discrepancias y partidos sin pareja (todos)

| temporada | fecha | local | visitante | estado | detalle |
|---|---|---|---|---|---|
| 2013-14 | 2014-05-24 | Real Madrid CF | Atlético Madrid | discrepa | HT 0-1 vs 0-0 |
| 2014-15 | 2015-06-06 | Juventus | FC Barcelona | discrepa | HT 0-1 vs 0-0; local y visitante invertidos entre fuentes |

### Partidos con local y visitante invertidos entre fuentes

| temporada | fecha | local_openfootball | visitante_openfootball | estado |
|---|---|---|---|---|
| 2011-12 | 2012-05-19 | Bayern München | Chelsea FC | coincide |
| 2012-13 | 2013-05-25 | Borussia Dortmund | Bayern München | coincide |
| 2014-15 | 2015-06-06 | Juventus | FC Barcelona | discrepa |

## Comprobaciones de integridad

- Duplicados (temporada, ámbito, ronda, fecha, local, visitante): 0
- Partidos con un club sin clave en `champions_clubes`: 0
- Clubes sin ningún partido: 0
- Clubes españoles con `equipo_id` que no existe en `equipos`: 0
- Descanso mayor que el marcador final: 0
- Prórroga con menos goles que el marcador a 90 minutos: 0
- Penaltis sin prórroga registrada, o con tanda empatada: 0 (en eliminatorias a doble partido la prórroga del segundo partido no termina empatada: el empate es el global).
- Partidos con prórroga: 96; con penaltis: 48.
- Eliminatorias con más de dos partidos entre los mismos clubes en una ronda (ida/vuelta sin asignar): 0
- Partidos de eliminatoria o clasificatoria sin `ida_vuelta`: 0

## Avisos de las fuentes (líneas sin resultado o no interpretables)

- ninguno: todas las líneas de partido se interpretaron.

## Unificación de clubes: puntos a revisar

Pares de clubes del mismo país con nombre muy parecido que NO se han unido (12); revisar en `alias_clubes.json`:

- ALB: «Dinamo Tirana» (dinamo tirana|ALB) y «KF Tirana» (tirana|ALB)
- ALB: «FK Partizani Tirana» (partizani tirana|ALB) y «KF Tirana» (tirana|ALB)
- AZE: «Baku» (baku|AZE) y «Inter Baku PIK» (inter baku pik|AZE)
- AZE: «Baku» (baku|AZE) y «Neftchi PFC Baku» (neftchi pfc baku|AZE)
- BIH: «FK Sarajevo» (sarajevo|BIH) y «Zeljeznicar Sarajevo» (zeljeznicar sarajevo|BIH)
- CRO: «Dinamo Zagreb» (dinamo zagreb|CRO) y «NK Zagreb» (zagreb|CRO)
- ENG: «Manchester City» (manchester city|ENG) y «Manchester United FC» (manchester united|ENG)
- ISL: «KR Reykjavik» (kr reykjavik|ISL) y «Valur Reykjavik» (valur reykjavik|ISL)
- ISL: «KR Reykjavik» (kr reykjavik|ISL) y «Vikingur Reykjavik» (vikingur reykjavik|ISL)
- KAZ: «Astana-64» (astana 64|KAZ) y «Astana» (astana|KAZ)
- LTU: «FK Kareda Kaunas» (kareda kaunas|LTU) y «FBK Kaunas» (kaunas|LTU)
- SUI: «Grasshoppers Zurich» (grasshoppers zurich|SUI) y «FC Zurich» (zurich|SUI)

Separaciones deliberadas (`no_unir` en el JSON):

- ROU|fcsb y ROU|steaua bucuresti: mismo club en origen, pero la titularidad del nombre/palmares esta en disputa; se dejan separados
- KAZ|astana y KAZ|astana 64: clubes distintos
- MDA|tiraspol y MDA|sheriff: clubes distintos
- AZE|baku e AZE|inter baku pik: clubes distintos

Alias de nombre registrados: 554 (nombres distintos por fuente y país que apuntan a 404 clubes).

## Limitaciones

- Un club que cambia de nombre o se refunda (p. ej. Steaua/FCSB) puede aparecer como dos clubes si no está en `alias_clubes.json`; lo anterior lista los candidatos detectados automáticamente, pero no hay garantía de exhaustividad.
- `hora` solo existe en los partidos de openfootball (hora local de cada sede, como la publica la fuente); no se normaliza a UTC.
- Ida/vuelta: footballcsv la da; en openfootball se deduce por fecha entre los mismos clubes de una ronda (en 2019-20 los octavos se completaron en agosto de 2020).
- Los marcadores se aceptan tal cual salen de las fuentes (CC0, sin contraste oficial con UEFA salvo el solape descrito).
- Esta BD no incluye tarjetas, goleadores, estadios ni asistencia.
