# Histórico del % del público (SELAE): cobertura y calidad

Generado por `src/quiniela/historico_publico.py` (no editar a mano). Fuente: API `estadisticas` de SELAE, % enteros por signo, 'acumulados hasta el día' de la fecha de actualización; listado de sorteos: `buscadorSorteos`. Datos en `data/quiniela/publico/historico_selae_estadisticas.csv`.

Sorteos del listado: 1073. Con los 14 partidos con % **válidos**: 829 (77.3%). Filas partido con datos de la API: 11,998; válidas: 10,673.

**Regla de validez** (columna `valida` del CSV; `motivo_exclusion` dice por qué se descarta una fila): datos presentes, suma 100±1, fecha de la foto a ≤ 2 días del día del sorteo y, si existe el TXT oficial, % que no difieran de él en más de 1 punto. La API devuelve en bastantes jornadas la foto de otra temporada (hasta 716 días de diferencia) o de meses después: esas filas no sirven para saber qué sabía el público antes del cierre. De 2009/10 a 2011/12 la API no devuelve nada y 2012/13 es casi todo vacío. Una foto 1-2 días posterior al sorteo se acepta (el público casi no cambia) pero queda anotada en `foto_dias_antes_sorteo` (negativo = posterior).

## Cobertura por temporada

| Temporada | Sorteos | Con 14 filas válidas | Sin datos API | Filas con datos | Filas válidas | Excluidas: suma | Excluidas: foto lejana | Excluidas: ≠ TXT |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 09-10 | 61 | 0 | 61 | 0 | 0 | 0 | 0 | 0 |
| 10-11 | 59 | 0 | 59 | 0 | 0 | 0 | 0 | 0 |
| 11-12 | 55 | 0 | 55 | 0 | 0 | 0 | 0 | 0 |
| 12-13 | 51 | 0 | 38 | 182 | 0 | 0 | 182 | 0 |
| 13-14 | 54 | 44 | 5 | 686 | 616 | 0 | 70 | 0 |
| 14-15 | 52 | 34 | 1 | 714 | 487 | 0 | 210 | 17 |
| 15-16 | 68 | 45 | 3 | 910 | 684 | 0 | 154 | 72 |
| 16-17 | 67 | 55 | 2 | 910 | 786 | 0 | 112 | 12 |
| 17-18 | 67 | 56 | 1 | 924 | 813 | 0 | 70 | 41 |
| 18-19 | 67 | 61 | 1 | 952 | 859 | 28 | 28 | 37 |
| 19-20 | 55 | 49 | 4 | 714 | 688 | 0 | 0 | 26 |
| 20-21 | 61 | 58 | 0 | 938 | 812 | 14 | 112 | 0 |
| 21-22 | 67 | 67 | 0 | 966 | 938 | 0 | 28 | 0 |
| 22-23 | 69 | 69 | 0 | 980 | 966 | 0 | 14 | 0 |
| 23-24 | 70 | 69 | 0 | 994 | 966 | 14 | 14 | 0 |
| 24-25 | 74 | 74 | 0 | 1064 | 1036 | 0 | 28 | 0 |
| 25-26 | 76 | 73 | 0 | 1064 | 1022 | 14 | 28 | 0 |

## Contraste con los TXT oficiales de pronósticos

Jornadas con TXT contrastable: 319; filas comparadas: 4,494.

| Comprobación | Igual | Similar / ±1 | Distinto |
|---|---:|---:|---:|
| Equipos (API sorteo vs TXT) | 4282 | 165 | 47 |
| % por signo (API vs TXT), todas las filas | 3607 | 115 | 772 |
| % por signo, solo filas con foto a ≤ 2 días del sorteo | 3593 | 108 | 219 |

Filas discordantes con foto cercana al sorteo (primeras 25):

| Temporada | Jornada | n | Partido | Equipos | % |
|---|---:|---:|---|---|---|
| 14-15 | 24 | 1 | Olympiacos - Malmö | igual | distinto |
| 14-15 | 24 | 2 | Juventus - At. Madrid | igual | distinto |
| 14-15 | 24 | 4 | Mónaco - Zenit | igual | distinto |
| 14-15 | 24 | 5 | Benfica - Leverkusen | igual | distinto |
| 14-15 | 24 | 6 | Galatasaray - Arsenal | igual | distinto |
| 14-15 | 24 | 7 | Dortmund - Anderlecht | igual | distinto |
| 14-15 | 24 | 9 | Bayern - Cska Moskva | igual | distinto |
| 14-15 | 24 | 10 | Barcelona - Psg | igual | distinto |
| 14-15 | 24 | 11 | Ajax - Apoel | igual | distinto |
| 14-15 | 24 | 12 | Chelsea - Sporting Portugal | igual | distinto |
| 14-15 | 24 | 14 | Athletic Club - Bate | igual | distinto |
| 14-15 | 14 | 3 | Espanyol - Deportivo | igual | distinto |
| 14-15 | 14 | 7 | Eibar - Granada | igual | distinto |
| 14-15 | 14 | 8 | Málaga - Rayo Vallecano | igual | distinto |
| 14-15 | 14 | 9 | Sporting - Osasuna | igual | distinto |
| 14-15 | 14 | 10 | Betis - Recreativo | igual | distinto |
| 14-15 | 14 | 14 | Girona - Mirandés | igual | distinto |
| 15-16 | 47 | 1 | Hungría - Croacia | igual | distinto |
| 15-16 | 47 | 2 | Polonia - Finlandia | igual | distinto |
| 15-16 | 47 | 3 | Alemania - Inglaterra | igual | distinto |
| 15-16 | 47 | 7 | Huesca - Athletic Club B | igual | distinto |
| 15-16 | 47 | 11 | Mirandés - Valladolid | igual | distinto |
| 15-16 | 44 | 2 | Getafe - Sevilla | igual | distinto |
| 15-16 | 44 | 3 | Villarreal - Las Palmas | igual | distinto |
| 15-16 | 44 | 4 | R. Sociedad - Levante | igual | distinto |

## Filas con suma fuera de 100±1

70 de 11,998 (0.58%).

| Temporada | Jornada | n | % 1/X/2 | Suma |
|---|---:|---:|---|---:|
| 18-19 | 2 | 1 | 44.0/33.0/41.0 | 118.0 |
| 18-19 | 2 | 2 | 26.0/29.0/90.0 | 145.0 |
| 18-19 | 2 | 3 | 41.0/32.0/52.0 | 125.0 |
| 18-19 | 2 | 4 | 66.0/31.0/26.0 | 123.0 |
| 18-19 | 2 | 5 | 26.0/29.0/85.0 | 140.0 |
| 18-19 | 2 | 6 | 85.0/31.0/25.0 | 141.0 |
| 18-19 | 2 | 7 | 73.0/22.0/10.0 | 105.0 |
| 18-19 | 2 | 8 | 35.0/32.0/47.0 | 114.0 |
| 18-19 | 2 | 9 | 45.0/34.0/42.0 | 121.0 |
| 18-19 | 2 | 10 | 75.0/20.0/11.0 | 106.0 |
| 18-19 | 2 | 11 | 40.0/34.0/54.0 | 128.0 |
| 18-19 | 2 | 12 | 74.0/29.0/21.0 | 124.0 |
| 18-19 | 2 | 13 | 62.0/32.0/31.0 | 125.0 |
| 18-19 | 2 | 14 | 62.0/35.0/30.0 | 127.0 |
| 18-19 | 1 | 1 | 50.0/29.0/66.0 | 145.0 |
| 18-19 | 1 | 2 | 68.0/26.0/16.0 | 110.0 |
| 18-19 | 1 | 3 | 93.0/16.0/9.0 | 118.0 |
| 18-19 | 1 | 4 | 64.0/31.0/16.0 | 111.0 |
| 18-19 | 1 | 5 | 47.0/32.0/63.0 | 142.0 |
| 18-19 | 1 | 6 | 28.0/31.0/46.0 | 105.0 |
| 18-19 | 1 | 7 | 73.0/31.0/38.0 | 142.0 |
| 18-19 | 1 | 8 | 43.0/34.0/40.0 | 117.0 |
| 18-19 | 1 | 9 | 67.0/35.0/30.0 | 132.0 |
| 18-19 | 1 | 10 | 77.0/32.0/38.0 | 147.0 |
| 18-19 | 1 | 11 | 77.0/34.0/18.0 | 129.0 |

## Sorteos sin los 14 partidos con %

319 sorteos: 09-10 j1, 09-10 j2, 09-10 j3, 09-10 j4, 09-10 j5, 09-10 j6, 09-10 j7, 09-10 j8, 09-10 j9, 09-10 j10, 09-10 j11, 09-10 j12, 09-10 j13, 09-10 j14, 09-10 j15, 09-10 j16, 09-10 j17, 09-10 j18, 09-10 j19, 09-10 j20, 09-10 j21, 09-10 j22, 09-10 j23, 09-10 j24, 09-10 j25, 09-10 j26, 09-10 j27, 09-10 j28, 09-10 j29, 09-10 j30, 09-10 j31, 09-10 j32, 09-10 j33, 09-10 j34, 09-10 j35, 09-10 j36, 09-10 j37, 09-10 j38, 09-10 j39, 09-10 j40, 09-10 j41, 09-10 j42, 09-10 j43, 09-10 j44, 09-10 j45, 09-10 j46, 09-10 j47, 09-10 j48, 09-10 j49, 09-10 j50, 09-10 j51, 09-10 j52, 09-10 j53, 09-10 j54, 09-10 j55, 09-10 j56, 09-10 j57, 09-10 j58, 09-10 j59, 09-10 j60 ....
