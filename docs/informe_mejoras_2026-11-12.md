# Informe de mejoras del predictor 1-X-2 (2026-11-12)

Objetivo: probar mejoras sobre el modelo v1 (Elo + forma/goles, softmax) con la misma validación walk-forward (2009/10-2025/26, 14.314 partidos, temporada completa predicha solo con las anteriores). Sin cuotas como variables. El modelo v1 y todos sus artefactos están intactos: v1 se toma de `data/laliga/predicciones_sp1_sp2_walk_forward.csv` y se verificó que el código lo reproduce exactamente (diferencia máxima 1e-16).

Todo se genera con `python src/laliga/v2/evaluar_v2.py` (tablas completas en `data/laliga/v2/resumen_v2.md` y `data/laliga/v2/metricas_v2_por_temporada.csv`).

## Auditoría metodológica de v1

- **Fuga temporal:** no encontrada. `build_features` predice los partidos simultáneos antes de actualizar estados y los tests de `tests/test_modelo_base.py` lo cubren. El Elo, la forma y los goles solo usan partidos previos. Los rho de Dixon-Coles y las correcciones adaptativas usan solo temporadas cerradas.
- **Ajuste de hiperparámetros de v1** (K=20, ventaja local 55, semividas): fijados a mano, sin evidencia de haberse ajustado sobre el test. Aun así, las constantes de v1 no están validadas por temporada; es una posible fuente de mejora (ver v2).
- **Elección del signo:** argmax de probabilidad. La X es modal en el 2,8 % de los partidos (v1) frente a un 27,4 % de empates reales; es esperable y coincide con lo que ya recoge `docs/ESTADO.md` (el mercado tampoco la elige). Ninguna variante probada eleva de forma útil la X sin perder log loss, y la métrica adecuada es log loss/Brier, no el acierto.
- **Calibración:** v1 está bien calibrado en media (P(X) media 0,270 vs 0,274 real). La recalibración por división aporta poco (ver tabla).
- **Métricas:** el acierto tiene mucho ruido (un punto son ~140 partidos); se decide por log loss con bootstrap por temporada.
- **Ojo:** la descripción de partida (problema de la X, detector de empates, dobles) corresponde a una línea que `docs/ESTADO.md` ya declara retirada. No se ha retomado.

## Qué se probó

1. **Elo v2** (`src/laliga/v2/elo_v2.py`): actualización con margen de goles, regresión a la media de la división entre temporadas (parámetro `lam`), ventaja de local por equipo contraída (variable `hfa_edge`), entrada de equipos nuevos/ascendidos relativa a la media de la división. Hiperparámetros (K, lam, margen) elegidos solo con las temporadas 2009/10-2015/16 (rejilla en `data/laliga/v2/tuning_elo_v2.csv`): K=16, margen de goles sí, lam=0. Resultado interesante: la regresión a la media entre temporadas no ayudó (lam=0 fue el mejor y lam=0,1 casi igual); el margen de goles sí ayuda (≈0,0015-0,002 de log loss). Las temporadas 2016/17-2025/26 son ciegas a esa elección.
2. **Recalibración** por división (temperatura + sesgo por clase), ajustada con predicciones fuera de muestra de temporadas previas.
3. **XGBoost** (150 árboles, profundidad 2, regularizado) con las variables v2.
4. **Ensambles** por media geométrica con pesos iguales (sin ajustar) con el Poisson/Dixon-Coles ya existente.
5. Dixon-Coles ya estaba evaluado en el repo; aquí solo se usa como componente del ensamble.

No se probaron: ventaja local por equipo aislada (ablación), pi-ratings, ponderación temporal alternativa, otros hiperparámetros de XGB.

## Resultados (walk-forward, Δ log loss frente a v1, negativo = mejor; IC95% bootstrap por temporada)

Total 2009/10-2025/26 (14.314 partidos):

| Modelo | Acierto | Log loss | Brier | Δ log loss vs v1 [IC95%] | Temporadas mejores |
|---|---:|---:|---:|---:|---:|
| v1 (congelado) | 48,57% | 1,0241 | 0,6142 | - | - |
| Elo2 + forma/goles (softmax) | 49,02% | 1,0208 | 0,6119 | -0,0033 [-0,0043, -0,0020] | 16/17 |
| v1 + recalibración | 48,92% | 1,0233 | 0,6136 | -0,0008 [-0,0017, +0,0000] | 9/17 |
| Elo2 + recalibración | 49,14% | 1,0206 | 0,6117 | -0,0035 [-0,0049, -0,0020] | 15/17 |
| XGBoost (variables v2) | 48,79% | 1,0236 | 0,6136 | -0,0005 [-0,0031, +0,0025] | 11/17 |
| Ensamble v1 + DC | 49,13% | 1,0176 | 0,6098 | -0,0065 [-0,0086, -0,0046] | 17/17 |
| Ensamble Elo2 + DC | 49,13% | 1,0163 | 0,6089 | -0,0077 [-0,0097, -0,0059] | 17/17 |
| **Ensamble Elo2 + XGB + DC (implementado como v2)** | 49,06% | 1,0170 | 0,6094 | -0,0070 [-0,0087, -0,0055] | 17/17 |

Por división, temporadas ciegas al ajuste del Elo (2016/17-2025/26):

| División | Modelo | Acierto | Log loss | Δ vs v1 [IC95%] | Temp. mejores |
|---|---|---:|---:|---:|---:|
| SP1 | v1 | 51,39% | 0,9951 | - | - |
| SP1 | Elo2 + forma/goles | 51,71% | 0,9915 | -0,0036 [-0,0048, -0,0024] | 10/10 |
| SP1 | Ensamble Elo2 + XGB + DC | 52,11% | 0,9854 | -0,0097 [-0,0119, -0,0070] | 10/10 |
| SP2 | v1 | 44,83% | 1,0590 | - | - |
| SP2 | Elo2 + forma/goles | 45,67% | 1,0545 | -0,0045 [-0,0059, -0,0030] | 9/10 |
| SP2 | Ensamble Elo2 + XGB + DC | 45,54% | 1,0537 | -0,0053 [-0,0089, -0,0020] | 8/10 |

Últimas 3 temporadas (2023/24-2025/26): v1 acierto 51,84 % SP1 / 46,32 % SP2; ensamble v2 52,46 % / 46,61 % (Δ log loss SP1 -0,0112 [-0,0153, -0,0061], SP2 -0,0039 [-0,0126, +0,0014], solo 3 temporadas, intervalos poco informativos). Más tablas (Brier, todas las ventanas y divisiones) en `data/laliga/v2/resumen_v2.md`.

## Conclusiones

- **Hay una mejora pequeña pero estable en log loss** (≈ -0,007 con el ensamble, -0,003 solo con el Elo v2), mejor en todas las temporadas (17/17 el ensamble) y con IC95% que no incluye 0. En acierto, +0,5 puntos (ruido de ±0,9 por temporada de 842 partidos): no es una mejora demostrable en acierto.
- La mayor parte de la ganancia viene de **ensamblar Elo con Poisson/Dixon-Coles** (errores poco correlacionados) y, en segundo lugar, del margen de goles en el Elo. XGBoost solo no mejora; recalibrar v1 apenas.
- La mejora **no cambia la conclusión de `docs/ESTADO.md`**: la referencia de mercado (log loss 0,9992 sobre los partidos con cuotas) sigue por delante. No se ha vuelto a comparar v2 contra el mercado ni se han repetido los backtests de tarjetas con v2.
- La X sigue siendo modal en ~0,1 % de los partidos con el ensamble: es una propiedad de las probabilidades, no un fallo.
- Cautelas: se miraron ~8 variantes sobre los mismos datos (comparaciones múltiples; la ventaja del ensamble sobre Elo2 + forma es la parte más expuesta a ese sesgo); los pesos del ensamble son iguales y no se ajustaron; las constantes de v1 no se re-optimizaron para ser justos con v1 (un v1 reajustado reduciría algo la diferencia).

## Implementado (v2, sin tocar v1)

- `src/laliga/v2/elo_v2.py`: Elo v2.
- `src/laliga/v2/evaluar_v2.py`: ajuste de hiperparámetros, walk-forward, bootstrap e informe en `data/laliga/v2/`.
- `src/laliga/v2/predecir_v2.py`: entrenamiento con todo el histórico + predicción de partidos futuros (ensamble Elo2 softmax + XGBoost + Poisson/DC). Ejemplo en la cabecera del script.
- `data/laliga/v2/params_elo_v2.json`: parámetros del Elo v2 (congélalos para 2026/27).
- `tests/test_v2.py`: sin fuga temporal en Elo v2, regresión a la media, predicción de extremo a extremo.

Tests: `pytest tests/` -> 21 pasan (17 previos + 4 nuevos), en un entorno Linux propio.

## Para la evaluación prospectiva 2026/27

Se propone registrar v1 y v2 en paralelo (mismos partidos y fecha de corte) y comparar log loss, no acierto. Con ~1.600 partidos por temporada, una diferencia de 0,007 en log loss es detectable solo débilmente en una temporada; habrá que mirar el acumulado.

## Fase 2: tarjetas oficiales, mercado y herramienta de jornada

**Datos de premios:** `data/quiniela/premios_apuestaquiniela_2024_2026.csv` es un archivo de TERCEROS (ApuestaQuiniela), con validación aritmética básica y sin contraste con SELAE. Los ROI son orientativos.

### v1 vs v2 en las 62 tarjetas (`docs/quiniela/backtest_tarjetas_v1_v2.md`)

Mismo protocolo (corte viernes 00:00, aplazados al corte original, 0,75 €/columna, signo oficial). El v1 recomputado coincide con el archivado (dif. 1e-16; neto idéntico).

| Sobre 868 partidos | Acierto (signo oficial) | Log loss | Brier |
|---|---:|---:|---:|
| v1 | 48,27% | 1,0249 | 0,6144 |
| v2 | 47,93% | 1,0179 | 0,6093 |

| Estrategia / presupuesto | Modelo | Máx. aciertos medio | 13+ / 14 | ROI |
|---|---|---:|---:|---:|
| Prob. conjunta, 10 € | v1 / v2 | 8,02 / 7,87 | 1,0 / 1,0 | -77,5% / -72,0% |
| Prob. conjunta, 100 € | v1 / v2 | 9,13 / 9,08 | 1,1 / 1,1 | -44,6% / -41,5% |
| Prob. conjunta, 1000 € | v1 / v2 | 10,34 / 10,34 | 4,1 / 4,1 | -71,5% / -68,9% |
| Sistema 13+, 10 € | v1 / v2 | 7,95 / 8,02 | 1,0 / 1,0 | -77,2% / -76,9% |
| Sistema 13+, 100 € | v1 / v2 | 8,85 / 8,97 | 1,1 / 1,0 | -53,1% / -84,9% |
| Sistema 13+, 1000 € | v1 / v2 | 10,16 / 10,47 | 2,1 / 5,1 | -86,6% / -79,0% |

(Formato "tarjetas con 13+ / tarjetas con 14".) Ningún intervalo bootstrap sobre las 62 tarjetas excluye 0 para el ROI; el único que lo excluye es el máximo de aciertos del sistema 13+ a 1000 € (+0,31 [+0,06, +0,55]). Con 62 tarjetas, uno o dos 13+ deciden el ROI: no hay base para decir que v2 sea mejor ni peor en dinero. La ganancia de v2 en log loss por partido se confirma en estas 868 posiciones (-0,007), aunque el acierto del signo modal baja 0,3 puntos (ruido).

### v2 frente al mercado (`docs/laliga/v2_vs_mercado.md`)

Log loss con probabilidades implícitas de la cuota media sin margen (14.293 partidos con cuotas). Solo referencia; ninguna cuota entra en los modelos.

| División | Mercado | v1 | v2 | v2 - mercado [IC95% temporadas] |
|---|---:|---:|---:|---|
| Total | 0,9992 | 1,0245 | 1,0173 | +0,0181 [+0,0150, +0,0216] |
| SP1 | 0,9528 | 0,9814 | 0,9720 | +0,0193 [+0,0156, +0,0232] |
| SP2 | 1,0374 | 1,0600 | 1,0547 | +0,0172 [+0,0128, +0,0219] |

v2 recorta algo más de una cuarta parte de la distancia que v1 tenía con el mercado, pero sigue claramente por detrás y el peso óptimo de v2 en una mezcla con el mercado es 0 en todas las temporadas. Detalle por división y temporada en el informe enlazado.

### Herramienta de jornada y registro prospectivo

`src/quiniela/predecir_jornada.py` (uso y formato en `AGENTS.md`) genera `outputs/jornada_actual.json/.csv` con v1 y v2 de los 14 partidos, Pleno al 15 (aproximación Poisson) y propuesta de columna/dobles. Hallazgo importante: las jornadas reales incluyen partidos de fútbol femenino, selecciones y otras ligas (en el ejemplo de la jornada 21, 5 de 14 quedan fuera del modelo); para ellos se usan probabilidades de respaldo (% del público LAE o frecuencia histórica), marcadas como tales. Los 62 partidos de backtest eran tarjetas 100 % Primera/Segunda, así que el backtest no cubre ese caso. El registro prospectivo (`src/quiniela/registro_prospectivo.py`) está preparado y desactivado a la espera de confirmación.

## Fase 3: versión oficial, signos y valor esperado

**Decisión de modelo oficial:** `src/quiniela/config_modelo.json` fija `modelo_oficial = v2` (criterio: log loss con bootstrap por temporada, 17/17 temporadas mejor, y sin empeorar log loss en las 868 posiciones de tarjeta; el ROI de tarjetas no muestra diferencias significativas, y el acierto de v2 en tarjetas es 0,3 puntos menor, dentro del ruido). v1 queda ARCHIVADO y documentado en AGENTS.md; no se ha borrado ni movido nada, sus rutas siguen funcionando, sigue en el registro prospectivo y en el JSON como `propuesta_archivada`.

**Valor esperado:** ver `docs/quiniela/ev_pari_mutuel.md` (resumen, reglas verificadas de SELAE, modelo, limitaciones), `docs/quiniela/backtest_ev.md` y `docs/quiniela/ev_bote.md`. Conclusión: no hay evidencia de EV positivo. El backtest con público estimado muestra que el motor de EV sobreestima mucho el EV de las carteras que elige (predicho 0,64-1,13 €/€, real 0,19-0,34 €/€) y que esas carteras no rinden mejor que las de máxima probabilidad. Solo con bote muy grande y una ventaja de `p` sobre `q` hoy sin validar podría haber EV positivo.
