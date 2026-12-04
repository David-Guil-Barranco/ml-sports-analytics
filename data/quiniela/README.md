# Datos históricos de La Quiniela

`historical_quiniela_master.csv` contiene las combinaciones históricas distribuidas por el repositorio público [QuinielaProData/quinielapro-data](https://github.com/QuinielaProData/quinielapro-data), descargadas desde `historical/official_quiniela_master.csv` el 10 de octubre de 2026.

El archivo tiene una fila por partido (incluido el partido 15), el signo oficial, equipos, marcador, temporada y jornada. Aunque el repositorio lo presenta como datos oficiales distribuidos por su proyecto, no es una descarga directa de SELAE. Las columnas `prize_info_available` y `revenue_available` son falsas para estas jornadas, así que el archivo no permite calcular por sí solo el beneficio histórico real.

Antes de usarlo para backtests hay que validar el emparejamiento partido a partido y excluir el Pleno al 15. La cobertura de los CSV locales `SP1` y `SP2` no es suficiente: en las temporadas 2021/22–2025/26 solo se encuentran, de media, unos 7–8 de los 14 partidos por jornada; las tarjetas también incluyen partidos de otras competiciones y selecciones.

## Resultados y cuotas europeas

`football_data/` conserva en local los XLSX por temporada de [Football-Data.co.uk](https://www.football-data.co.uk/downloadm.php) (22 divisiones). No se versionan: son la fuente de `football_data_odds_2021-2026.csv`, la versión reducida con cuotas medias 1-X-2 (38.735 filas) que solo se usa como referencia de mercado en `comparar_baselines_premios.py`. El predictor no usa cuotas.

El CSV maestro contiene 74 jornadas en 2025/26; el archivo histórico de consulta informa 76. Faltan las jornadas 40 y 41 en el CSV maestro y no se han rellenado con datos inventados.

## Premios históricos y popularidad de signos

> [!NOTE]
> `premios_apuestaquiniela_2024_2026.csv` **no está en el repositorio público**: es una copia de datos de terceros y solo se conserva en local. Los scripts que lo leen (backtests de premios, `test_ev.py`) necesitan ese archivo; sus resultados están en los informes de `docs/quiniela/`. Los premios oficiales que sí se publican son los de las notas de prensa de SELAE (`premios_selae_notas.csv`).

`premios_apuestaquiniela_2024_2026.csv` contiene 62 jornadas recuperadas del archivo público de [ApuestaQuiniela](https://www.apuestaquiniela.es/quiniela): 32 de 2024/25 y 30 de 2025/26. Incluye recaudación, bote, número de apuestas, ganadores y premio unitario de 14 a 10 aciertos. También resume, para los 14 signos ordinarios, cuántos resultados reales tuvieron un porcentaje LAE inferior al 10%, 15% y 20%, y la popularidad media del signo que realmente salió.

La captura abarcó 67 fichas visibles. Se excluyeron cinco: tres con aritmética de premios incompatible con el fondo publicado (2024/25 jornadas 57 y 63; 2025/26 jornada 44), una con ocho partidos sin datos (2025/26 jornada 46) y una que informaba cero recaudación/premios pese a millones de apuestas (2025/26 jornada 40). Son exclusiones por calidad, no jornadas sin Quiniela. El archivo cubre las fichas recuperadas, no todas las jornadas de ambas temporadas.

La fuente es un archivo de terceros, no una descarga directa de SELAE. La propia página indica que los porcentajes LAE provienen de SELAE; los premios y recaudación se han comprobado mediante coherencia aritmética básica, no contrastado de forma independiente contra todos los boletines oficiales. `source_quality` identifica este nivel de validación. Los importes de premios son euros por apuesta ganadora de la categoría.

Una exploración descriptiva de las 62 jornadas encuentra una asociación de Spearman de 0,76 entre el número de signos reales con popularidad inferior al 15% y el premio unitario de 13 aciertos; y de −0,75 entre ese número y la cantidad de ganadores de 13. La mediana del premio de 13 fue 3.188,36 €. Esto es compatible con que combinaciones menos populares compartan el fondo entre menos ganadores, pero no demuestra que el modelo pueda identificar esos signos antes del partido ni que apostar con él dé rentabilidad. Los premios también dependen de recaudación, bote, distribución de aciertos y reglas de reparto. Reproducir la exploración con `python src/quiniela/analizar_premios_historicos.py`.

## Enlace con el predictor

`historical_quiniela_sp1_sp2_enriched.csv` es el master con la competición resuelta para los partidos de Primera y Segunda, verificada en `mapeo_competiciones_sp1_sp2_verificado.csv`. `src/quiniela/backtest_tarjetas_oficiales_premios.py` lo usa para reconstruir las 62 tarjetas completas con probabilidades congeladas el viernes 00:00 de cada semana y tratamiento explícito de aplazados; ese es el único backtest de premios vigente (ver `docs/quiniela/backtest_premios_modelo_2024_2026.md`).
