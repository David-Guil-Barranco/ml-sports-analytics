# Backtest de carteras de máximo EV (público ESTIMADO)

**Aviso de datos:** los premios y ganadores proceden del archivo de TERCEROS (ApuestaQuiniela); no hay porcentajes de público por signo de jornadas pasadas en el repositorio. El público se aproxima con un modelo ajustado al número real de acertantes por categoría (ver abajo). No se incluye Pleno al 15 / Categoría Especial. Resultado orientativo.

## Calibración del público estimado

q = softmax(gamma*log p + sesgo), gamma = 1.81, sesgo X = +0.27, sesgo 2 = +0.32; factores kappa (acertantes reales / predichos) para 14..10 aciertos: 0.82, 0.93, 1.00, 1.03, 1.07. Error cuadrático medio en log(1+acertantes): 0.62 calibrado frente a 0.80 sin calibrar.

| Categoría | Acertantes medios reales | Predichos calibrados | Predichos sin calibrar | Correlación (log) |
|---|---:|---:|---:|---:|
| 14 | 18.9 | 11.6 | 7.2 | 0.91 |
| 13 | 429.1 | 280.2 | 165.4 | 0.92 |
| 12 | 3,967.5 | 2,986.4 | 1,751.6 | 0.92 |
| 11 | 22,398.9 | 18,733.7 | 11,356.4 | 0.92 |
| 10 | 87,884.1 | 80,111.6 | 50,344.8 | 0.92 |

Que el modelo con público independiente sin calibrar se desvíe de los acertantes reales confirma que el público real está más concentrado (correlacionado) que el supuesto independiente: sin calibrar, el EV de columnas casi modales estaría sobreestimado.

## Resultado (62 tarjetas; premios reales; columnas a 0,75 €)

| Presupuesto | Estrategia | Coste | Premios reales | ROI real | EV del modelo (ROI) | Máx. aciertos medio |
|---:|---|---:|---:|---:|---:|---:|
| 10 € | max_ev | 604 € | 168 € | -72.2% | +13.2% | 6.77 |
| 10 € | max_prob | 604 € | 169 € | -72.0% | -58.0% | 7.87 |
| 100 € | max_ev | 6,184 € | 2,130 € | -65.6% | -2.9% | 8.08 |
| 100 € | max_prob | 6,184 € | 3,616 € | -41.5% | -59.7% | 9.08 |
| 1000 € | max_ev | 61,984 € | 11,919 € | -80.8% | -36.4% | 9.31 |
| 1000 € | max_prob | 61,984 € | 19,261 € | -68.9% | -60.3% | 10.34 |

## Diferencia max_ev - max_prob por tarjeta (bootstrap sobre tarjetas)

| Presupuesto | Δ premio real por tarjeta € [IC95%] |
|---:|---|
| 10 € | -0.01 [-5.15, +6.44] |
| 100 € | -23.96 [-128.73, +53.45] |
| 1000 € | -118.43 [-315.92, +49.13] |

## Lectura

Ver la sección de conclusiones de `docs/quiniela/ev_pari_mutuel.md`. Un ROI real positivo en estas 62 tarjetas no se interpreta como ventaja salvo que se mantenga con públicos reales y fuera de muestra.
