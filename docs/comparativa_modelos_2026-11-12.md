# Comparativa de modelos propios y fuentes públicas (12/11/2026)

## Alcance y metodología

Se compararán v1, v2, Dixon-Coles y cada fuente en la intersección de partidos con predicción de v2. Para cada fuente, v2 se recalcula únicamente en esa misma intersección; se informan cobertura, acierto de signo, log loss, Brier, ECE y acierto de marcador modal cuando existe una predicción de goles. La diferencia de log loss se define como fuente menos v2: valores negativos favorecen a la fuente. Los intervalos del 95 % se obtienen mediante bootstrap de temporadas completas, ponderado por número de partidos.

El emparejado de SPI usa división, fecha (±1 día) y similitud normalizada de nombres. No usa el marcador final para emparejar, evitando fuga de información. El script imprime el porcentaje de filas SPI emparejadas.

El marcador modal de v1/v2 no está disponible: se evalúa el componente Dixon-Coles de v2 (`lambda_home`, `lambda_away`, `rho`). Para SPI se calcula una Poisson independiente aproximada a partir de `proj_score1/2`. Las cuotas 1X2 no permiten evaluar marcador exacto.

## Fuentes y cobertura disponible

| Fuente | Histórico descargable verificado | Cobertura/condiciones |
|---|---|---|
| Football-Data (mercado, Bet365, Pinnacle y Pinnacle cierre) | Sí, ya forma parte de los CSV de entrenamiento | Cobertura depende de que existan columnas por temporada. Son cuotas, no un modelo de marcador. |
| FiveThirtyEight SPI | Sí, instantánea local | `data/externos/spi/spi_matches_espana_2016-2020.csv`: 12/08/2016–19/12/2020; temporadas 2016/17–2019/20 y parte de 2020/21. Probabilidades 1X2 y goles esperados. El [README oficial](https://github.com/fivethirtyeight/data/blob/master/soccer-spi/README.md) documenta `spi_matches.csv` como serie desde 2016 y el conjunto bajo CC BY 4.0. La [URL oficial de la serie](https://projects.fivethirtyeight.com/soccer-api/club/spi_matches.csv) hoy redirige a ABC News y no entrega el CSV; por tanto, no se verificó ni descargó una versión hasta 2023. Un espejo de DataHub indica una copia actualizada en 2026, pero no se usa como sustituto de la fuente oficial. |
| ClubElo | No incorporado | La API histórica que se documentaba como `api.clubelo.com/<fecha>` y `/ <club>` no se pudo verificar accesible. Un reporte de septiembre de 2026 describe 502 y posible autenticación. La página oficial/API devuelve 403 al lector web y no se pudo verificar licencia o términos de redistribución. No crearé un descargador ni extrapolaré datos. Véase [documentación ClubElo](http://clubelo.com/API) y [reporte del cliente soccerdata](https://github.com/probberechts/soccerdata/issues/977). |
| Opta Analyst / supercomputer | No se encontró histórico descargable de probabilidades 1X2 por partido | La web muestra proyecciones de tabla/temporada y artículos con predicciones fechadas para Primera, y páginas de competición, pero no un archivo histórico partido a partido ni datos descargables de Segunda española. Condiciones de uso visibles en [Opta Analyst](https://theanalyst.com/terms-of-service); la página consultada no publica una autorización explícita para extracción automatizada. Sin recolector activo. |
| BeSoccer | No se encontró archivo histórico descargable de predicciones 1X2 | BeSoccer ofrece API con registro, contratación de un plan y clave; sus términos protegen el contenido y requieren autorización expresa para reproducirlo. [Documentación de API](https://api.besoccer.com/en/documentation/match), [condiciones legales](https://www.besoccer.com/legal). Sin recolector activo ni inferencia de permiso de scraping. |
| Forebet | No se encontró un histórico descargable verificable | Hay predicciones públicas en web, pero no se confirmó acceso histórico oficial ni autorización de automatización. La página de [términos de uso](https://www.forebet.com/pl/termsofuse) está disponible, pero su contenido no pudo verificarse suficientemente para concluir que el scraping esté permitido. Sin recolector activo. |

El recolector `src/quiniela/recolector_modelos_publicos.py` queda como esqueleto **SIN PROBAR**. Los adaptadores solo interpretan HTML sintético con atributos explícitos. Las tres fuentes están desactivadas; no hace scraping. Comprueba `robots.txt` y deniega por defecto si no puede consultarlo. Activar una fuente requiere confirmar previamente sus condiciones y el esquema real.

## Limitaciones

- SPI es una instantánea corta, con menos de cinco temporadas efectivas; su bootstrap por temporada es poco informativo y los intervalos pueden ser amplios.
- No se han añadido ClubElo, Opta, BeSoccer ni Forebet al backtest por falta de datos históricos descargables y/o de autorización verificada.
- Las métricas de marcador modal para SPI usan dos Poisson independientes y no la distribución de marcador original del proveedor.
- Las estadísticas del mercado solo son comparables en los partidos que tienen cuotas válidas en Football-Data.
- El formato de los adaptadores del recolector es sintético y no ha sido probado contra páginas reales.

## Resultados

Tablas completas (por división, con IC95 %, Brier y ECE): [`comparativa_modelos_2026-11-12_tablas.md`](comparativa_modelos_2026-11-12_tablas.md), generadas con `python -I src/laliga/v2/comparar_modelos_publicos.py`. ClubElo devolvió HTTP 502 también en una comprobación directa el 12/11/2026, además del reporte externo citado arriba.

### Signo 1-X-2 (log loss, menor es mejor; todos sobre la misma intersección de 11.259 partidos)

| Fuente | Acierto | Log loss |
|---|---:|---:|
| v1 | 47,9 % | 1,0287 |
| Dixon-Coles | 48,3 % | 1,0270 |
| **v2 (oficial)** | 48,6 % | 1,0205 |
| Mercado medio | 49,9 % | 1,0036 |
| Pinnacle | 49,9 % | 1,0025 |
| Pinnacle de cierre | 50,3 % | 0,9998 |

- El mercado supera a v2 en 0,018-0,021 de log loss, con IC95 % por bootstrap de temporadas lejos de 0 (p. ej. Pinnacle de cierre: −0,0209 [−0,0236, −0,0180]), en Primera y en Segunda y en todas las variantes de cuotas.
- Frente a SPI (2016/17-2019/20, 2.378 partidos emparejados, 81,5 %): SPI no es mejor que v2 (Δ log loss SPI − v2 = +0,0021 [−0,0029, +0,0058]); empate técnico, con solo 4 temporadas.
- v2 mejora a v1 y a Dixon-Coles puro en esta intersección, en línea con el informe de mejoras.

### Marcador modal

Ningún modelo de signo (v1, v2) produce marcador; se usa el componente Dixon-Coles.

| Predictor | Acierto marcador |
|---|---:|
| Siempre 1-0 | 12,5 % |
| Siempre 1-1 | 12,8 % |
| Dixon-Coles (modal) | 13,2 % |
| Dixon-Coles, solo partidos SPI | 13,8 % |
| SPI (Poisson con proj_score) | 14,8 % |

El acierto de marcador modal ronda el 13 % y apenas supera a una constante (1-1: 12,8 %); la diferencia entre fuentes es pequeña y sin contraste estadístico propio. No hay marcador modal de mercado (las cuotas de Football-Data no incluyen marcador exacto).

### Conclusión

Con solo resultados históricos, el modelo queda ~0,02 de log loss por detrás del mercado, y esa brecha es estable. Ni las mejoras de la fase 2 ni los experimentos de v3 (ver `INFORME_CLAUDE_CODE.md`) la reducen de forma demostrable. No se ha podido comparar con ClubElo, Opta, BeSoccer ni Forebet.
