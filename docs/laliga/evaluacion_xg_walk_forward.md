# Evaluación walk-forward de xG para Primera

Se comparan dos modelos de goles: uno entrenado con los goles reales y otro con xG partido a partido. Ambos estiman ataque/defensa por equipo y convierten las tasas esperadas en probabilidades 1-X-2 mediante Poisson. En cada test se entrena solo con temporadas anteriores; el xG del propio partido nunca se usa para predecirlo. La comparación queda limitada a temporadas con datos verificables de Understat, 2015/16–2019/20, porque 2014/15 sirve como entrenamiento inicial pero no tiene temporada previa con xG.

## Resultado agregado (promedio ponderado por partidos)

| Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall X | Pronóstico X |
|---|---:|---:|---:|---:|---:|---:|
| Poisson entrenado con goles | 1,900 | 52.74% | 0.9778 | 0.5825 | 0.00% | 0.00% |
| Poisson entrenado con xG | 1,900 | 51.63% | 0.9836 | 0.5858 | 0.00% | 0.00% |

## Por temporada

| Temporada | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall X | Pronóstico X | Entrenamiento xG |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 15-16 | Poisson entrenado con goles | 380 | 53.95% | 0.9516 | 0.5657 | 0.00% | 0.00% | 380 |
| 15-16 | Poisson entrenado con xG | 380 | 52.63% | 0.9510 | 0.5635 | 0.00% | 0.00% | 380 |
| 16-17 | Poisson entrenado con goles | 380 | 57.37% | 0.9318 | 0.5509 | 0.00% | 0.00% | 760 |
| 16-17 | Poisson entrenado con xG | 380 | 55.53% | 0.9389 | 0.5549 | 0.00% | 0.00% | 760 |
| 17-18 | Poisson entrenado con goles | 380 | 53.16% | 0.9798 | 0.5839 | 0.00% | 0.00% | 1,140 |
| 17-18 | Poisson entrenado con xG | 380 | 51.32% | 0.9888 | 0.5901 | 0.00% | 0.00% | 1,140 |
| 18-19 | Poisson entrenado con goles | 380 | 48.68% | 1.0242 | 0.6126 | 0.00% | 0.00% | 1,520 |
| 18-19 | Poisson entrenado con xG | 380 | 48.42% | 1.0280 | 0.6156 | 0.00% | 0.00% | 1,520 |
| 19-20 | Poisson entrenado con goles | 380 | 50.53% | 1.0016 | 0.5992 | 0.00% | 0.00% | 1,900 |
| 19-20 | Poisson entrenado con xG | 380 | 50.26% | 1.0114 | 0.6050 | 0.00% | 0.00% | 1,900 |

## Cobertura disponible

El archivo local de Understat contiene filas por equipo y partido, por lo que cada fixture se enlazó por fecha (con tolerancia de un día), club y lado local/visitante; la coincidencia de marcador sirve para desempatar, no para descartar. La cobertura lograda es 2.280 partidos de Primera entre 2014/15 y 2019/20. No incluye Segunda ni temporadas posteriores. Los CSV locales de Football-Data incluyen HxG/AxG en SP1/SP2 2026/27, pero esa fuente no se mezcla con Understat en este backtest. Por tanto, esto implementa y evalúa xG para Primera con una muestra histórica real; aún no permite afirmar que xG mejore la predicción de Segunda ni temporadas más recientes.

## Cómo leer el resultado

La variante xG usa los valores xG como variable objetivo del modelo de ataque/defensa (una regresión Poisson cuasi-likelihood acepta esos valores fraccionarios) y luego transforma sus tasas esperadas en un reparto de marcadores y signos 1-X-2. No ve el xG del partido que predice. En esta prueba queda por debajo del modelo entrenado con goles: menor acierto y peores métricas probabilísticas agregadas. Por ello queda disponible como experimento y no reemplaza al predictor vigente. Los dos modelos escogieron 0 empates como signo modal en esta muestra; la cobertura de empates sigue sin estar resuelta.

## Fuentes y cobertura por temporada

| Competición/fuente | Cobertura xG partido a partido verificada | Uso |
|---|---|---|
| Understat (archivo público descargado) | Primera 2014/15–2019/20 | Entrenamiento/test de este experimento |
| Understat | La Liga desde 2014/15; sin Segunda en la cobertura publicada | No cubre las temporadas previas ni Segunda |
| Football-Data local | HxG/AxG en SP1/SP2 2026/27; no en los CSV históricos locales | Identificado como fuente distinta, pendiente de backtest suficiente |
| FootyStats | xG de equipos/temporada y descarga/API de partidos en múltiples temporadas | Sus xG se calculan con metodología propia; no se mezclan con Understat sin auditar/obtener la serie por partido |

El conjunto descargado procede del repositorio de análisis Understat cuyo README documenta `understat_per_game.csv` para las cinco grandes ligas de 2014/15–2019/20. La documentación técnica de Understat expone xG local/visitante por fixture. FootyStats publica temporadas de Segunda y tablas xG de equipo, pero su definición combina elementos distintos del xG de Understat; la página/API no nos dio una serie gratuita por partido que pudiéramos verificar y enlazar aquí. Por eso las celdas sin datos quedan vacías: no se inventan ni se sustituyen por xG de otra metodología.

## Siguientes pasos

1. Conseguir y auditar xG partido a partido de Primera 2020/21–2025/26 y de Segunda.
2. Separar por proveedor o calibrar las diferencias de metodología antes de combinar fuentes.
3. Probar xG como señal de forma previa (xGF/xGA de partidos anteriores), además del experimento de tasas xG de este informe, con walk-forward temporal y exactamente los mismos partidos.
4. No activar xG en producción hasta que mejore log loss/Brier en temporadas que no se usaron para ajustar la regla.

## Referencias

- Understat match-level xG y cobertura La Liga: https://understat.com/league/La_liga/2014
- Dataset público de Understat 2014/15–2019/20: https://github.com/xcervenkam/DP/tree/main/xG
- Documentación de lectura de xG local/visitante por partido: https://soccerdata.readthedocs.io/en/latest/datasources/Understat.html
- Dataset y xG de Segunda en FootyStats: https://footystats.org/spain/segunda-division/datasets y https://footystats.org/spain/segunda-division/xg
- Archivo español de Football-Data: https://football-data.co.uk/spainm.php

Resumen por temporada: `data\laliga\evaluacion_xg_walk_forward.csv`. Predicción partido a partido (incluye probabilidades y signo elegido): `data\laliga\predicciones_xg_walk_forward.csv`.
