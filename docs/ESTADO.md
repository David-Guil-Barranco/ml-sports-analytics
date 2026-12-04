# Estado del proyecto

Actualizado: 4 de diciembre de 2026.

> [!IMPORTANT]
> **Proyecto aparcado desde el 04/12/2026.** No se desarrolla nada nuevo. Lo automático sigue funcionando solo: actualización diaria en GitHub Actions (resultados, simulaciones, registro prospectivo, instantáneas), sincronización local y Excel de seguimiento. La lista de «Si se retoma» dice por dónde seguir.

Versión corta: Visión completa en [`GUIA_COMPLETA.md`](guias/GUIA_COMPLETA.md); fórmulas en [`MODELOS_MATEMATICOS.md`](../MODELOS_MATEMATICOS.md); comandos en [`GUIA_DE_USO.md`](guias/GUIA_DE_USO.md).

## Estado operativo (04/12/2026)

| Pieza | Estado |
|---|---|
| Desarrollo | **Aparcado** (04/12/2026) |
| Probabilidad oficial de la Quiniela | **v4, Mercado calibrado** (cuota `Avg` sin margen + calibración M2) cuando hay cuota; **v2, Elo + XGBoost + goles** como respaldo; **v1, Elo clásico** archivado y calculado en paralelo; **v3, Variables extra** descartado |
| Congelación 2026/27 | v1 `4b96a1f13544d14d`, v2 `90aafa432799ea31`, v4 `29d404ed3e586888` |
| Registro prospectivo | Activo; lo escribe GitHub Actions. Jornadas registradas: 21, 25, 26 y 27 (v1/v2 y v4) |
| Actualización | Diaria en GitHub Actions (10:10 y 16:17 UTC); sincronización local al iniciar sesión y a las 13:00 |
| Simulador de ligas | En producción; Excel por jornada con hoja de cambios (03/12) |
| Simulador de la Champions | En producción; evaluación prevista tras la jornada 8 (27/01/2027) |
| Elo de selecciones | Cumple el criterio; **sin integrar** (faltan alias, comparación con el público y congelación) |
| API-Football | En pruebas: descarga diaria de 2024/25 con el plan gratuito |
| Windows | Smart App Control bloquea a veces la `.venv`; se trabaja por WSL y GitHub |
| Documentación | Reescrita y reorganizada el 04/12/2026: README en español e inglés, `docs/guias/` (completa, uso, Excel), `docs/historico/`, figuras y capturas en `docs/img/` |
| Repositorio | Retirados de GitHub el 04/12/2026 (se conservan en el PC): código heredado de tenis, app de Streamlit + Gemini, recolector de modelos públicos sin probar y scripts de la tarea semanal |

## Resultados clave

| Pregunta | Respuesta | Fuente |
|---|---|---|
| ¿Gana un modelo de resultados al mercado? | No: v2 queda +0,018 de log loss por detrás; peso óptimo en mezcla = 0 | [`laliga/v2_vs_mercado.md`](laliga/v2_vs_mercado.md) |
| ¿Se puede mejorar el mercado? | Sí, poco y de forma estable: v4 −0,0022, 5/5 temporadas ciegas | [`laliga/v4_vs_mercado.md`](laliga/v4_vs_mercado.md) |
| ¿Mejoran variables nuevas (v3, Variables extra)? | No: 33 configuraciones, ninguna cumple | `data/laliga/v3/resumen_v3.md` |
| ¿Da dinero la Quiniela? | No: ROI −38 % a −87 % en 62 jornadas con premios reales | [`quiniela/backtest_tarjetas_v1_v2.md`](quiniela/backtest_tarjetas_v1_v2.md) |
| ¿Hay EV positivo contra el público? | No: jugar solo si EV > 1 dio −74 % | [`quiniela/backtest_ev_real.md`](quiniela/backtest_ev_real.md) |
| ¿Sirve el simulador de ligas? | Sí: Brier 0,068 frente a 0,10, 14/14 temporadas | [`simulador/validacion_simulador.md`](simulador/validacion_simulador.md) |

## Conclusión

El predictor 1-X-2 funciona como cabe esperar de un modelo basado solo en resultados, pero **no aporta información que el mercado no tenga**. La Quiniela devuelve en premios el 55% de lo recaudado, así que sin una ventaja sobre el público la pérdida esperada ronda el 45%; los backtests con premios reales lo confirman.

## Cifras de referencia

Predictor base walk-forward, Primera y Segunda, 2009/10–2025/26 ([informe](laliga/evaluacion_modelo_sp1_sp2.md)):

| Predictor | Partidos | Acierto | Log loss ↓ |
|---|---:|---:|---:|
| Mercado (cuota media sin margen) | 14.293 | 50,5% | 0,9992 |
| v1, Elo clásico (Elo + forma/goles) | 14.293 | 48,5% | 1,0245 |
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

## Si se retoma

1. **Seguir el registro prospectivo** de v1, v2 y v4 durante 2026/27 y evaluarlo al final (`registro_prospectivo.py evaluar`, `mercado_v4.py evaluar`).
2. **Evaluar la Champions** tras la jornada 8 (27/01/2027) con las medidas fijadas en `data/champions/predicciones_2026_27/README.md`.
3. **Integrar el Elo de selecciones** cuando estén la tabla de alias, la comparación con el % del público y su congelación.
4. **Cobertura de v4**: ejecutar `predecir_jornada` cerca del cierre para capturar más cuotas.
5. **API-Football**: terminar la descarga de 2024/25 y decidir, revisando antes las condiciones, si merece la pena el plan de pago.

Hasta entonces, solo hay que vigilar que la actualización diaria de GitHub siga en verde (GitHub desactiva los workflows programados tras 60 días sin actividad; los commits diarios la mantienen). Ideas ordenadas por valor esperado en `AGENTS.md` («Ideas para mejorar el predictor»). Cualquier candidato nuevo necesita protocolo previo y se evalúa con el registro prospectivo.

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

Todos los informes los generan sus scripts (orden y comandos en [`GUIA_DE_USO.md`](guias/GUIA_DE_USO.md#reproducir-las-evaluaciones-históricas)).
