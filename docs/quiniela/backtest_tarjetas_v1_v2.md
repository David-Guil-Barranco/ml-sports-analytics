# Backtest de tarjetas oficiales: v1 frente a v2

**Aviso sobre los datos de premios:** `data/quiniela/premios_apuestaquiniela_2024_2026.csv` procede de un archivo de TERCEROS (ApuestaQuiniela), con validación aritmética básica y sin contraste con los boletines oficiales de SELAE; se excluyeron 5 fichas por calidad. El ROI es orientativo, no un resultado verificado.

Mismo protocolo que `docs/quiniela/backtest_premios_modelo_2024_2026.md`: 62 tarjetas completas (868 partidos) de 2024/25 y 2025/26; probabilidades congeladas el viernes 00:00 de la semana de cada tarjeta (aplazados consultados en el corte original); modelos ajustados solo con temporadas anteriores; columnas a 0,75 €; se liquida con el signo oficial; solo premios de 10 a 14 aciertos (sin Pleno al 15 ni Elige8). El v1 recomputado coincide con el archivado (ver controles en la salida del script). La componente Poisson/Dixon-Coles del v2 viene de la evaluación walk-forward por temporada (ajustada con temporadas anteriores, sin actualización semanal).

## Calidad de las probabilidades en los 868 partidos de tarjeta

| Modelo | Acierto (signo oficial) | Acierto (resultado jugado) | Log loss | Brier |
|---|---:|---:|---:|---:|
| v1 (Elo + forma/goles) | 48.27% | 48.50% | 1.0249 | 0.6144 |
| Elo v2 + forma/goles | 48.50% | 48.62% | 1.0218 | 0.6121 |
| v2 (ensamble) | 47.93% | 48.04% | 1.0179 | 0.6093 |

## Carteras por estrategia y presupuesto (62 tarjetas)

| Modelo | Estrategia | Presupuesto | Máx. aciertos medio | Tarjetas 13+ | Tarjetas 14 | Coste | Premios | Neto | ROI |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v1 (Elo + forma/goles) | Máxima probabilidad conjunta | 10 € | 8.02 | 1 | 0 | 604.50 € | 136.31 € | -468.19 € | -77.5% |
| v2 (ensamble) | Máxima probabilidad conjunta | 10 € | 7.87 | 1 | 0 | 604.50 € | 169.22 € | -435.28 € | -72.0% |
| v1 (Elo + forma/goles) | Máxima probabilidad conjunta | 100 € | 9.13 | 1 | 1 | 6184.50 € | 3428.42 € | -2756.08 € | -44.6% |
| v2 (ensamble) | Máxima probabilidad conjunta | 100 € | 9.08 | 1 | 1 | 6184.50 € | 3615.66 € | -2568.84 € | -41.5% |
| v1 (Elo + forma/goles) | Máxima probabilidad conjunta | 1000 € | 10.34 | 4 | 1 | 61984.50 € | 17636.74 € | -44347.76 € | -71.5% |
| v2 (ensamble) | Máxima probabilidad conjunta | 1000 € | 10.34 | 4 | 1 | 61984.50 € | 19261.39 € | -42723.11 € | -68.9% |
| v1 (Elo + forma/goles) | Sistema optimizado para 13+ | 10 € | 7.95 | 1 | 0 | 604.50 € | 137.80 € | -466.70 € | -77.2% |
| v2 (ensamble) | Sistema optimizado para 13+ | 10 € | 8.02 | 1 | 0 | 604.50 € | 139.50 € | -465.00 € | -76.9% |
| v1 (Elo + forma/goles) | Sistema optimizado para 13+ | 100 € | 8.85 | 1 | 1 | 6184.50 € | 2899.82 € | -3284.68 € | -53.1% |
| v2 (ensamble) | Sistema optimizado para 13+ | 100 € | 8.97 | 1 | 0 | 6184.50 € | 933.99 € | -5250.51 € | -84.9% |
| v1 (Elo + forma/goles) | Sistema optimizado para 13+ | 1000 € | 10.16 | 2 | 1 | 61984.50 € | 8302.24 € | -53682.26 € | -86.6% |
| v2 (ensamble) | Sistema optimizado para 13+ | 1000 € | 10.47 | 5 | 1 | 61984.50 € | 12991.14 € | -48993.36 € | -79.0% |

## Diferencia v2 - v1 por tarjeta (bootstrap sobre las 62 tarjetas)

| Estrategia | Presupuesto | Δ máx. aciertos [IC95%] | Δ neto por tarjeta € [IC95%] |
|---|---:|---|---|
| Máxima probabilidad conjunta | 10 € | -0.15 [-0.35, +0.06] | +0.53 [-0.81, +2.52] |
| Máxima probabilidad conjunta | 100 € | -0.05 [-0.26, +0.16] | +3.02 [-11.30, +20.72] |
| Máxima probabilidad conjunta | 1000 € | +0.00 [-0.18, +0.18] | +26.20 [-138.91, +197.02] |
| Sistema optimizado para 13+ | 10 € | +0.06 [-0.19, +0.31] | +0.03 [-1.54, +1.66] |
| Sistema optimizado para 13+ | 100 € | +0.11 [-0.16, +0.39] | -31.71 [-114.37, +16.15] |
| Sistema optimizado para 13+ | 1000 € | +0.31 [+0.06, +0.55] | +75.63 [-12.61, +192.58] |

## Lectura

Con 62 tarjetas, un puñado de 13+ decide el ROI, y esos premios dependen de la recaudación, del bote y del reparto entre acertantes (datos de terceros). Las diferencias entre v1 y v2 en ROI son ruido salvo que su intervalo excluya 0 y aun así no prueban ventaja futura. La mejora de v2 se juzga mejor en log loss por partido (tabla de arriba y `docs/historico/informe_mejoras_2026-11-12.md`). Ninguna estrategia es rentable: la Quiniela devuelve el 55 % de lo recaudado.

Detalle: `data/quiniela/v2/`.
