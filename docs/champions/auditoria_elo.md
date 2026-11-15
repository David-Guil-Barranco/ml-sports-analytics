# Auditoría del Elo europeo

Generado por `python -m champions.auditoria_elo` (src/champions/auditoria_elo.py). No editar a mano. Elo auditado: versión 1, ancla 0,4.

El «rating de mercado» sale de las cuotas `Avg` sin margen de 2025-26 y 2026-27 de cada liga, ajustado por liga; solo mide fuerza relativa dentro de la liga (no hay cuotas entre ligas). Se compara con el Elo interno (relativo a la media de la liga).

## 1. Top 25 del Elo actual (clubes activos)

| # | club | liga | Elo efectivo | Elo interno − media liga | desplazamiento de liga | partidos europeos | rating mercado | mercado ÷ pendiente (escala Elo) |
|---|---|---|---|---|---|---|---|---|
| 1 | arsenal | ENG | 2132 | 323 | 196 | 131 | 187 | 323 |
| 2 | bayern munchen | GER | 2110 | 437 | 109 | 210 | 281 | 484 |
| 3 | paris saint germain | FRA | 2075 | 415 | 88 | 153 | 244 | 421 |
| 4 | Barcelona | ESP | 2055 | 365 | 128 | 198 | 229 | 395 |
| 5 | Real Madrid | ESP | 2031 | 341 | 128 | 214 | 203 | 351 |
| 6 | manchester city | ENG | 1995 | 186 | 196 | 149 | 176 | 303 |
| 7 | E0:Brighton | ENG | 1945 | 136 | 196 | 0 | 38 | 65 |
| 8 | liverpool | ENG | 1935 | 126 | 196 | 115 | 125 | 215 |
| 9 | inter | ITA | 1932 | 299 | 43 | 115 | 188 | 324 |
| 10 | borussia dortmund | GER | 1912 | 239 | 109 | 134 | 118 | 204 |
| 11 | aston villa | ENG | 1908 | 100 | 196 | 16 | 28 | 49 |
| 12 | E0:Bournemouth | ENG | 1907 | 98 | 196 | 0 | 6 | 11 |
| 13 | Ath Madrid | ESP | 1882 | 192 | 128 | 153 | 120 | 207 |
| 14 | roma | ITA | 1855 | 222 | 43 | 54 | 106 | 182 |
| 15 | como | ITA | 1855 | 222 | 43 | 4 | 93 | 161 |
| 16 | E0:Brentford | ENG | 1855 | 46 | 196 | 0 | 7 | 13 |
| 17 | Betis | ESP | 1853 | 164 | 128 | 4 | 33 | 57 |
| 18 | sporting cp | POR | 1853 | 364 | -83 | 72 | 232 | 400 |
| 19 | sl benfica | POR | 1851 | 362 | -83 | 126 | 236 | 407 |
| 20 | brugge | BEL | 1851 | 362 | -75 | 74 | 170 | 292 |
| 21 | manchester united | ENG | 1843 | 34 | 196 | 110 | 69 | 119 |
| 22 | chelsea | ENG | 1832 | 23 | 196 | 136 | 93 | 160 |
| 23 | everton | ENG | 1825 | 16 | 196 | 0 | -15 | -26 |
| 24 | porto | POR | 1825 | 336 | -83 | 118 | 213 | 367 |
| 25 | bayer 04 leverkusen | GER | 1822 | 149 | 109 | 76 | 84 | 146 |

Desplazamientos de liga (suman al Elo interno): ENG 196, ESP 128, GER 109, FRA 88, OTRA 56, ITA 43, BEL -75, NED -80, POR -83, TUR -120, GRE -154, SCO -169.

## 2. (a) Ancla entre ligas: ¿Inglaterra y Alemania sobrevaloradas?

Rendimiento en la Champions 2018/19-2025/26 de los clubes de cada liga frente a lo que esperaba el Elo (walk-forward; puntos esperados y reales por partido, victoria 1, empate 0,5). Un valor real por debajo del esperado indicaría liga sobrevalorada.

| liga | partidos de clubes | esperado | real | real − esperado |
|---|---|---|---|---|
| BEL | 74 | 32,1 % | 36,5 % | 4,4 pp |
| ENG | 350 | 63,9 % | 65,7 % | 1,8 pp |
| ESP | 332 | 57,3 % | 56,9 % | -0,4 pp |
| FRA | 183 | 48,4 % | 51,4 % | 3,0 pp |
| GER | 306 | 56,4 % | 57,2 % | 0,8 pp |
| ITA | 283 | 55,8 % | 54,9 % | -0,8 pp |
| NED | 98 | 46,4 % | 48,0 % | 1,5 pp |
| OTRA | 376 | 29,9 % | 28,6 % | -1,3 pp |
| POR | 144 | 48,4 % | 49,7 % | 1,2 pp |
| TUR | 42 | 38,1 % | 26,2 % | -11,9 pp |

| liga | clubes activos | media Elo interno | media Elo efectivo |
|---|---|---|---|
| ENG | 23 | 1613 | 1809 |
| ESP | 23 | 1561 | 1690 |
| GER | 21 | 1564 | 1673 |
| FRA | 20 | 1572 | 1659 |
| ITA | 23 | 1590 | 1633 |
| POR | 20 | 1572 | 1489 |
| BEL | 19 | 1564 | 1489 |
| TUR | 21 | 1585 | 1465 |
| NED | 21 | 1517 | 1437 |
| GRE | 16 | 1573 | 1419 |
| SCO | 13 | 1494 | 1326 |

## 3. Elo frente a mercado dentro de cada liga

| liga | clubes | correlación | desv. típica mercado | desv. típica Elo | pendiente mercado/Elo |
|---|---|---|---|---|---|
| BEL | 19 | 0,917 | 74 | 147 | 0,46 |
| ENG | 23 | 0,905 | 90 | 128 | 0,64 |
| ESP | 23 | 0,950 | 86 | 144 | 0,56 |
| FRA | 20 | 0,954 | 89 | 151 | 0,56 |
| GER | 21 | 0,944 | 89 | 150 | 0,56 |
| GRE | 16 | 0,955 | 118 | 169 | 0,67 |
| ITA | 23 | 0,922 | 91 | 151 | 0,55 |
| NED | 21 | 0,959 | 101 | 157 | 0,61 |
| POR | 20 | 0,953 | 111 | 173 | 0,61 |
| SCO | 13 | 0,922 | 91 | 145 | 0,58 |
| TUR | 21 | 0,950 | 80 | 134 | 0,56 |

Global: 220 clubes, correlación 0,938, pendiente 0,58. La pendiente < 1 es sobre todo escala (el multiplicador de margen estira el Elo y el ajuste de p lo compensa), no un error de orden; lo relevante son los residuos y la deriva.

Clubes destacados (Elo × pendiente = Elo interno − media de la liga, llevado a la escala del mercado):

| club | mercado | Elo × pendiente | residuo (mercado − Elo × pendiente) |
|---|---|---|---|
| arsenal | 187 | 187 | 0 |
| bayern munchen | 281 | 254 | 27 |
| paris saint germain | 244 | 241 | 3 |
| Barcelona | 229 | 212 | 17 |
| Real Madrid | 203 | 198 | 6 |
| manchester city | 176 | 108 | 68 |
| liverpool | 125 | 73 | 52 |
| inter | 188 | 173 | 15 |
| borussia dortmund | 118 | 139 | -21 |
| Ath Madrid | 120 | 111 | 9 |
| sporting cp | 232 | 211 | 21 |
| sl benfica | 236 | 210 | 26 |

Mayores residuos absolutos (el Elo sobrevalora si el residuo es negativo):

| club | liga | mercado | Elo × pendiente | residuo |
|---|---|---|---|---|
| Lommel SK | BEL | -92 | -2 | -90 |
| chelsea | ENG | 93 | 14 | 79 |
| Elversberg | GER | -81 | -4 | -77 |
| Dundee | SCO | -96 | -25 | -71 |
| ss lazio | ITA | 24 | 95 | -71 |
| Arouca | POR | -58 | 12 | -70 |
| manchester city | ENG | 176 | 108 | 68 |
| Kalamata | GRE | -88 | -23 | -65 |
| Coventry | ENG | -104 | -41 | -63 |
| Betis | ESP | 33 | 95 | -62 |

## 4. (b)(c)(d) Dispersión del Elo interno al empezar cada temporada frente al mercado de esa temporada

| temporada | clubes | desv. típica mercado | desv. típica Elo (inicio de temporada) | pendiente | correlación |
|---|---|---|---|---|---|
| 2013-14 | 169 | 93 | 117 | 0,72 | 0,900 |
| 2014-15 | 169 | 91 | 122 | 0,68 | 0,903 |
| 2015-16 | 169 | 92 | 121 | 0,69 | 0,905 |
| 2016-17 | 170 | 98 | 122 | 0,72 | 0,890 |
| 2017-18 | 171 | 104 | 132 | 0,71 | 0,907 |
| 2018-19 | 170 | 100 | 130 | 0,71 | 0,915 |
| 2019-20 | 168 | 98 | 127 | 0,70 | 0,903 |
| 2020-21 | 176 | 93 | 128 | 0,66 | 0,902 |
| 2021-22 | 171 | 93 | 128 | 0,67 | 0,919 |
| 2022-23 | 171 | 95 | 131 | 0,67 | 0,916 |
| 2023-24 | 168 | 98 | 133 | 0,66 | 0,899 |
| 2024-25 | 165 | 96 | 139 | 0,64 | 0,921 |
| 2025-26 | 164 | 90 | 133 | 0,61 | 0,909 |

Multiplicador de margen medio en partidos de liga: 1,74; K efectivo medio = 27,8 (K nominal 16). Si la desviación típica del Elo crece con los años mientras la del mercado se mantiene, el Elo no regresa a la media entre temporadas. Los candidatos de `docs/protocolo_elo_europeo_v2.md` (regresión, K, margen) se evalúan con partidos de Champions, no con este diagnóstico.

## 5. (e) Clubes sin liga en Football-Data

Desplazamiento de la pseudo-liga «sin liga»: inicial -60, actual 56. La tabla incluye 203 clubes históricos sin liga (la mayoría ya no juega en Europa); los 15 de mayor Elo, con su número de partidos europeos, son: kobenhavn 1744 (70), basel 1743 (72), shakhtar donetsk 1733 (114), bodo glimt 1726 (24), cska moskva 1710 (58), dinamo zagreb 1697 (88), zenit st petersburg 1681 (72), dinamo kiev 1675 (68), monaco 1666 (20), sparta praha 1652 (32), qarabag 1649 (36), paphos 1648 (14), viktoria plzen 1644 (42), cfr cluj 1641 (22), rb salzburg 1635 (70).

## 6. (f) Modelo de partido: Elo → p, localía y fiabilidad

Ajuste actual p(1X2) = f(diferencia de Elo / 400): a1 0,739, b1 1,325, a2 0,202, b2 -1,115 (referencia X). La localía de 55 puntos está dentro de la diferencia de Elo y el ajuste añade su propio sesgo local (a1, a2).

Fiabilidad del resultado más probable (walk-forward 2009/10-2025/26, partidos de la fase principal):

| grupo de p máxima | partidos | p media | frecuencia real |
|---|---|---|---|
| (0.349, 0.43] | 375 | 40,0 % | 37,1 % |
| (0.43, 0.488] | 374 | 45,9 % | 45,5 % |
| (0.488, 0.544] | 375 | 51,5 % | 55,2 % |
| (0.544, 0.62] | 374 | 58,0 % | 61,2 % |
| (0.62, 0.717] | 374 | 66,8 % | 67,9 % |
| (0.717, 0.941] | 375 | 78,6 % | 79,2 % |

Las p de un partido no incorporan la plantilla actual (lesiones, fichajes, entrenador): el Elo solo conoce resultados pasados; es una limitación sin dato histórico con el que medirla.

