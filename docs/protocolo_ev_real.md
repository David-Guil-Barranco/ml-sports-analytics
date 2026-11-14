# Protocolo del backtest de EV con público real (APROBADO por David el 14/11/2026)

Fecha: 14/11/2026. Estado: aprobado; a su aprobación todavía no se había ejecutado nada. Fija datos, estrategias, particiones y criterio de éxito antes de mirar un solo resultado. Una vez aprobado se congela (huella SHA-256 del archivo en `data/quiniela/ev_real/huella_protocolo.json`) y cualquier cambio posterior se documenta como desviación. Mismo esquema que `docs/protocolo_v4_mercado.md`.

## 1. Pregunta y expectativa

¿Hay alguna forma de jugar a La Quiniela con retorno real positivo usando la p oficial (v4: mercado + calibración M2) y los porcentajes reales del público `q`? Dos preguntas concretas:

1. ¿Las carteras de máximo EV (con `q` real) rinden más, en premios reales, que las de máxima probabilidad y que el azar?
2. ¿La regla "jugar solo si el EV estimado por euro es > 1" evita pérdidas o encuentra jornadas rentables?

Expectativa: **no**. La Quiniela devuelve el 55 % (47,5 % en las categorías de 10 a 14); el backtest anterior con público estimado (62 tarjetas) dio ROI negativo en todas las estrategias y el motor sobreestimó el EV de lo que elegía (`docs/quiniela/backtest_ev.md`). Lo esperable es confirmar que el EV estimado > 1 es una ilusión de la "maldición del ganador". El protocolo existe para poder comprobarlo bien, no para encontrar una oportunidad.

## 2. Datos (todos oficiales de SELAE salvo las cuotas)

- **Sorteos, resultados y premios reales:** listado oficial `buscadorSorteos` (caché `data/quiniela/selae_cache/sorteos`): 14 signos oficiales, recaudación, apuestas, bote y `escrutinio` (premio por acertante y número de acertantes `G` de cada categoría). Se contrasta con `data/quiniela/premios_selae_notas.csv` (2024-2026) y con el archivo de terceros; manda SELAE.
- **Público real `q`:** `data/quiniela/publico/historico_selae_estadisticas.csv`, solo filas `valida == True` y solo jornadas con los 14 partidos válidos (`docs/quiniela/historico_publico_cobertura.md`): desde 2013/14. Los % son enteros "acumulados hasta el día" de la foto, que está a ≤ 2 días del sorteo (no se sabe si coincide con lo visto el viernes/sábado; limitación).
- **p oficial en cada partido:** la de producción: v4 (cuota `Avg` de Football-Data sin margen + M2 reajustada solo con temporadas anteriores, walk-forward) si el partido de la Quiniela se casa con un partido de Primera/Segunda con cuota (mapeo `data/quiniela/historical_quiniela_master.csv` y `mapeo_competiciones_sp1_sp2_verificado.csv`); **si no, `q` normalizada** (igual que `predecir_jornada` con `publico_LAE`). Con p = q en esa posición no hay ventaja por construcción.
- Limitación heredada: Football-Data no registra la hora de captura de `Avg`; el mercado histórico puede ser más informado que lo disponible el viernes, así que el backtest es **optimista** para p.
- Sin cuotas para selecciones ni femenino (decisión del 14/11): esas posiciones usan p = q.

## 3. Cobertura (paso 0, sin resultados)

Antes de calcular nada se publica por temporada cuántas jornadas tienen 14 `q` válidos y cuántas posiciones por jornada tienen p de mercado. **Muestra principal: jornadas con `q` válido en los 14 partidos y p de mercado en ≥ 10 de las 14 posiciones.** El umbral se fija ahora, antes de ver los resultados de ninguna estrategia; si deja menos de 150 jornadas en total se para y se consulta a David. Las demás jornadas no se usan (se informa su número).

## 4. Pago real de un boleto hipotético (sin Poisson en el resultado)

Para cada jornada y cartera se cobra con los datos reales, categorías 10-14, columnas a 0,75 €:

- Si la cartera tiene `m` columnas con `k` aciertos (el resultado real es conocido), el premio por columna es `S_k / (G_k + m)`, con `S_k = SHARE_k × recaudación_real` (16 / 7,5 / 7,5 / 7,5 / 9 %, `reglas_premios.py`) y `G_k` los acertantes reales de la categoría (los demás jugadores). Si `G_k = 0`, `S_k / m`.
- Mínimos: las categorías 13, 12 y 11 no se pagan si el premio por columna sale < 1 €; la de 10 aciertos no se paga si sale < 1,50 € (Norma 7ª).
- **Sin impuestos:** David decidió (14/11/2026) no modelar el impuesto sobre premios grandes; el resultado es **bruto de impuestos** (se anota como limitación: los premios de 14 aciertos por encima de 40.000 € tributan en la realidad).
- No se modelan los traspasos de fondos entre categorías vacías ni el efecto de nuestras columnas en ellos (se documenta). **Categoría Especial y Pleno al 15 quedan fuera del resultado principal** (no hay goles esperados fiables para el 15 ni bote verificable); se informa aparte, solo como análisis secundario, el EV estimado de la Especial.

## 5. Estrategias (lista cerrada) y presupuestos

| Id | Descripción |
|---|---|
| S0 | Azar: columnas distintas elegidas al azar, mismo coste (200 semillas, se promedian) |
| S1 | Máxima P(13+) con la p oficial (`cartera.choose_system_13plus`, como la propuesta actual) |
| S2 | Máximo EV con `q` real (`propuesta_ev`) |
| S3 | Favoritos del público: columna modal de `q` y sus variantes más baratas hasta el presupuesto |
| S4 | S2, pero **solo se juega la jornada si EV/€ estimado > 1** (EV de las categorías 10-14, sin Especial); si no, no se apuesta (ROI sobre lo jugado) |

Presupuestos: **6 € (8 columnas) y 30 € (40 columnas)**, los dos solo para S0-S4. (Con 100 € y 1000 € el motor de EV sería inviablemente lento sobre ~500 jornadas; no se prometen.) Apuestas totales `T` para el EV: las de la jornada anterior, como en producción (recaudación/0,75); nunca las de la propia jornada. Resultado sin bote en el EV principal.

## 6. Particiones

- **Selección (calibración): 2013/14-2020/21.** Aquí se ajusta, con `q` real, el factor de concentración del público por categoría (hoy estimado con un público aproximado; ahora se compara el número de acertantes real `G_k` con el predicho) y se verifica el motor (calibración de EV por deciles). Se puede mirar todo.
- **Confirmación ciega: 2021/22-2025/26.** Nadie calcula resultados de las estrategias aquí hasta que los factores estén escritos y congelados con huella. Se ejecuta **una sola vez**; el arnés deja un archivo de bloqueo y se niega a repetirla. En el backtest, la calibración y M2 de cada temporada solo usan datos anteriores.

## 7. Criterio de éxito (fijado antes de ejecutar)

El EV por euro es una predicción; lo que importa es el dinero real. En las jornadas jugadas de confirmación:

1. **Pregunta 1:** S2 supera a S1 si la diferencia de premios netos por jornada (S2 − S1) tiene media > 0 e IC95 % por bootstrap de jornadas (10.000 remuestreos, semilla fija) que excluya 0, en los dos presupuestos. Mismo criterio frente a S0.
2. **Pregunta 2 (regla EV > 1):** se considera que la regla "funciona" solo si, con S4: ROI neto sobre lo jugado > 0, IC95 % (bootstrap por jornada) que excluya 0, **al menos 30 jornadas jugadas**, ROI > 0 en al menos 4 de las 5 temporadas y el ROI sigue siendo > 0 **sin la jornada con mayor premio**.
3. Si no se cumple (esperable), la conclusión oficial es: no hay evidencia de EV positivo; `propuesta_ev` se mantiene como información marcada "no accionable".

Informes siempre, aunque no decidan: ROI por estrategia y presupuesto (mediana y media recortada, porque el ROI lo dominan pocos premios grandes), calibración del EV estimado frente al retorno real por deciles de EV, número de jornadas con EV/€ > 1, acierto medio y máximo de aciertos. Resultado por temporada y por jornada, IC por bootstrap por temporadas como dato secundario.

## 8. Implementación y salidas

- Código nuevo `src/quiniela/backtest_ev_real.py` (+ `tests/test_backtest_ev_real.py`), escrito por Codex y revisado y ejecutado por Claude Code. Tests con datos sintéticos: el pago reproduce la fórmula de reparto y los mínimos, `G_k` real y nunca premios de la propia jornada en `T`, ningún uso de `q`/resultados posteriores a la jornada, bloqueo de la confirmación.
- Salidas en `data/quiniela/ev_real/` e informe generado `docs/quiniela/backtest_ev_real.md` (ningún número escrito a mano). Reanudable y por jornada (el motor de EV es lento).
- Fases: cobertura → calibración con selección → congelación (huella) → confirmación única → informe.

## 9. Decisiones de David (14/11/2026)

1. Muestra principal: jornadas con 14 `q` válidos y p de mercado en ≥ 10 de 14 posiciones. **Aprobado.**
2. Presupuestos 6 € y 30 €. **Aprobado.**
3. Impuesto del 20 % sobre premios > 40.000 €: **se quita** (resultado bruto de impuestos).
4. Categoría Especial y Pleno al 15 fuera del resultado principal. **Aprobado.**
5. Criterio de éxito de la regla EV > 1 (≥ 30 jornadas jugadas, ROI > 0 con IC95 % que excluya 0, 4 de 5 temporadas, sin la mejor jornada). **Aprobado.**

## 10. Aprobación

Aprobado por David el 14/11/2026 con las respuestas de la sección 9. La huella SHA-256 de este archivo se guarda en `data/quiniela/ev_real/huella_protocolo.json` antes de ejecutar; cualquier cambio posterior se documenta como desviación.
