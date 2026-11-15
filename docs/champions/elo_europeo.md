# Elo europeo propio: ajuste del ancla y evaluación en la Champions

Informe generado por `python -m champions.entrenar` (src/champions/entrenar.py). No editar a mano.

Rejilla del único parámetro (`ancla`, fija): 0.0, 0.02, 0.05, 0.1, 0.2, 0.4, 0.7, 1.0. Selección 2009-10 a 2022-23; confirmación 2023-24 a 2025-26 con el valor elegido, sin tocarlo.

Nota de proceso: la rejilla inicial llegaba a 0,4 y el óptimo de la selección estaba en el borde; se amplió una vez (0,7 y 1,0). Antes de ampliarla ya se había visto la métrica de confirmación del valor 0,4; la decisión de ampliar se tomó por el borde de la selección, no por la confirmación.

## Log loss de los partidos de Champions (fase principal) con el Elo frente a frecuencias base, walk-forward

| ancla | log loss Elo (selección) | log loss frecuencias (selección) | Δ |
|---|---|---|---|
| 0.0 | 0,9545 | 1,0514 | -0,0969 |
| 0.02 | 0,9509 | 1,0514 | -0,1006 |
| 0.05 | 0,9465 | 1,0514 | -0,1049 |
| 0.1 | 0,9415 | 1,0514 | -0,1100 |
| 0.2 | 0,9359 | 1,0514 | -0,1155 |
| 0.4 | 0,9325 | 1,0514 | -0,1190 |
| 0.7 | 0,9325 | 1,0514 | -0,1189 |
| 1.0 | 0,9340 | 1,0514 | -0,1174 |

Ancla elegida con la selección: **0.4**.

| periodo | partidos | log loss Elo | log loss frecuencias | Δ | temporadas con mejora | acierto Elo | acierto frecuencias |
|---|---|---|---|---|---|---|---|
| selección | 1744 | 0,9325 | 1,0514 | -0,1190 | 14/14 | 57,6 % | 47,0 % |
| confirmación (ciega) | 503 | 0,9210 | 1,0236 | -0,1026 | 3/3 | 58,1 % | 49,9 % |

Δ negativo = el Elo mejora a las frecuencias. La p(1X2) se calibra para cada temporada solo con partidos europeos de temporadas anteriores (desde 2008/09).

## Clubes sin liga

Clubes en la tabla de Elo tratados como «sin liga» (solo se mueven con partidos europeos): 203. Su Elo es más incierto: parten 60 puntos por debajo de la media de las ligas y no tienen partidos de liga que los corrijan.

## Elo efectivo actual, 15 primeros clubes

| club | Elo | liga | partidos europeos |
|---|---|---|---|
| arsenal|ENG | 2132 | ENG | 131 |
| bayern munchen|GER | 2110 | GER | 210 |
| paris saint germain|FRA | 2075 | FRA | 153 |
| Barcelona|ESP | 2055 | ESP | 198 |
| Real Madrid|ESP | 2031 | ESP | 214 |
| manchester city|ENG | 1995 | ENG | 149 |
| E0:Brighton | 1945 | ENG | 0 |
| liverpool|ENG | 1935 | ENG | 115 |
| inter|ITA | 1932 | ITA | 115 |
| borussia dortmund|GER | 1912 | GER | 134 |
| aston villa|ENG | 1908 | ENG | 16 |
| E0:Bournemouth | 1907 | ENG | 0 |
| Ath Madrid|ESP | 1882 | ESP | 153 |
| roma|ITA | 1855 | ITA | 54 |
| como|ITA | 1855 | ITA | 4 |
