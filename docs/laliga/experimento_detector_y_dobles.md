# Detector de empates y ganancia real de dobles

Se comparan, en predicción walk-forward, el P(X) del modelo 1-X-2, el detector completo ya implementado y una logística mínima entrenada por división y temporada con solo diferencia absoluta de Elo y goles esperados. La logística usa exclusivamente partidos de temporadas anteriores. No hay cuotas como entrada.

Los intervalos se calculan remuestreando temporadas completas. Las jornadas se reconstruyen aproximadamente por el número cronológico de apariciones de cada equipo; se conservan grupos completos con 10 partidos SP1 u 11 SP2 y cada equipo una sola vez. No son identificadores oficiales y los aplazamientos pueden desplazar partidos. Se mide el acierto adicional por doble frente a la sencilla principal; no se calcula 13+ porque estas jornadas contienen 10 u 11 partidos, no 14 signos.

**Cautela:** el bloque 2021/22–2025/26 ya se usó en trabajos anteriores y no constituye test virgen. Úsese como comparación histórica; la confirmación definitiva requiere jornadas futuras congeladas de antemano.

## Comparación predictiva por división

Delta de log loss negativo favorece al modelo de la fila frente a su referencia (P(X) actual para los modelos alternativos). Los intervalos de delta y de AP son bootstrap por temporada.

| División | Periodo | Modelo | N | X real | media P(X) | Log loss | Brier | PR-AUC | Δ log loss vs P(X) | IC95% | Δ PR-AUC vs P(X) | IC95% | P(Δ AP>0) bootstrap |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X) Elo+forma | 1,900 | 26.16% | 25.13% | 0.5676 | 0.1906 | 0.301 | +0.0000 | — | +0.000 | — | — |
| SP1 | 21/22–25/26 (holdout ya examinado) | Detector completo | 1,900 | 26.16% | 25.93% | 0.5654 | 0.1898 | 0.308 | -0.0022 | -0.0050–+0.0008 | +0.007 | -0.013–+0.027 | 75.3% |
| SP1 | 21/22–25/26 (holdout ya examinado) | Logística mínima Elo+goles | 1,900 | 26.16% | 25.63% | 0.5669 | 0.1903 | 0.311 | -0.0007 | -0.0023–+0.0012 | +0.011 | -0.008–+0.023 | 89.4% |
| SP1 | hasta 20/21 (histórico) | P(X) Elo+forma | 4,180 | 24.52% | 23.21% | 0.5476 | 0.1820 | 0.291 | +0.0000 | — | +0.000 | — | — |
| SP1 | hasta 20/21 (histórico) | Detector completo | 4,180 | 24.52% | 23.98% | 0.5479 | 0.1823 | 0.282 | +0.0003 | -0.0028–+0.0042 | -0.009 | -0.026–+0.008 | 25.4% |
| SP1 | hasta 20/21 (histórico) | Logística mínima Elo+goles | 4,180 | 24.52% | 23.64% | 0.5486 | 0.1823 | 0.283 | +0.0010 | -0.0014–+0.0039 | -0.007 | -0.027–+0.016 | 30.8% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X) Elo+forma | 2,310 | 29.22% | 29.59% | 0.6035 | 0.2066 | 0.316 | +0.0000 | — | +0.000 | — | — |
| SP2 | 21/22–25/26 (holdout ya examinado) | Detector completo | 2,310 | 29.22% | 30.45% | 0.6037 | 0.2067 | 0.310 | +0.0002 | -0.0005–+0.0008 | -0.007 | -0.014–+0.006 | 10.3% |
| SP2 | 21/22–25/26 (holdout ya examinado) | Logística mínima Elo+goles | 2,310 | 29.22% | 30.43% | 0.6034 | 0.2065 | 0.312 | -0.0001 | -0.0016–+0.0012 | -0.004 | -0.014–+0.015 | 36.8% |
| SP2 | hasta 20/21 (histórico) | P(X) Elo+forma | 5,082 | 29.22% | 29.65% | 0.6038 | 0.2069 | 0.297 | +0.0000 | — | +0.000 | — | — |
| SP2 | hasta 20/21 (histórico) | Detector completo | 5,082 | 29.22% | 29.47% | 0.6034 | 0.2066 | 0.303 | -0.0004 | -0.0020–+0.0012 | +0.005 | +0.000–+0.011 | 98.2% |
| SP2 | hasta 20/21 (histórico) | Logística mínima Elo+goles | 5,082 | 29.22% | 28.80% | 0.6029 | 0.2064 | 0.308 | -0.0009 | -0.0032–+0.0012 | +0.011 | -0.005–+0.036 | 81.7% |

## Detector completo frente a logística mínima

Delta negativo de log loss favorece al detector. Bootstrap emparejado por temporada.

| División | Periodo | N | Δ log loss detector−mínimo (IC95%) | Δ PR-AUC detector−mínimo (IC95%) | P(Δ AP>0) |
|---|---|---:|---:|---:|---:|
| SP1 | 21/22–25/26 (holdout ya examinado) | 1,900 | -0.0015 (-0.0039–+0.0020) | -0.004 (-0.019–+0.019) | 35.0% |
| SP1 | hasta 20/21 (histórico) | 4,180 | -0.0007 (-0.0024–+0.0010) | -0.002 (-0.010–+0.005) | 28.4% |
| SP2 | 21/22–25/26 (holdout ya examinado) | 2,310 | +0.0003 (-0.0006–+0.0016) | -0.003 (-0.015–+0.004) | 17.4% |
| SP2 | hasta 20/21 (histórico) | 5,082 | +0.0005 (-0.0020–+0.0039) | -0.005 (-0.037–+0.012) | 36.0% |

## Calibración por tramos de P(X)

| División | Modelo | Tramo cuantílico | N | media P(X) | X real | Error real−predicho |
|---|---|---|---:|---:|---:|---:|
| SP1 | P(X) Elo+forma | (0.037, 0.197] | 1,216 | 15.01% | 15.30% | +0.29% |
| SP1 | P(X) Elo+forma | (0.197, 0.236] | 1,216 | 21.86% | 24.51% | +2.64% |
| SP1 | P(X) Elo+forma | (0.236, 0.262] | 1,216 | 24.95% | 25.82% | +0.87% |
| SP1 | P(X) Elo+forma | (0.262, 0.284] | 1,216 | 27.27% | 29.03% | +1.76% |
| SP1 | P(X) Elo+forma | (0.284, 0.355] | 1,216 | 29.96% | 30.51% | +0.55% |
| SP1 | Detector completo | (0.0412, 0.204] | 1,216 | 14.64% | 15.13% | +0.49% |
| SP1 | Detector completo | (0.204, 0.243] | 1,216 | 22.52% | 24.26% | +1.74% |
| SP1 | Detector completo | (0.243, 0.27] | 1,216 | 25.70% | 26.89% | +1.19% |
| SP1 | Detector completo | (0.27, 0.296] | 1,216 | 28.30% | 29.28% | +0.97% |
| SP1 | Detector completo | (0.296, 0.426] | 1,216 | 31.79% | 29.61% | -2.19% |
| SP1 | Logística mínima Elo+goles | (0.0785, 0.208] | 1,216 | 17.01% | 15.79% | -1.22% |
| SP1 | Logística mínima Elo+goles | (0.208, 0.239] | 1,216 | 22.47% | 24.42% | +1.95% |
| SP1 | Logística mínima Elo+goles | (0.239, 0.26] | 1,216 | 24.94% | 25.99% | +1.04% |
| SP1 | Logística mínima Elo+goles | (0.26, 0.282] | 1,216 | 27.04% | 27.88% | +0.84% |
| SP1 | Logística mínima Elo+goles | (0.282, 0.351] | 1,216 | 29.85% | 31.09% | +1.23% |
| SP2 | P(X) Elo+forma | (0.105, 0.266] | 1,479 | 23.68% | 24.95% | +1.27% |
| SP2 | P(X) Elo+forma | (0.266, 0.291] | 1,478 | 27.95% | 30.65% | +2.70% |
| SP2 | P(X) Elo+forma | (0.291, 0.31] | 1,478 | 30.09% | 30.51% | +0.42% |
| SP2 | P(X) Elo+forma | (0.31, 0.329] | 1,478 | 31.93% | 30.18% | -1.75% |
| SP2 | P(X) Elo+forma | (0.329, 0.435] | 1,479 | 34.49% | 29.82% | -4.67% |
| SP2 | Detector completo | (0.135, 0.267] | 1,479 | 24.08% | 24.95% | +0.87% |
| SP2 | Detector completo | (0.267, 0.291] | 1,478 | 27.95% | 30.11% | +2.16% |
| SP2 | Detector completo | (0.291, 0.31] | 1,478 | 30.08% | 30.11% | +0.03% |
| SP2 | Detector completo | (0.31, 0.33] | 1,478 | 31.99% | 30.24% | -1.75% |
| SP2 | Detector completo | (0.33, 0.47] | 1,479 | 34.77% | 30.70% | -4.07% |
| SP2 | Logística mínima Elo+goles | (0.105, 0.267] | 1,479 | 23.66% | 25.42% | +1.77% |
| SP2 | Logística mínima Elo+goles | (0.267, 0.29] | 1,478 | 27.98% | 27.20% | -0.78% |
| SP2 | Logística mínima Elo+goles | (0.29, 0.307] | 1,478 | 29.87% | 31.39% | +1.52% |
| SP2 | Logística mínima Elo+goles | (0.307, 0.323] | 1,478 | 31.47% | 31.73% | +0.26% |
| SP2 | Logística mínima Elo+goles | (0.323, 0.404] | 1,479 | 33.58% | 30.36% | -3.23% |

## Aciertos adicionales por doble en jornadas reconstruidas

Cada estrategia coloca el mismo k dobles por ventana. A y C cubren los dos signos con mayor probabilidad; B parte de A y sustituye el segundo signo por X si X queda a ≤6 puntos porcentuales. Ganancia observada = frecuencia con la que el signo añadido fue el resultado real; ganancia esperada = su probabilidad prevista.

| División | Periodo | Dobles/jornada | Regla | Jornadas aprox. | Dobles | Esperada | Real | Real−esperada (pp, IC95% por temporada) |
|---|---|---:|---|---:|---:|---:|---:|---:|
| SP1 | 21/22–25/26 (holdout ya examinado) | 1 | A top-k por P2 | 132 | 132 | 33.21% | 36.36% | +3.15 (-3.94–+10.49) |
| SP1 | 21/22–25/26 (holdout ya examinado) | 1 | B P2 + X cerca (6 pp) | 132 | 132 | 31.28% | 32.58% | +1.30 (-4.40–+9.18) |
| SP1 | 21/22–25/26 (holdout ya examinado) | 1 | C top-k por menor margen | 132 | 132 | 33.09% | 36.36% | +3.27 (-1.48–+8.20) |
| SP1 | 21/22–25/26 (holdout ya examinado) | 2 | A top-k por P2 | 132 | 264 | 32.21% | 34.47% | +2.26 (-1.74–+7.63) |
| SP1 | 21/22–25/26 (holdout ya examinado) | 2 | B P2 + X cerca (6 pp) | 132 | 264 | 30.33% | 31.06% | +0.73 (-3.16–+4.53) |
| SP1 | 21/22–25/26 (holdout ya examinado) | 2 | C top-k por menor margen | 132 | 264 | 32.16% | 34.85% | +2.69 (-0.66–+6.47) |
| SP1 | 21/22–25/26 (holdout ya examinado) | 3 | A top-k por P2 | 132 | 396 | 31.39% | 32.32% | +0.93 (-0.78–+3.46) |
| SP1 | 21/22–25/26 (holdout ya examinado) | 3 | B P2 + X cerca (6 pp) | 132 | 396 | 29.71% | 34.09% | +4.38 (+1.12–+7.12) |
| SP1 | 21/22–25/26 (holdout ya examinado) | 3 | C top-k por menor margen | 132 | 396 | 31.36% | 34.09% | +2.73 (+0.90–+4.66) |
| SP1 | hasta 20/21 (histórico) | 1 | A top-k por P2 | 358 | 358 | 33.45% | 28.77% | -4.68 (-7.68–-1.14) |
| SP1 | hasta 20/21 (histórico) | 1 | B P2 + X cerca (6 pp) | 358 | 358 | 31.87% | 30.17% | -1.70 (-5.41–+1.55) |
| SP1 | hasta 20/21 (histórico) | 1 | C top-k por menor margen | 358 | 358 | 33.27% | 29.05% | -4.22 (-7.88–-0.27) |
| SP1 | hasta 20/21 (histórico) | 2 | A top-k por P2 | 358 | 716 | 32.30% | 30.31% | -1.99 (-6.09–+1.53) |
| SP1 | hasta 20/21 (histórico) | 2 | B P2 + X cerca (6 pp) | 358 | 716 | 30.68% | 30.03% | -0.66 (-3.49–+1.76) |
| SP1 | hasta 20/21 (histórico) | 2 | C top-k por menor margen | 358 | 716 | 32.20% | 30.73% | -1.48 (-5.38–+2.38) |
| SP1 | hasta 20/21 (histórico) | 3 | A top-k por P2 | 358 | 1,074 | 31.37% | 31.19% | -0.18 (-3.15–+2.38) |
| SP1 | hasta 20/21 (histórico) | 3 | B P2 + X cerca (6 pp) | 358 | 1,074 | 29.89% | 31.28% | +1.39 (-0.94–+3.50) |
| SP1 | hasta 20/21 (histórico) | 3 | C top-k por menor margen | 358 | 1,074 | 31.30% | 30.54% | -0.76 (-3.71–+1.79) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 1 | A top-k por P2 | 191 | 191 | 33.80% | 29.84% | -3.96 (-9.04–+1.22) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 1 | B P2 + X cerca (6 pp) | 191 | 191 | 33.17% | 28.27% | -4.90 (-10.31–+0.47) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 1 | C top-k por menor margen | 191 | 191 | 33.50% | 32.46% | -1.04 (-7.69–+5.24) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 2 | A top-k por P2 | 191 | 382 | 33.41% | 30.89% | -2.52 (-7.73–+1.70) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 2 | B P2 + X cerca (6 pp) | 191 | 382 | 32.92% | 28.27% | -4.64 (-6.82–-2.65) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 2 | C top-k por menor margen | 191 | 382 | 33.22% | 31.41% | -1.81 (-7.39–+3.16) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 3 | A top-k por P2 | 191 | 573 | 33.06% | 31.24% | -1.82 (-5.67–+1.04) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 3 | B P2 + X cerca (6 pp) | 191 | 573 | 32.64% | 28.80% | -3.84 (-5.28–-2.55) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 3 | C top-k por menor margen | 191 | 573 | 32.93% | 30.89% | -2.04 (-6.61–+1.35) |
| SP2 | hasta 20/21 (histórico) | 1 | A top-k por P2 | 403 | 403 | 34.50% | 28.54% | -5.96 (-10.27–-1.53) |
| SP2 | hasta 20/21 (histórico) | 1 | B P2 + X cerca (6 pp) | 403 | 403 | 34.29% | 29.53% | -4.76 (-8.90–-0.62) |
| SP2 | hasta 20/21 (histórico) | 1 | C top-k por menor margen | 403 | 403 | 33.97% | 31.51% | -2.45 (-7.25–+2.48) |
| SP2 | hasta 20/21 (histórico) | 2 | A top-k por P2 | 403 | 806 | 33.95% | 31.14% | -2.80 (-6.79–+0.99) |
| SP2 | hasta 20/21 (histórico) | 2 | B P2 + X cerca (6 pp) | 403 | 806 | 33.69% | 32.38% | -1.31 (-4.82–+2.02) |
| SP2 | hasta 20/21 (histórico) | 2 | C top-k por menor margen | 403 | 806 | 33.61% | 31.27% | -2.35 (-5.11–+0.80) |
| SP2 | hasta 20/21 (histórico) | 3 | A top-k por P2 | 403 | 1,209 | 33.49% | 31.10% | -2.39 (-4.89–+0.15) |
| SP2 | hasta 20/21 (histórico) | 3 | B P2 + X cerca (6 pp) | 403 | 1,209 | 33.24% | 31.84% | -1.40 (-3.75–+0.82) |
| SP2 | hasta 20/21 (histórico) | 3 | C top-k por menor margen | 403 | 1,209 | 33.29% | 30.93% | -2.36 (-5.33–+0.85) |

### Diferencia pareada respecto a top-k por P2

Se comparan reglas sobre las mismas ventanas, con el mismo número de dobles. Un valor positivo favorece la alternativa en aciertos adicionales por doble.

| División | Periodo | Dobles/jornada | Comparación | Ventanas emparejadas | Δ esperado (pp) | Δ observado (pp, IC95% por temporada) |
|---|---|---:|---|---:|---:|---:|
| SP1 | 21/22–25/26 (holdout ya examinado) | 1 | B P2 + X cerca (6 pp) − A top-k por P2 | 132 | -1.93 | -3.79 (-16.79–+9.24) |
| SP1 | 21/22–25/26 (holdout ya examinado) | 1 | C top-k por menor margen − A top-k por P2 | 132 | -0.12 | +0.00 (-2.82–+3.28) |
| SP1 | 21/22–25/26 (holdout ya examinado) | 2 | B P2 + X cerca (6 pp) − A top-k por P2 | 132 | -1.88 | -3.41 (-9.72–+1.57) |
| SP1 | 21/22–25/26 (holdout ya examinado) | 2 | C top-k por menor margen − A top-k por P2 | 132 | -0.05 | +0.38 (-2.40–+2.94) |
| SP1 | 21/22–25/26 (holdout ya examinado) | 3 | B P2 + X cerca (6 pp) − A top-k por P2 | 132 | -1.68 | +1.77 (-0.45–+4.04) |
| SP1 | 21/22–25/26 (holdout ya examinado) | 3 | C top-k por menor margen − A top-k por P2 | 132 | -0.04 | +1.77 (-0.55–+4.70) |
| SP1 | hasta 20/21 (histórico) | 1 | B P2 + X cerca (6 pp) − A top-k por P2 | 358 | -1.58 | +1.40 (-2.82–+5.09) |
| SP1 | hasta 20/21 (histórico) | 1 | C top-k por menor margen − A top-k por P2 | 358 | -0.18 | +0.28 (-2.79–+3.65) |
| SP1 | hasta 20/21 (histórico) | 2 | B P2 + X cerca (6 pp) − A top-k por P2 | 358 | -1.62 | -0.28 (-4.00–+3.64) |
| SP1 | hasta 20/21 (histórico) | 2 | C top-k por menor margen − A top-k por P2 | 358 | -0.10 | +0.42 (-1.14–+1.76) |
| SP1 | hasta 20/21 (histórico) | 3 | B P2 + X cerca (6 pp) − A top-k por P2 | 358 | -1.48 | +0.09 (-2.56–+2.87) |
| SP1 | hasta 20/21 (histórico) | 3 | C top-k por menor margen − A top-k por P2 | 358 | -0.07 | -0.65 (-1.52–+0.10) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 1 | B P2 + X cerca (6 pp) − A top-k por P2 | 191 | -0.64 | -1.57 (-5.03–+1.10) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 1 | C top-k por menor margen − A top-k por P2 | 191 | -0.30 | +2.62 (+0.00–+5.61) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 2 | B P2 + X cerca (6 pp) − A top-k por P2 | 191 | -0.49 | -2.62 (-4.92–+0.26) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 2 | C top-k por menor margen − A top-k por P2 | 191 | -0.19 | +0.52 (-0.57–+1.55) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 3 | B P2 + X cerca (6 pp) − A top-k por P2 | 191 | -0.42 | -2.44 (-4.66–+0.00) |
| SP2 | 21/22–25/26 (holdout ya examinado) | 3 | C top-k por menor margen − A top-k por P2 | 191 | -0.13 | -0.35 (-1.74–+0.84) |
| SP2 | hasta 20/21 (histórico) | 1 | B P2 + X cerca (6 pp) − A top-k por P2 | 403 | -0.20 | +0.99 (-0.94–+2.99) |
| SP2 | hasta 20/21 (histórico) | 1 | C top-k por menor margen − A top-k por P2 | 403 | -0.53 | +2.98 (-0.47–+5.65) |
| SP2 | hasta 20/21 (histórico) | 2 | B P2 + X cerca (6 pp) − A top-k por P2 | 403 | -0.26 | +1.24 (-1.71–+4.44) |
| SP2 | hasta 20/21 (histórico) | 2 | C top-k por menor margen − A top-k por P2 | 403 | -0.33 | +0.12 (-1.45–+1.85) |
| SP2 | hasta 20/21 (histórico) | 3 | B P2 + X cerca (6 pp) − A top-k por P2 | 403 | -0.25 | +0.74 (-1.07–+2.64) |
| SP2 | hasta 20/21 (histórico) | 3 | C top-k por menor margen − A top-k por P2 | 403 | -0.19 | -0.17 (-1.70–+1.25) |


## Calibración del segundo signo antes de seleccionar partidos

En cada partido se ordenan las tres probabilidades y se mide si el resultado real coincide con el signo rankeado segundo. La fila 'todos los partidos' separa la calibración general de la selección top-k. Los intervalos se remuestrean por temporada; los tramos de p2 sirven para detectar errores que cambien según la probabilidad secundaria.

| División | Periodo | Selección | N | p2 media | acierto real | real−p2 (pp, IC95% por temporada) |
|---|---|---:|---:|---:|---:|---:|
| SP1 | 21/22–25/26 (ya examinado) | todos los partidos | 1,900 | 26.21% | 26.16% | -0.05 (-1.23–+0.98) |
| SP1 | 21/22–25/26 (ya examinado) | p2 tramo (0.093, 0.218] | 380 | 18.05% | 17.37% | -0.68 (-2.61–+1.68) |
| SP1 | 21/22–25/26 (ya examinado) | p2 tramo (0.218, 0.255] | 380 | 23.79% | 25.53% | +1.73 (-4.43–+6.36) |
| SP1 | 21/22–25/26 (ya examinado) | p2 tramo (0.255, 0.281] | 380 | 26.79% | 28.16% | +1.36 (-0.67–+3.41) |
| SP1 | 21/22–25/26 (ya examinado) | p2 tramo (0.281, 0.308] | 380 | 29.41% | 26.05% | -3.36 (-7.11–+1.26) |
| SP1 | 21/22–25/26 (ya examinado) | p2 tramo (0.308, 0.378] | 380 | 32.99% | 33.68% | +0.70 (-4.35–+4.91) |
| SP1 | hasta 20/21 | todos los partidos | 4,180 | 24.72% | 23.85% | -0.87 (-1.68–-0.10) |
| SP1 | hasta 20/21 | p2 tramo (0.0373, 0.196] | 836 | 14.44% | 13.76% | -0.68 (-2.24–+0.90) |
| SP1 | hasta 20/21 | p2 tramo (0.196, 0.238] | 836 | 21.82% | 21.77% | -0.05 (-2.38–+2.55) |
| SP1 | hasta 20/21 | p2 tramo (0.238, 0.271] | 836 | 25.57% | 23.92% | -1.64 (-3.72–+0.75) |
| SP1 | hasta 20/21 | p2 tramo (0.271, 0.306] | 836 | 28.82% | 29.55% | +0.73 (-1.55–+3.34) |
| SP1 | hasta 20/21 | p2 tramo (0.306, 0.404] | 836 | 32.98% | 30.26% | -2.72 (-5.36–-0.28) |
| SP2 | 21/22–25/26 (ya examinado) | todos los partidos | 2,310 | 29.69% | 29.39% | -0.30 (-3.19–+1.96) |
| SP2 | 21/22–25/26 (ya examinado) | p2 tramo (0.162, 0.269] | 462 | 24.27% | 25.54% | +1.28 (-1.60–+6.87) |
| SP2 | 21/22–25/26 (ya examinado) | p2 tramo (0.269, 0.293] | 462 | 28.22% | 29.44% | +1.21 (-3.75–+6.42) |
| SP2 | 21/22–25/26 (ya examinado) | p2 tramo (0.293, 0.312] | 462 | 30.27% | 28.14% | -2.13 (-4.07–-0.16) |
| SP2 | 21/22–25/26 (ya examinado) | p2 tramo (0.312, 0.328] | 462 | 31.98% | 31.82% | -0.16 (-4.79–+4.19) |
| SP2 | 21/22–25/26 (ya examinado) | p2 tramo (0.328, 0.362] | 462 | 33.71% | 32.03% | -1.67 (-5.28–+2.20) |
| SP2 | hasta 20/21 | todos los partidos | 5,082 | 29.69% | 29.77% | +0.09 (-1.50–+1.64) |
| SP2 | hasta 20/21 | p2 tramo (0.105, 0.266] | 1,017 | 23.53% | 25.07% | +1.55 (-1.11–+5.00) |
| SP2 | hasta 20/21 | p2 tramo (0.266, 0.292] | 1,016 | 27.99% | 30.22% | +2.22 (+0.01–+4.52) |
| SP2 | hasta 20/21 | p2 tramo (0.292, 0.313] | 1,016 | 30.31% | 30.91% | +0.59 (-1.72–+2.68) |
| SP2 | hasta 20/21 | p2 tramo (0.313, 0.331] | 1,016 | 32.28% | 31.00% | -1.27 (-3.57–+1.37) |
| SP2 | hasta 20/21 | p2 tramo (0.331, 0.406] | 1,017 | 34.32% | 31.66% | -2.66 (-5.08–-0.03) |

### Potencia aproximada del diagnóstico

Referencia optimista de ensayos independientes (no contempla la correlación dentro de temporada); el bootstrap por temporada es el intervalo empírico. MDE 95% es el semiancho aproximado de un IC; MDE con 80% de potencia añade el requisito de potencia estadística.

| División | k de referencia | n aprox. | Error típico (pp) | MDE 95% (pp) | MDE con 80% potencia (pp) |
|---|---:|---:|---:|---:|---:|
| SP1 | 1 | 450 | 2.05 | 4.01 | 5.73 |
| SP1 | 3 | 1,300 | 1.20 | 2.36 | 3.37 |
| SP2 | 1 | 450 | 2.15 | 4.22 | 6.03 |
| SP2 | 3 | 1,300 | 1.27 | 2.48 | 3.55 |

## Sesgo de selección: k y tamaño del entrenamiento

Residual = acierto real del segundo signo menos su probabilidad prevista; valores negativos indican sobreestimación. k=1−k=3 es una comparación emparejada por temporada; el IC remuestrea temporadas. Spearman contra partidos previos es descriptivo, con pocas temporadas independientes.

| División | k | Temporadas | Residual medio (pp) | Mediana (pp) | Spearman vs partidos previos | k1−k3 (IC95%, en k=1) |
|---|---:|---:|---:|---:|---:|---:|
| SP1 | 1 | 16 | -2.06 | -5.14 | +0.47 | -2.10 (-6.07–+2.16) |
| SP1 | 2 | 16 | -0.73 | +1.64 | +0.47 | — |
| SP1 | 3 | 16 | +0.04 | +1.19 | +0.05 | — |
| SP2 | 1 | 16 | -5.70 | -5.98 | +0.20 | -3.44 (-5.89–-0.94) |
| SP2 | 2 | 16 | -2.80 | -1.35 | +0.30 | — |
| SP2 | 3 | 16 | -2.27 | -1.69 | +0.22 | — |

## Cobertura de jornadas reconstruidas

| Temporada | División | Partidos disponibles | Jornadas aprox. completas | Partidos cubiertos | Cobertura |
|---|---|---:|---:|---:|---:|
| 10-11 | SP1 | 380 | 38 | 380 | 100.0% |
| 10-11 | SP2 | 462 | 39 | 429 | 92.9% |
| 11-12 | SP1 | 380 | 34 | 340 | 89.5% |
| 11-12 | SP2 | 462 | 40 | 440 | 95.2% |
| 12-13 | SP1 | 380 | 34 | 340 | 89.5% |
| 12-13 | SP2 | 462 | 40 | 440 | 95.2% |
| 13-14 | SP1 | 380 | 36 | 360 | 94.7% |
| 13-14 | SP2 | 462 | 42 | 462 | 100.0% |
| 14-15 | SP1 | 380 | 36 | 360 | 94.7% |
| 14-15 | SP2 | 462 | 37 | 407 | 88.1% |
| 15-16 | SP1 | 380 | 36 | 360 | 94.7% |
| 15-16 | SP2 | 462 | 40 | 440 | 95.2% |
| 16-17 | SP1 | 380 | 32 | 320 | 84.2% |
| 16-17 | SP2 | 462 | 38 | 418 | 90.5% |
| 17-18 | SP1 | 380 | 33 | 330 | 86.8% |
| 17-18 | SP2 | 462 | 36 | 396 | 85.7% |
| 18-19 | SP1 | 380 | 36 | 360 | 94.7% |
| 18-19 | SP2 | 462 | 42 | 462 | 100.0% |
| 19-20 | SP1 | 380 | 34 | 340 | 89.5% |
| 19-20 | SP2 | 462 | 31 | 341 | 73.8% |
| 20-21 | SP1 | 380 | 9 | 90 | 23.7% |
| 20-21 | SP2 | 462 | 18 | 198 | 42.9% |
| 21-22 | SP1 | 380 | 19 | 190 | 50.0% |
| 21-22 | SP2 | 462 | 40 | 440 | 95.2% |
| 22-23 | SP1 | 380 | 36 | 360 | 94.7% |
| 22-23 | SP2 | 462 | 42 | 462 | 100.0% |
| 23-24 | SP1 | 380 | 29 | 290 | 76.3% |
| 23-24 | SP2 | 462 | 40 | 440 | 95.2% |
| 24-25 | SP1 | 380 | 22 | 220 | 57.9% |
| 24-25 | SP2 | 462 | 33 | 363 | 78.6% |
| 25-26 | SP1 | 380 | 26 | 260 | 68.4% |
| 25-26 | SP2 | 462 | 36 | 396 | 85.7% |

## Lectura

El top-k por segunda probabilidad mide directamente la cantidad esperada de aciertos añadidos. El margen pequeño es otra regla para localizar partidos disputados, pero no necesariamente maximiza la probabilidad del signo que se añade. La regla que fuerza X debe juzgarse por la ganancia observada frente a su P añadida y por las diferencias emparejadas de jornada; no basta con que marque más empates.

La decisión siguiente depende de estos resultados: si el detector completo no mejora log loss/Brier frente a P(X) base ni a la logística mínima, se simplifica el predictor de empates; si A, B o C no mejora la ganancia adicional por doble de forma estable entre temporadas, se conserva A/top-k por P2 como regla simple.

Datos: `data\laliga\comparacion_modelos_empate.csv`, `data\laliga\calibracion_detector_x_division.csv`, `data/laliga/comparacion_detector_vs_logistica_minima.csv`, `data\laliga\hit_gain_dobles_jornadas_liga.csv`, `data\laliga\comparacion_pareada_reglas_dobles.csv`, `data\laliga\sesgo_seleccion_dobles_por_temporada.csv`, `data\laliga\sesgo_seleccion_dobles_por_k.csv`, `data\laliga\cobertura_jornadas_reconstruidas.csv`.
