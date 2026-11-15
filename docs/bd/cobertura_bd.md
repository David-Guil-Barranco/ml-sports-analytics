# Cobertura de la base de datos local (fase 1)

Informe generado por `src/bd/informe.py` (no editar a mano). Base: `data/bd/futbol.sqlite`, recreable con `python src/bd/cargar.py`.

## Resumen

| division | partidos | temporadas | primera | ultima | desde | hasta |
|---|---|---|---|---|---|---|
| SP1 | 12823 | 34 | 1993-94 | 2026-27 | 1993-09-05 | 2026-11-08 |
| SP2 | 13918 | 31 | 1996-97 | 2026-27 | 1996-08-31 | 2026-11-09 |

- Equipos con clave interna: 96; alias: 197.
- Partidos con alguna cuota: 22060; filas de cuotas: 242818.
- Partidos con estadísticas (tiros, córners, faltas, tarjetas o xG): 12376.
- Fuente única: Football-Data.co.uk. Licencia registrada en cada partido: Sin licencia explícita; datos de libre descarga para uso no comercial, citando la fuente (https://www.football-data.co.uk/data.php)
- La jornada (`jornada_aprox`) es aproximada porque Football-Data no da el número de jornada.

## Partidos por temporada frente a lo esperado

Esperado = equipos x (equipos - 1), con los equipos distintos de la temporada. La temporada en curso (2026-27) está incompleta y no cuenta como discrepancia.

| competicion | temporada | equipos | partidos | esperado | diferencia | desde | hasta |
|---|---|---|---|---|---|---|---|
| SP1 | 1993-94 | 20 | 380 | 380 | 0 | 1993-09-05 | 1994-05-15 |
| SP1 | 1994-95 | 20 | 380 | 380 | 0 | 1994-09-03 | 1995-06-18 |
| SP1 | 1995-96 | 22 | 462 | 462 | 0 | 1995-09-02 | 1996-05-26 |
| SP1 | 1996-97 | 22 | 462 | 462 | 0 | 1996-08-31 | 1997-06-23 |
| SP1 | 1997-98 | 20 | 380 | 380 | 0 | 1997-08-30 | 1998-05-16 |
| SP1 | 1998-99 | 20 | 380 | 380 | 0 | 1998-08-29 | 1999-06-20 |
| SP1 | 1999-00 | 20 | 380 | 380 | 0 | 1999-08-21 | 2000-05-20 |
| SP1 | 2000-01 | 20 | 380 | 380 | 0 | 2000-09-09 | 2001-06-17 |
| SP1 | 2001-02 | 20 | 380 | 380 | 0 | 2001-08-25 | 2002-05-11 |
| SP1 | 2002-03 | 20 | 380 | 380 | 0 | 2002-08-31 | 2003-06-22 |
| SP1 | 2003-04 | 20 | 380 | 380 | 0 | 2003-08-30 | 2004-05-23 |
| SP1 | 2004-05 | 20 | 380 | 380 | 0 | 2004-08-28 | 2005-05-29 |
| SP1 | 2005-06 | 20 | 380 | 380 | 0 | 2005-08-27 | 2006-05-20 |
| SP1 | 2006-07 | 20 | 380 | 380 | 0 | 2006-08-26 | 2007-06-17 |
| SP1 | 2007-08 | 20 | 380 | 380 | 0 | 2007-08-25 | 2008-05-18 |
| SP1 | 2008-09 | 20 | 380 | 380 | 0 | 2008-08-30 | 2009-05-31 |
| SP1 | 2009-10 | 20 | 380 | 380 | 0 | 2009-08-29 | 2010-05-16 |
| SP1 | 2010-11 | 20 | 380 | 380 | 0 | 2010-08-28 | 2011-05-21 |
| SP1 | 2011-12 | 20 | 380 | 380 | 0 | 2011-08-27 | 2012-05-13 |
| SP1 | 2012-13 | 20 | 380 | 380 | 0 | 2012-08-18 | 2013-06-01 |
| SP1 | 2013-14 | 20 | 380 | 380 | 0 | 2013-08-17 | 2014-05-18 |
| SP1 | 2014-15 | 20 | 380 | 380 | 0 | 2014-08-23 | 2015-05-23 |
| SP1 | 2015-16 | 20 | 380 | 380 | 0 | 2015-08-21 | 2016-05-15 |
| SP1 | 2016-17 | 20 | 380 | 380 | 0 | 2016-08-19 | 2017-05-21 |
| SP1 | 2017-18 | 20 | 380 | 380 | 0 | 2017-08-18 | 2018-05-20 |
| SP1 | 2018-19 | 20 | 380 | 380 | 0 | 2018-08-17 | 2019-05-19 |
| SP1 | 2019-20 | 20 | 380 | 380 | 0 | 2019-08-16 | 2020-07-19 |
| SP1 | 2020-21 | 20 | 380 | 380 | 0 | 2020-09-12 | 2021-05-23 |
| SP1 | 2021-22 | 20 | 380 | 380 | 0 | 2021-08-13 | 2022-05-22 |
| SP1 | 2022-23 | 20 | 380 | 380 | 0 | 2022-08-12 | 2023-06-04 |
| SP1 | 2023-24 | 20 | 380 | 380 | 0 | 2023-08-11 | 2024-05-26 |
| SP1 | 2024-25 | 20 | 380 | 380 | 0 | 2024-08-15 | 2025-05-25 |
| SP1 | 2025-26 | 20 | 380 | 380 | 0 | 2025-08-15 | 2026-05-24 |
| SP1 | 2026-27 | 20 | 119 | 380 |  | 2026-08-15 | 2026-11-08 |
| SP2 | 1996-97 | 20 | 380 | 380 | 0 | 1996-08-31 | 1997-06-15 |
| SP2 | 1997-98 | 22 | 462 | 462 | 0 | 1997-08-30 | 1998-05-16 |
| SP2 | 1998-99 | 22 | 462 | 462 | 0 | 1998-08-29 | 1999-06-20 |
| SP2 | 1999-00 | 22 | 462 | 462 | 0 | 1999-08-22 | 2000-06-04 |
| SP2 | 2000-01 | 22 | 462 | 462 | 0 | 2000-09-02 | 2001-06-17 |
| SP2 | 2001-02 | 22 | 462 | 462 | 0 | 2001-08-25 | 2002-05-25 |
| SP2 | 2002-03 | 22 | 462 | 462 | 0 | 2002-08-31 | 2003-06-29 |
| SP2 | 2003-04 | 22 | 462 | 462 | 0 | 2003-08-30 | 2004-06-19 |
| SP2 | 2004-05 | 22 | 462 | 462 | 0 | 2004-08-28 | 2005-06-18 |
| SP2 | 2005-06 | 22 | 462 | 462 | 0 | 2005-08-27 | 2006-06-18 |
| SP2 | 2006-07 | 22 | 462 | 462 | 0 | 2006-08-26 | 2007-06-17 |
| SP2 | 2007-08 | 22 | 462 | 462 | 0 | 2007-08-25 | 2008-06-15 |
| SP2 | 2008-09 | 22 | 462 | 462 | 0 | 2008-08-30 | 2009-06-21 |
| SP2 | 2009-10 | 22 | 462 | 462 | 0 | 2009-08-29 | 2010-06-19 |
| SP2 | 2010-11 | 22 | 462 | 462 | 0 | 2010-08-27 | 2011-06-04 |
| SP2 | 2011-12 | 22 | 462 | 462 | 0 | 2011-08-26 | 2012-06-03 |
| SP2 | 2012-13 | 22 | 462 | 462 | 0 | 2012-08-17 | 2013-06-09 |
| SP2 | 2013-14 | 22 | 462 | 462 | 0 | 2013-08-16 | 2014-06-08 |
| SP2 | 2014-15 | 22 | 462 | 462 | 0 | 2014-08-23 | 2015-06-07 |
| SP2 | 2015-16 | 22 | 462 | 462 | 0 | 2015-08-22 | 2016-06-04 |
| SP2 | 2016-17 | 22 | 462 | 462 | 0 | 2016-08-19 | 2017-06-11 |
| SP2 | 2017-18 | 22 | 462 | 462 | 0 | 2017-08-18 | 2018-06-02 |
| SP2 | 2018-19 | 22 | 462 | 462 | 0 | 2018-08-17 | 2019-06-09 |
| SP2 | 2019-20 | 22 | 462 | 462 | 0 | 2019-08-17 | 2020-08-07 |
| SP2 | 2020-21 | 22 | 462 | 462 | 0 | 2020-09-12 | 2021-05-30 |
| SP2 | 2021-22 | 22 | 462 | 462 | 0 | 2021-08-13 | 2022-05-29 |
| SP2 | 2022-23 | 22 | 462 | 462 | 0 | 2022-08-12 | 2023-05-28 |
| SP2 | 2023-24 | 22 | 462 | 462 | 0 | 2023-08-11 | 2024-06-02 |
| SP2 | 2024-25 | 22 | 462 | 462 | 0 | 2024-08-15 | 2025-06-01 |
| SP2 | 2025-26 | 22 | 462 | 462 | 0 | 2025-08-15 | 2026-05-31 |
| SP2 | 2026-27 | 22 | 140 | 462 |  | 2026-08-14 | 2026-11-09 |

### Discrepancias de totales

- ninguna: todas las temporadas completas cuadran con equipos x (equipos - 1).

## Comprobaciones de integridad

- Duplicados (competición, temporada, fecha, local, visitante): 0
- Resultado (FTR de la fuente) incoherente con los goles: 0
- Problemas de claves de equipo: 0
- Equipos con nº de partidos local/visitante distinto de n-1 en temporadas completas: 0

## Filas de los CSV no cargadas (incidencias de carga)

- Ninguna: todas las filas no vacías de los CSV se cargaron.

## Cruce con el histórico que usa el proyecto (2009/10-2025/26)

Se usa `data/laliga/evaluacion_sp1_sp2_walk_forward.csv` (versionado; `matches` = partidos evaluados por el walk-forward) para los totales por temporada, y `data/laliga/predicciones_sp1_sp2_walk_forward.csv` (una fila por partido; regenerable, no versionado) para el cruce partido a partido por (fecha, división, local, visitante). Son los dos archivos que salen del mismo cargador que alimenta a v1/v2. 2008/09 no aparece porque solo se usa como calentamiento del Elo.

- Combinaciones división-temporada comparadas: 34; con diferencia de nº de partidos: 0.

- Partidos del proyecto: 14314; en la BD (mismo rango): 14314.
- Solo en el proyecto: 0; solo en la BD: 0; nombres del proyecto sin clave en la BD: 0.

## Cobertura de cuotas y estadísticas por temporada

| temporada | partidos | con_cuota | con_cuota_cierre | con_estadisticas |
|---|---|---|---|---|
| 1993-94 | 380 | 0 | 0 | 0 |
| 1994-95 | 380 | 0 | 0 | 0 |
| 1995-96 | 462 | 0 | 0 | 0 |
| 1996-97 | 842 | 0 | 0 | 0 |
| 1997-98 | 842 | 0 | 0 | 0 |
| 1998-99 | 842 | 0 | 0 | 0 |
| 1999-00 | 842 | 0 | 0 | 0 |
| 2000-01 | 842 | 800 | 0 | 0 |
| 2001-02 | 842 | 826 | 0 | 0 |
| 2002-03 | 842 | 830 | 0 | 0 |
| 2003-04 | 842 | 842 | 0 | 0 |
| 2004-05 | 842 | 842 | 0 | 0 |
| 2005-06 | 842 | 842 | 0 | 380 |
| 2006-07 | 842 | 842 | 0 | 380 |
| 2007-08 | 842 | 842 | 0 | 380 |
| 2008-09 | 842 | 842 | 0 | 380 |
| 2009-10 | 842 | 842 | 0 | 380 |
| 2010-11 | 842 | 842 | 0 | 380 |
| 2011-12 | 842 | 842 | 0 | 380 |
| 2012-13 | 842 | 842 | 840 | 380 |
| 2013-14 | 842 | 842 | 841 | 380 |
| 2014-15 | 842 | 842 | 842 | 380 |
| 2015-16 | 842 | 842 | 841 | 380 |
| 2016-17 | 842 | 842 | 837 | 380 |
| 2017-18 | 842 | 842 | 840 | 842 |
| 2018-19 | 842 | 821 | 821 | 821 |
| 2019-20 | 842 | 842 | 842 | 842 |
| 2020-21 | 842 | 842 | 842 | 842 |
| 2021-22 | 842 | 842 | 842 | 842 |
| 2022-23 | 842 | 842 | 842 | 842 |
| 2023-24 | 842 | 842 | 842 | 842 |
| 2024-25 | 842 | 842 | 842 | 842 |
| 2025-26 | 842 | 842 | 842 | 842 |
| 2026-27 | 259 | 259 | 259 | 259 |

## Equipos con más de un nombre en Football-Data

| equipo | nombres |
|---|---|
| Cultural Leonesa | Cultural Leonesa, Leonesa |
| Las Palmas | Las Palmas, U.Las Palmas |
| Lleida | Lerida, Lleida |
| Ourense | Orense, Ourense |
| Villarreal | Villareal, Villarreal |
