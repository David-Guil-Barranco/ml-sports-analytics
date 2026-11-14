# Protocolo v4: modelo anclado en el mercado (APROBADO por David el 13/11/2026)

Fecha: 13/11/2026. Estado: aprobado; a 14/11/2026 todavía no se ha ejecutado nada. Este documento fija datos, momento de las cuotas, particiones y criterio de éxito antes de mirar un solo resultado. Una vez aprobado se congela (se anota su huella SHA-256 en el informe que genere el arnés) y cualquier cambio posterior se documenta como desviación.

## 1. Pregunta y regla de decisión

¿Corregir las probabilidades del mercado sin margen con nuestras señales (v2, Elo v2, descanso) mejora la log loss del propio mercado de forma demostrable? Si no, **la p oficial para la quiniela pasa a ser el mercado tal cual** (referencia: 0,9992 del mercado frente a 1,0173 de v2 en los mismos 14.293 partidos). Que no haya v4 útil no es un fracaso: el mercado ya es una mejora sobre v2.

Antecedente que condiciona las expectativas (informe `docs/laliga/v2_vs_mercado.md`, solo con v2): el peso óptimo de v2 en una mezcla log-lineal con el mercado, elegido con temporadas anteriores, fue 0,00 en las 14 temporadas evaluadas (2012/13-2025/26). Lo esperable es que v4 no mejore al mercado; el protocolo está pensado para poder comprobarlo con garantías, no para encontrar una mejora.

## 2. Datos

- Partidos: Primera (SP1) y Segunda (SP2), temporadas 2009/10-2025/26 (las mismas que la validación de v2; 14.314 partidos, 14.293 con cuotas; los 21 sin cuotas quedan fuera de la comparación y en producción usarían v2 marcado como respaldo).
- Señales propias: salidas **walk-forward ya generadas** de v2 (`data/laliga/v2/predicciones_v2_walk_forward.csv`), diferencia de Elo v2 previa al partido y diferencia de días de descanso (calendario de los propios CSV). Ninguna usa información posterior al partido; v1 y v2 siguen congelados y no se modifican.
- Cuotas: columnas de Football-Data de SP1/SP2. Verificado en los CSV locales:
  - 2008/09-2018/19: `BbAv*` (media Betbrain) y `B365*`; `PS*` (Pinnacle) desde 2012/13.
  - 2019/20-2025/26: `Avg*`, `Max*`, `B365*`; `PS*` solo hasta 2024/25 (en 2025/26 no hay Pinnacle).
- Mercado base ("M0"): igual que `comparar_mercado_v2.py`: `Avg*` si existe, si no `BbAv*`, si no `B365*`; probabilidades implícitas con el margen quitado de forma proporcional. Es el cálculo que dio 0,9992. Pinnacle (`PS*`, 2012/13-2024/25) y Bet365 se usan solo como análisis de sensibilidad, no como entrada principal.

## 3. Momento de las cuotas

- Entran únicamente las cuotas **anteriores al cierre de la quiniela** (columnas sin sufijo `C`: `Avg*`, `BbAv*`, `B365*`, `PS*`). **Nunca** las de cierre del partido (`*C*`: `AvgCH`, `B365CH`, `PSCH`, ...), que no existen cuando se rellena la quiniela. Las de cierre solo aparecen en un análisis aparte, como techo informativo.
- Limitación que no se puede resolver con los datos: Football-Data **no registra la hora de captura** de estas cuotas (suele ser entre semana o el viernes, pero varía por temporada y partido). Puede haber partidos cuya cuota "pre-cierre" sea posterior al cierre de la quiniela (viernes/sábado a mediodía) y por tanto más informada que lo disponible al apostar. Consecuencia: el mercado de la validación es, si acaso, **optimista**; cualquier ventaja de v4 sobre él sería más difícil de demostrar y cualquier ventaja del mercado sobre v2 estaría algo inflada. Se documenta en el informe y se contrasta, para 2019/20-2025/26, la diferencia entre `Avg*` y `AvgC*` como cota de cuánto se mueve el mercado entre captura y cierre.
- Uso en producción (2026/27): la cuota debe obtenerse antes del cierre de la jornada y guardarse con su fecha y hora. Fuente por decidir (ver sección 8); no se ha verificado ninguna.

## 4. Candidatos (lista cerrada antes de ejecutar)

Todos se entrenan con walk-forward: las predicciones de la temporada *s* usan solo parámetros ajustados con temporadas anteriores a *s*. Todos pueden reproducir exactamente M0 (la corrección vale 0).

| Id | Descripción | Parámetros ajustados |
|---|---|---|
| M0 | Mercado tal cual (referencia y valor por defecto) | ninguno |
| M1 | `logit = logit_mercado + β·(logit_v2 − logit_mercado)`, β en [0, 1] | β (1) |
| M2 | M0 con calibración propia: pendiente `a` común sobre los logits y sesgo por signo (empate, visitante), regularizados hacia (1, 0, 0) | a, b_X, b_2 |
| M3 | Logística multinomial regularizada (L2) sobre `logit_mercado` (coeficientes penalizados hacia 1) más `logit_v2 − logit_mercado`, diferencia de Elo v2 y diferencia de descanso (penalizados hacia 0) | coeficientes por clase; fuerza L2 `C` ∈ {0,01; 0,1; 1; 10} |

Reglas: sin más candidatos ni variantes tras ver resultados; la fuerza L2 y cualquier otro hiperparámetro se eligen solo con temporadas de selección (sección 5), mediante walk-forward interno.

## 5. Particiones

- **Selección (hiperparámetros y elección del candidato): 2012/13-2020/21** (9 temporadas; las tres primeras, 2009/10-2011/12, solo entrenan). Aquí se puede mirar todo.
- **Confirmación ciega: 2021/22-2025/26** (5 temporadas, mismo corte que v3). Nadie mira ni calcula métricas de v4 en estas temporadas hasta que el candidato y sus hiperparámetros estén escritos y congelados en un archivo (con su huella) tras la selección. La confirmación se ejecuta **una sola vez**; el arnés deja un archivo de bloqueo y se niega a repetirla. En la confirmación, el modelo de cada temporada se reentrena con todo lo anterior (incluidas las temporadas de confirmación ya pasadas), igual que en producción.
- Un único candidato llega a confirmación: el que tenga mejor log loss media en selección **y** mejore a M0 en esa fase; si ninguno mejora a M0 en selección, se declara fracaso sin abrir la confirmación y se adopta M0.

## 6. Criterio de éxito (fijado antes de ejecutar)

Para que un candidato sustituya a M0, en las 5 temporadas de confirmación ciega, calculando la diferencia de log loss por temporada (candidato − M0) sobre SP1+SP2:

1. Media de las diferencias **< 0**.
2. IC95 % por bootstrap de temporadas (10.000 remuestreos, semilla fija) que **excluya 0**.
3. Mejora en **al menos 4 de las 5** temporadas.

Es el mismo criterio que se fijó para v3 (que fracasó). Con solo 5 temporadas el IC por bootstrap de temporadas es ancho; por eso se informa además, como dato secundario y no decisorio, un bootstrap por bloques de partidos pareados. Brier y log loss por división (SP1, SP2) se muestran siempre; el acierto 1-X-2 se informa pero **no decide**. Si no se cumplen las tres condiciones, la p oficial es M0 y v4 se archiva como resultado negativo.

Además, ninguna decisión se toma con las cuotas de cierre ni con el efecto sobre ROI de tarjetas: es un problema de calibración probabilística.

## 7. Implementación y salidas

- Código en `src/laliga/v4/` (escrito por Codex, revisado y ejecutado por Claude Code), tests con datos sintéticos que verifican: sin fuga temporal, que con corrección cero se reproduce M0 exactamente, que las columnas `*C*` no se usan y que las probabilidades suman 1.
- Salidas en `data/laliga/v4/` e informe generado `docs/laliga/v4_vs_mercado.md` (ningún número escrito a mano).
- Fuera del modelo, y por separado: salida del flujo de jornada con la fuente de cada probabilidad marcada (`mercado`, `v4`, `v2_respaldo`, `publico_LAE`) y, solo si se aprueba, registro paralelo en el registro prospectivo sin tocar la congelación de v1/v2 (una congelación nueva con su propia huella).

## 8. Decisiones de David (13/11/2026)

1. **Hora de las cuotas**: se acepta que Football-Data no registra la hora de captura. Se documenta el sesgo y se usa `Avg` frente a `AvgC` (2019/20-2025/26) como cota.
2. **Fuente en producción (2026/27)**: verificado que `fixtures.csv` de Football-Data existe, se actualiza a diario, trae B365, Max, Avg y Pinnacle (`PP*`) y las columnas de cierre `*C*` vacías; no trae hora de captura (hay que registrarla al descargar y guardar cada cuota con fecha y hora). El 13/11 solo traía SP2. The Odds API queda para más adelante (si hace falta, David se registra y pasa la clave). Partidos sin cuota: respaldo marcado (`v2_respaldo`).
3. **Entrada principal**: media de casas (`Avg`), no Pinnacle (no existe en 2025/26).
4. **Corte**: selección 2012/13-2020/21, confirmación ciega 2021/22-2025/26 (se mantiene aunque el IC sea ancho).

## 9. Aprobación

Aprobado por David el 13/11/2026 con las respuestas de la sección 8. La huella SHA-256 de este archivo se guarda en `data/laliga/v4/huella_protocolo.json` antes de ejecutar; cualquier cambio posterior se documenta como desviación.
