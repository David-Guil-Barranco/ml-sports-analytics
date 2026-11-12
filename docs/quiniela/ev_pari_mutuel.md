# Valor esperado en La Quiniela: reparto pari-mutuel, público y backtest

Fase 3 (2026-11-12). Pregunta: ¿puede elegirse un boleto con valor esperado (EV) positivo usando nuestras probabilidades `p` y los porcentajes del público `q`?

## Conclusión

**No hay evidencia de EV positivo.** Resumen:

1. La Quiniela devuelve el 55 % de lo recaudado (47,5 % en las categorías de 10 a 14 aciertos y 7,5 % más el bote en la Categoría Especial). Sin ventaja sobre el público, la pérdida esperada es del 45 % por euro.
2. Un boleto puede mejorar su EV jugando signos poco populares (la X está infraapostada), pero la ventaja depende de que `p` sea mejor que lo que ya incorpora el público (los % de LAE se parecen al mercado) y nuestro modelo tiene peor log loss que el mercado (`docs/laliga/v2_vs_mercado.md`). Elegir entre miles de columnas las de mayor `p/q` amplifica el ruido de `p` (maldición del ganador).
3. **Backtest en 62 tarjetas con premios reales** (`docs/quiniela/backtest_ev.md`; público ESTIMADO, no real): el modelo de EV predecía para las carteras de máximo EV un retorno de 1,13 / 0,97 / 0,64 € por euro (10 / 100 / 1000 €) y el retorno real fue 0,28 / 0,34 / 0,19. Las de máxima probabilidad rindieron igual o mejor (0,28 / 0,58 / 0,31). La diferencia de premios reales por tarjeta (EV − prob.) tiene intervalo que incluye 0 en los tres presupuestos (el punto central es negativo). El motor de EV sobreestima el EV de las columnas que selecciona.
4. **Condición donde podría haber EV positivo:** solo con bote grande en la Categoría Especial (14 aciertos + Pleno al 15), y con una ventaja real y validada de `p` sobre `q` en los signos elegidos. Con botes de 5–8 M€ el modelo calcula EV/€ > 1 (`docs/quiniela/ev_bote.md`), pero casi todo viene de un evento de probabilidad ~1e-6 por columna (varianza enorme) y de supuestos no validados (público independiente). No lo trato como una oportunidad demostrada.
5. Falta lo esencial para un backtest limpio: **porcentajes de público por signo de jornadas pasadas.** El recolector `src/quiniela/recolector_publico.py` los captura desde esta jornada. Con unas 30-40 jornadas capturadas se podrá repetir el backtest con q real.

## Reglas de reparto verificadas

SELAE, *Normas que regulan los concursos de pronósticos... La Quiniela* (vigentes desde 2017/18; Normas 5ª-8ª), https://www.hacienda.gob.es/DocLeyes/REPOSITORIO%20NORMATIVA/58018anexo.pdf :

| Concepto | Valor |
|---|---|
| Precio por columna | 0,75 € (incluye Pleno al 15) |
| Fondo de premios | 55 % de la recaudación íntegra: 47,5 % categorías ordinarias + 7,5 % Categoría Especial |
| 1ª (14 aciertos) | 16 % de la recaudación |
| 2ª (13) / 3ª (12) / 4ª (11) | 7,5 % cada una |
| 5ª (10) | 9 % |
| Especial | 7,5 % + bote, entre quienes aciertan 14 y el Pleno al 15 |
| Categoría sin acertantes | 1ª pasa a la Especial; 2ª a 3ª (si vacía, a 4ª...); la 5ª a la Especial; cada categoría se reparte a partes iguales |
| Mínimos | 2ª-4ª no se pagan si < 1 € (el fondo baja); 5ª no se paga si < 1,50 € (va a la Especial) |

Comprobación contra el archivo de premios de terceros (`tests/test_ev.py`): la fracción implícita `premio × ganadores / recaudación` coincide con 16 / 7,5 / 7,5 / 7,5 / 9 % (mediana, en todas las tarjetas con ganadores). El "bote" del archivo es el acumulado de la Especial.

## Modelo de EV (`src/quiniela/ev_quiniela.py`)

Para un resultado `r` (3^14 = 4.782.969 posibles): `P(r) = Π p_i[r_i]`; los T boletos del público eligen cada signo con frecuencias `q` independientemente; el número de OTROS acertantes de la categoría `k` es Poisson(λ_k(r)) con λ_k = T · P_público(exactamente k aciertos | r). Si nuestras `m` columnas aciertan `k`, el premio por columna es `S_k / (m + X)` y se calcula `E[1/(m+X)]` exacto. El EV de una cartera es la suma sobre los resultados a distancia de Hamming ≤ 4 de sus columnas. Categoría Especial: `(7,5 % · recaudación + bote)` entre quienes aciertan 14 y el pleno elegido (el que maximiza `p/√q`).

Limitaciones: (a) el público real juega correlacionado (muchos boletos de "todos los favoritos"), por lo que hay más acertantes que Poisson independiente: se corrige con un factor por categoría (1,7–2,6) estimado comparando acertantes reales y predichos en 62 tarjetas, pero ese ajuste usa un público aproximado; (b) no se modelan traspasos entre categorías vacías ni el límite mínimo del premio; (c) los acertantes de otros incluyen jugadores con sistemas y reducidas; (d) T y el bote deben darse a mano (la API no los publica en los endpoints usados).

## Calibración del público estimado y backtest (`src/quiniela/backtest_ev.py`)

Sin % reales por signo, `q = softmax(γ·log p + sesgo)` y un factor κ por categoría se ajustan a los acertantes reales de 14 a 10 aciertos de las 62 tarjetas: γ = 1,81 (el público exagera a los favoritos respecto de `p`), sesgos a favor de X y 2 frente al 1, correlación log 0,91–0,92 por categoría, error log RMS 0,62 (0,80 sin calibrar). Los acertantes predichos con público independiente sin calibrar son un 60 % de los reales (14 aciertos: 7,2 frente a 18,9), lo que confirma la concentración del público. Detalle y tablas en `docs/quiniela/backtest_ev.md`.

## Recolección de porcentajes del público

- **Fuente con histórico:** no encontrada. El archivo de ApuestaQuiniela solo guarda resúmenes por jornada; apuestas-deportivas.es y similares publican tablas de pronóstico sueltas (con incoherencias; no son una serie descargable). La API de SELAE (`estadisticas?jornada=N&temporada=AAAA`) es la fuente oficial; solo se ha usado para la jornada abierta.
- **Captura semanal:** `predecir_jornada.py` guarda automáticamente los % de la jornada abierta en `data/quiniela/publico/porcentajes_publico.csv` (y goles del Pleno en `porcentajes_pleno15.csv`) cada vez que se ejecuta y cambian. Conviene ejecutarlo el día de cierre para que el % sea el más cercano al cierre. Alternativa manual: `python src/quiniela/recolector_publico.py`.
- **Histórico retroactivo (sin probar):** `recolector_publico.py --historico --desde 2024-08-01` intenta bajar de la API los % de jornadas pasadas. Hay que ejecutarlo desde el PC de David (el entorno del agente no accede a SELAE) y comprobar si los % son finales o los actuales.
- Nota: la captura de la jornada 21 del 12/11/2026 procede de los JSON de ejemplo (`tests/fixtures/quiniela/`) y no de una descarga en vivo.

## Cómo se usa en el pipeline

`predecir_jornada.py` añade `propuesta_ev` al JSON (ver AGENTS.md) además de la propuesta de máxima probabilidad. Parámetros: `--apuestas` (nº de boletos; por defecto mediana de las últimas 20 tarjetas del archivo), `--bote` (€ de la Especial), `--lam-escala`, `--sin-ev`. La propuesta EV es un sistema de columna + dobles que maximiza el EV del modelo con el presupuesto, completado con las mejores columnas extra; lleva una advertencia explícita de sobreestimación.
