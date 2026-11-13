# Estado del proyecto

Actualizado: 13 de noviembre de 2026 (estado operativo abajo; cifras históricas del 11/11). Sustituye a los antiguos `informe_avances_y_obstaculos.md` e `informe_completo_intentos_modelo_quiniela_2026-10-17.md`, que mezclaban cifras de modelos ya retirados (siguen en el historial de git).

## Estado operativo (13/11/2026)

- **Modelo oficial: v2** (ensamble Elo v2 + XGBoost + Dixon-Coles); **v1 archivado**. Detalle en `AGENTS.md` e `informe_mejoras_2026-11-12.md`. El intento de v3 (12/11) fue negativo.
- **v1 y v2 congelados para 2026/27** (`data/prospectivo_2026_27/congelacion_modelos.json`; huellas v1 `4b96a1f13544d14d`, v2 `90aafa432799ea31`). No se modifican durante la temporada.
- **Registro prospectivo activo**: cada `predecir_jornada.py` antes del cierre registra v1 y v2 en paralelo; `registro_prospectivo.py evaluar` los compara entre sí y con el mercado. Aún sin filas reales: la primera jornada real debe ejecutarse desde Windows.
- **Herramienta de jornada**: es `predecir_jornada.py` (JSON/CSV que lee el dashboard). Valor esperado: hecho el 12/11, sin evidencia de EV positivo (`docs/quiniela/ev_pari_mutuel.md`).

## Conclusión

El predictor 1-X-2 funciona como cabe esperar de un modelo basado solo en resultados, pero **no aporta información que el mercado no tenga**. La Quiniela devuelve en premios el 55% de lo recaudado, así que sin una ventaja sobre el público la pérdida esperada ronda el 45%; los backtests con premios reales lo confirman.

## Cifras de referencia

Predictor base walk-forward, Primera y Segunda, 2009/10–2025/26 ([informe](laliga/evaluacion_modelo_sp1_sp2.md)):

| Predictor | Partidos | Acierto | Log loss ↓ |
|---|---:|---:|---:|
| Mercado (cuota media sin margen) | 14.293 | 50,5% | 0,9992 |
| Elo + forma/goles | 14.293 | 48,5% | 1,0245 |
| Solo Elo | 14.293 | 48,6% | 1,0259 |
| Frecuencia histórica | 14.314 | 46,1% | 1,0632 |

- En una mezcla con el mercado, el peso óptimo del modelo es 0 en todas las temporadas.
- Forma y goles apenas mejoran al Elo. Dixon-Coles queda al mismo nivel ([informe](laliga/evaluacion_poisson_sp1_sp2_walk_forward.md)); xG tampoco mejora de forma estable ([informe](laliga/evaluacion_xg_walk_forward.md)).

Quiniela, 62 tarjetas oficiales completas de 2024/25 y 2025/26 con premios reales ([informe](quiniela/backtest_premios_modelo_2024_2026.md), [frente a azar y mercado](quiniela/comparacion_baselines_2024_2026.md)):

- ROI entre −44,6% y −86,6% según estrategia y presupuesto; ninguna combinación da beneficio.
- El rendimiento es comparable a carteras aleatorias del mismo coste y no mejor que usar las probabilidades del mercado.

## Qué se ha retirado y por qué

- **Línea de empates y dobles con X** (detector de empates, reglas para forzar o cubrir X, calibración del segundo signo). Partía de un diagnóstico erróneo: que la X casi nunca sea el signo más probable es lo normal; el mercado la elige como signo modal en el 0,34% de los partidos con un 27,4% de empates reales.
- **Backtest de 353 tarjetas con Elo aprendido solo de las tarjetas** (`backtest_14_signos.py` y derivados). Ignoraba unas tres cuartas partes de los partidos de liga y mezclaba competiciones sin identificar. El selector de dobles/triples que contenía se conserva en `src/quiniela/cartera.py`.
- **Tarjetas sintéticas de liga** (`backtest_quiniela_optimizacion_sp1_sp2.py`, cartera greedy): superadas por el backtest de tarjetas oficiales.
- **Experimento de 22 divisiones** (`modelo_todos_partidos.py`): el núcleo de variables se movió a `src/laliga/modelo_base.py`.
- **Evaluaciones de 69 partidos de 2026/27 con XGBoost y cuotas**: muestra demasiado pequeña, superada por el benchmark de mercado completo.
- **Predicciones y simulaciones de jornadas concretas** (J12, 17/10/2026): dependían de los modelos retirados. La próxima herramienta de jornada se construirá sobre el núcleo actual.

Todo sigue disponible en el commit `chore: snapshot del código e informes antes de la limpieza`.

## Siguiente fase

1. **Mejorar el modelo, midiendo siempre contra el mercado** (log loss en los mismos partidos):
   - Elo con margen de goles y K ajustada en validación.
   - Regresión hacia la media de cada división en verano, en lugar de hacia 1500 común.
   - Ponderación temporal o pi-ratings; comparar con Dixon-Coles.
   - Reservar 2026/27 como prueba prospectiva con el modelo congelado. **Hecho el 13/11/2026** (ver Estado operativo).
2. **Volver a la Quiniela por valor esperado, no por aciertos**:
   - Guardar cada jornada los porcentajes LAE por signo y partido (son públicos al jugar). El archivo actual de premios solo tiene resúmenes agregados por jornada, no el porcentaje de cada signo.
   - Estimar, para cada columna, P(aciertos) × premio esperado por acertante, usando la distribución del público.
   - Priorizar jornadas con bote.
3. **Herramienta de jornada** que genere el boleto desde el núcleo y deje constancia de modelo, fuente y fecha de corte. **Hecho**: `predecir_jornada.py` (fecha de corte y modelos en el JSON; versión de código y huellas en el registro prospectivo).

## Índice de informes vigentes

Predictor (`docs/laliga/`):

- `evaluacion_modelo_sp1_sp2.md`: predictor base y referencia de mercado.
- `evaluacion_poisson_sp1_sp2_walk_forward.md`: Poisson y Dixon-Coles.
- `calibracion_dixon_coles.md`: calibración de las probabilidades de goles.
- `evaluacion_xg_walk_forward.md` y `diagnostico_errores_y_prueba_xg.md`: xG y análisis de errores recientes.
- `elo_actual_sp1_sp2.md`: ranking Elo actual.

Quiniela (`docs/quiniela/`):

- `backtest_premios_modelo_2024_2026.md`: 62 tarjetas oficiales con premios.
- `comparacion_baselines_2024_2026.md`: frente a azar y frente al mercado.
- `sistema_5fijos_9dobles_9columnas.md`: reducida de 9 columnas.
- `premios_historicos_y_senales_2024_2026.md`: premios y popularidad de signos (descriptivo).

Todos los informes los generan sus scripts (ver el pipeline en el `README.md`).
