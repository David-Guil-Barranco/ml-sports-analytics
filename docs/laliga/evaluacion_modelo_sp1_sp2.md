# Backtest 1-X-2 de Primera y Segunda españolas

Fuente: 15,156 partidos finalizados de los CSV Football-Data SP1/SP2, temporadas 2008/09–2025/26. No se lee el histórico Quiniela ni se usan cuotas como variables. La temporada 2008/09 se usa como historial inicial; se generan 14,314 predicciones walk-forward para 2009/10–2025/26. Cada predicción se calcula antes de actualizar los ratings con el resultado del partido (y los partidos simultáneos se predicen juntos).

## Resultado total fuera de muestra

| Modelo | Partidos evaluados | Acierto 1-X-2 | Log loss ↓ | Brier ↓ |
|---|---:|---:|---:|---:|
| Elo + forma/goles (SP1+SP2) | 14,314 | 48.57% | 1.0241 | 0.6142 |
| Elo + forma/goles + corrección aprendida | 14,314 | 48.70% | 1.0243 | 0.6143 |
| Elo (SP1+SP2) | 14,314 | 48.67% | 1.0253 | 0.6151 |
| Elo + forma/goles (solo división) | 14,314 | 48.49% | 1.0251 | 0.6148 |
| Frecuencia histórica división | 14,314 | 46.05% | 1.0632 | 0.6420 |

## Referencia de mercado (mismos partidos)

Partidos con cuota media disponible: 14,293 de 14,314. Las cuotas solo se usan para evaluar, nunca como variables del modelo; Football-Data no guarda la hora de captura de la cuota media, así que es una referencia orientativa.

| Predictor | Partidos | Acierto 1-X-2 | Log loss ↓ | Brier ↓ |
|---|---:|---:|---:|---:|
| Mercado (cuota media sin margen) | 14,293 | 50.48% | 0.9992 | 0.5974 |
| Elo + forma/goles (SP1+SP2) | 14,293 | 48.52% | 1.0245 | 0.6144 |
| Elo (SP1+SP2) | 14,293 | 48.61% | 1.0259 | 0.6155 |

Peso óptimo del modelo en una mezcla log-lineal con el mercado, elegido solo con temporadas anteriores (0 = el modelo no añade información al mercado):

12-13: 0.00, 13-14: 0.00, 14-15: 0.00, 15-16: 0.00, 16-17: 0.00, 17-18: 0.00, 18-19: 0.00, 19-20: 0.00, 20-21: 0.00, 21-22: 0.00, 22-23: 0.00, 23-24: 0.00, 24-25: 0.00, 25-26: 0.00

Signo X como más probable: mercado 0.34%, modelo 2.79%, frente a una tasa real de empates de 27.44%. Que la X casi nunca sea el signo modal es lo esperable también para el mercado, no un defecto del modelo.

## Resultados por temporada y división

| Temporada | División | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ |
|---|---|---|---:|---:|---:|---:|
| 09-10 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 55.26% | 0.9629 | 0.5709 |
| 09-10 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 55.26% | 0.9629 | 0.5709 |
| 09-10 | SP1 | Elo (SP1+SP2) | 380 | 56.32% | 0.9841 | 0.5848 |
| 09-10 | SP1 | Elo + forma/goles (solo división) | 380 | 52.63% | 0.9818 | 0.5847 |
| 09-10 | SP1 | Frecuencia histórica división | 380 | 51.05% | 1.0410 | 0.6246 |
| 09-10 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 40.91% | 1.0887 | 0.6585 |
| 09-10 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 40.91% | 1.0887 | 0.6585 |
| 09-10 | SP2 | Elo (SP1+SP2) | 462 | 42.21% | 1.0801 | 0.6524 |
| 09-10 | SP2 | Elo + forma/goles (solo división) | 462 | 40.69% | 1.1036 | 0.6671 |
| 09-10 | SP2 | Frecuencia histórica división | 462 | 43.72% | 1.0718 | 0.6485 |
| 10-11 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 58.68% | 0.9480 | 0.5608 |
| 10-11 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 58.16% | 0.9539 | 0.5636 |
| 10-11 | SP1 | Elo (SP1+SP2) | 380 | 58.16% | 0.9491 | 0.5604 |
| 10-11 | SP1 | Elo + forma/goles (solo división) | 380 | 58.16% | 0.9573 | 0.5676 |
| 10-11 | SP1 | Frecuencia histórica división | 380 | 51.84% | 1.0238 | 0.6143 |
| 10-11 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 47.19% | 1.0355 | 0.6217 |
| 10-11 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 46.97% | 1.0368 | 0.6227 |
| 10-11 | SP2 | Elo (SP1+SP2) | 462 | 47.40% | 1.0337 | 0.6195 |
| 10-11 | SP2 | Elo + forma/goles (solo división) | 462 | 46.54% | 1.0347 | 0.6211 |
| 10-11 | SP2 | Frecuencia histórica división | 462 | 48.05% | 1.0549 | 0.6362 |
| 11-12 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 55.26% | 0.9646 | 0.5727 |
| 11-12 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 54.74% | 0.9646 | 0.5728 |
| 11-12 | SP1 | Elo (SP1+SP2) | 380 | 55.00% | 0.9714 | 0.5772 |
| 11-12 | SP1 | Elo + forma/goles (solo división) | 380 | 55.26% | 0.9689 | 0.5743 |
| 11-12 | SP1 | Frecuencia histórica división | 380 | 49.47% | 1.0446 | 0.6283 |
| 11-12 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 48.48% | 1.0360 | 0.6201 |
| 11-12 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 48.48% | 1.0348 | 0.6194 |
| 11-12 | SP2 | Elo (SP1+SP2) | 462 | 46.54% | 1.0386 | 0.6224 |
| 11-12 | SP2 | Elo + forma/goles (solo división) | 462 | 47.19% | 1.0388 | 0.6237 |
| 11-12 | SP2 | Frecuencia histórica división | 462 | 46.75% | 1.0681 | 0.6441 |
| 12-13 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 54.74% | 0.9763 | 0.5797 |
| 12-13 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 54.47% | 0.9780 | 0.5808 |
| 12-13 | SP1 | Elo (SP1+SP2) | 380 | 53.95% | 0.9713 | 0.5774 |
| 12-13 | SP1 | Elo + forma/goles (solo división) | 380 | 54.74% | 0.9815 | 0.5814 |
| 12-13 | SP1 | Frecuencia histórica división | 380 | 49.74% | 1.0385 | 0.6248 |
| 12-13 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 48.48% | 1.0394 | 0.6244 |
| 12-13 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 48.70% | 1.0382 | 0.6237 |
| 12-13 | SP2 | Elo (SP1+SP2) | 462 | 47.84% | 1.0382 | 0.6236 |
| 12-13 | SP2 | Elo + forma/goles (solo división) | 462 | 49.78% | 1.0379 | 0.6233 |
| 12-13 | SP2 | Frecuencia histórica división | 462 | 49.35% | 1.0471 | 0.6304 |
| 13-14 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 52.11% | 0.9726 | 0.5770 |
| 13-14 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 52.63% | 0.9749 | 0.5785 |
| 13-14 | SP1 | Elo (SP1+SP2) | 380 | 51.84% | 0.9708 | 0.5768 |
| 13-14 | SP1 | Elo + forma/goles (solo división) | 380 | 52.63% | 0.9831 | 0.5821 |
| 13-14 | SP1 | Frecuencia histórica división | 380 | 47.11% | 1.0554 | 0.6373 |
| 13-14 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 42.42% | 1.0996 | 0.6672 |
| 13-14 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 42.21% | 1.1009 | 0.6685 |
| 13-14 | SP2 | Elo (SP1+SP2) | 462 | 42.86% | 1.0958 | 0.6648 |
| 13-14 | SP2 | Elo + forma/goles (solo división) | 462 | 42.42% | 1.0985 | 0.6669 |
| 13-14 | SP2 | Frecuencia histórica división | 462 | 43.29% | 1.0787 | 0.6530 |
| 14-15 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 55.26% | 0.9408 | 0.5548 |
| 14-15 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 55.79% | 0.9419 | 0.5557 |
| 14-15 | SP1 | Elo (SP1+SP2) | 380 | 53.95% | 0.9568 | 0.5662 |
| 14-15 | SP1 | Elo + forma/goles (solo división) | 380 | 55.00% | 0.9382 | 0.5527 |
| 14-15 | SP1 | Frecuencia histórica división | 380 | 45.00% | 1.0694 | 0.6472 |
| 14-15 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 46.75% | 1.0494 | 0.6329 |
| 14-15 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 46.75% | 1.0502 | 0.6332 |
| 14-15 | SP2 | Elo (SP1+SP2) | 462 | 46.75% | 1.0478 | 0.6311 |
| 14-15 | SP2 | Elo + forma/goles (solo división) | 462 | 46.54% | 1.0492 | 0.6323 |
| 14-15 | SP2 | Frecuencia histórica división | 462 | 45.24% | 1.0672 | 0.6449 |
| 15-16 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 52.63% | 0.9671 | 0.5746 |
| 15-16 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 52.37% | 0.9667 | 0.5744 |
| 15-16 | SP1 | Elo (SP1+SP2) | 380 | 52.89% | 0.9690 | 0.5751 |
| 15-16 | SP1 | Elo + forma/goles (solo división) | 380 | 51.58% | 0.9680 | 0.5763 |
| 15-16 | SP1 | Frecuencia histórica división | 380 | 48.16% | 1.0511 | 0.6333 |
| 15-16 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 43.72% | 1.0675 | 0.6463 |
| 15-16 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 44.59% | 1.0685 | 0.6469 |
| 15-16 | SP2 | Elo (SP1+SP2) | 462 | 45.02% | 1.0643 | 0.6438 |
| 15-16 | SP2 | Elo + forma/goles (solo división) | 462 | 44.59% | 1.0634 | 0.6431 |
| 15-16 | SP2 | Frecuencia histórica división | 462 | 45.24% | 1.0652 | 0.6438 |
| 16-17 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 55.26% | 0.9401 | 0.5539 |
| 16-17 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 55.53% | 0.9398 | 0.5539 |
| 16-17 | SP1 | Elo (SP1+SP2) | 380 | 56.58% | 0.9398 | 0.5545 |
| 16-17 | SP1 | Elo + forma/goles (solo división) | 380 | 55.00% | 0.9399 | 0.5545 |
| 16-17 | SP1 | Frecuencia histórica división | 380 | 47.63% | 1.0524 | 0.6347 |
| 16-17 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 45.45% | 1.0614 | 0.6414 |
| 16-17 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 45.67% | 1.0621 | 0.6418 |
| 16-17 | SP2 | Elo (SP1+SP2) | 462 | 45.67% | 1.0599 | 0.6406 |
| 16-17 | SP2 | Elo + forma/goles (solo división) | 462 | 45.89% | 1.0575 | 0.6391 |
| 16-17 | SP2 | Frecuencia histórica división | 462 | 46.54% | 1.0565 | 0.6379 |
| 17-18 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 55.53% | 0.9681 | 0.5749 |
| 17-18 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 55.53% | 0.9683 | 0.5751 |
| 17-18 | SP1 | Elo (SP1+SP2) | 380 | 55.00% | 0.9696 | 0.5765 |
| 17-18 | SP1 | Elo + forma/goles (solo división) | 380 | 54.47% | 0.9656 | 0.5738 |
| 17-18 | SP1 | Frecuencia histórica división | 380 | 47.11% | 1.0537 | 0.6361 |
| 17-18 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 47.84% | 1.0346 | 0.6213 |
| 17-18 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 48.48% | 1.0342 | 0.6211 |
| 17-18 | SP2 | Elo (SP1+SP2) | 462 | 48.27% | 1.0407 | 0.6259 |
| 17-18 | SP2 | Elo + forma/goles (solo división) | 462 | 48.05% | 1.0367 | 0.6234 |
| 17-18 | SP2 | Frecuencia histórica división | 462 | 48.27% | 1.0497 | 0.6327 |
| 18-19 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 45.26% | 1.0349 | 0.6201 |
| 18-19 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 45.26% | 1.0336 | 0.6192 |
| 18-19 | SP1 | Elo (SP1+SP2) | 380 | 45.26% | 1.0374 | 0.6232 |
| 18-19 | SP1 | Elo + forma/goles (solo división) | 380 | 44.47% | 1.0368 | 0.6210 |
| 18-19 | SP1 | Frecuencia histórica división | 380 | 44.21% | 1.0819 | 0.6542 |
| 18-19 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 44.37% | 1.0427 | 0.6288 |
| 18-19 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 45.45% | 1.0430 | 0.6290 |
| 18-19 | SP2 | Elo (SP1+SP2) | 462 | 46.54% | 1.0421 | 0.6290 |
| 18-19 | SP2 | Elo + forma/goles (solo división) | 462 | 44.37% | 1.0460 | 0.6306 |
| 18-19 | SP2 | Frecuencia histórica división | 462 | 45.02% | 1.0658 | 0.6443 |
| 19-20 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 49.47% | 1.0105 | 0.6052 |
| 19-20 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 48.95% | 1.0098 | 0.6048 |
| 19-20 | SP1 | Elo (SP1+SP2) | 380 | 49.47% | 1.0127 | 0.6068 |
| 19-20 | SP1 | Elo + forma/goles (solo división) | 380 | 50.26% | 1.0091 | 0.6043 |
| 19-20 | SP1 | Frecuencia histórica división | 380 | 45.79% | 1.0695 | 0.6457 |
| 19-20 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 40.48% | 1.1004 | 0.6692 |
| 19-20 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 40.26% | 1.1015 | 0.6700 |
| 19-20 | SP2 | Elo (SP1+SP2) | 462 | 41.34% | 1.1026 | 0.6712 |
| 19-20 | SP2 | Elo + forma/goles (solo división) | 462 | 39.83% | 1.0962 | 0.6662 |
| 19-20 | SP2 | Frecuencia histórica división | 462 | 40.69% | 1.0875 | 0.6600 |
| 20-21 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 52.11% | 1.0147 | 0.6072 |
| 20-21 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 52.11% | 1.0125 | 0.6059 |
| 20-21 | SP1 | Elo (SP1+SP2) | 380 | 50.79% | 1.0159 | 0.6081 |
| 20-21 | SP1 | Elo + forma/goles (solo división) | 380 | 50.79% | 1.0138 | 0.6063 |
| 20-21 | SP1 | Frecuencia histórica división | 380 | 41.58% | 1.0930 | 0.6630 |
| 20-21 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 41.13% | 1.0835 | 0.6556 |
| 20-21 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 41.34% | 1.0835 | 0.6557 |
| 20-21 | SP2 | Elo (SP1+SP2) | 462 | 42.86% | 1.0810 | 0.6541 |
| 20-21 | SP2 | Elo + forma/goles (solo división) | 462 | 41.77% | 1.0813 | 0.6544 |
| 20-21 | SP2 | Frecuencia histórica división | 462 | 43.29% | 1.0797 | 0.6533 |
| 21-22 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 48.95% | 1.0199 | 0.6109 |
| 21-22 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 48.95% | 1.0177 | 0.6096 |
| 21-22 | SP1 | Elo (SP1+SP2) | 380 | 48.42% | 1.0225 | 0.6132 |
| 21-22 | SP1 | Elo + forma/goles (solo división) | 380 | 51.05% | 1.0173 | 0.6090 |
| 21-22 | SP1 | Frecuencia histórica división | 380 | 43.42% | 1.0828 | 0.6553 |
| 21-22 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 43.94% | 1.0563 | 0.6374 |
| 21-22 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 43.51% | 1.0563 | 0.6374 |
| 21-22 | SP2 | Elo (SP1+SP2) | 462 | 44.37% | 1.0587 | 0.6389 |
| 21-22 | SP2 | Elo + forma/goles (solo división) | 462 | 43.29% | 1.0587 | 0.6390 |
| 21-22 | SP2 | Frecuencia histórica división | 462 | 43.72% | 1.0753 | 0.6505 |
| 22-23 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 51.84% | 1.0047 | 0.6005 |
| 22-23 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 52.37% | 1.0065 | 0.6016 |
| 22-23 | SP1 | Elo (SP1+SP2) | 380 | 51.32% | 1.0057 | 0.6015 |
| 22-23 | SP1 | Elo + forma/goles (solo división) | 380 | 52.11% | 1.0013 | 0.5981 |
| 22-23 | SP1 | Frecuencia histórica división | 380 | 47.89% | 1.0512 | 0.6337 |
| 22-23 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 46.10% | 1.0520 | 0.6353 |
| 22-23 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 46.54% | 1.0524 | 0.6355 |
| 22-23 | SP2 | Elo (SP1+SP2) | 462 | 44.81% | 1.0552 | 0.6378 |
| 22-23 | SP2 | Elo + forma/goles (solo división) | 462 | 45.02% | 1.0530 | 0.6357 |
| 22-23 | SP2 | Frecuencia histórica división | 462 | 44.16% | 1.0668 | 0.6455 |
| 23-24 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 51.32% | 0.9838 | 0.5862 |
| 23-24 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 52.11% | 0.9820 | 0.5852 |
| 23-24 | SP1 | Elo (SP1+SP2) | 380 | 52.37% | 0.9833 | 0.5857 |
| 23-24 | SP1 | Elo + forma/goles (solo división) | 380 | 51.84% | 0.9774 | 0.5825 |
| 23-24 | SP1 | Frecuencia histórica división | 380 | 43.95% | 1.0779 | 0.6521 |
| 23-24 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 43.94% | 1.0652 | 0.6449 |
| 23-24 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 43.94% | 1.0653 | 0.6449 |
| 23-24 | SP2 | Elo (SP1+SP2) | 462 | 46.10% | 1.0633 | 0.6437 |
| 23-24 | SP2 | Elo + forma/goles (solo división) | 462 | 45.45% | 1.0608 | 0.6419 |
| 23-24 | SP2 | Frecuencia histórica división | 462 | 46.54% | 1.0579 | 0.6387 |
| 24-25 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 52.37% | 0.9888 | 0.5892 |
| 24-25 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 53.16% | 0.9883 | 0.5888 |
| 24-25 | SP1 | Elo (SP1+SP2) | 380 | 52.63% | 0.9919 | 0.5913 |
| 24-25 | SP1 | Elo + forma/goles (solo división) | 380 | 53.68% | 0.9865 | 0.5876 |
| 24-25 | SP1 | Frecuencia histórica división | 380 | 44.47% | 1.0715 | 0.6481 |
| 24-25 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 48.05% | 1.0334 | 0.6212 |
| 24-25 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 48.48% | 1.0334 | 0.6212 |
| 24-25 | SP2 | Elo (SP1+SP2) | 462 | 46.97% | 1.0357 | 0.6223 |
| 24-25 | SP2 | Elo + forma/goles (solo división) | 462 | 46.97% | 1.0365 | 0.6231 |
| 24-25 | SP2 | Frecuencia histórica división | 462 | 46.32% | 1.0626 | 0.6415 |
| 25-26 | SP1 | Elo + forma/goles (SP1+SP2) | 380 | 51.84% | 0.9856 | 0.5858 |
| 25-26 | SP1 | Elo + forma/goles + corrección aprendida | 380 | 51.84% | 0.9868 | 0.5865 |
| 25-26 | SP1 | Elo (SP1+SP2) | 380 | 51.05% | 0.9894 | 0.5884 |
| 25-26 | SP1 | Elo + forma/goles (solo división) | 380 | 52.63% | 0.9822 | 0.5834 |
| 25-26 | SP1 | Frecuencia histórica división | 380 | 48.95% | 1.0474 | 0.6306 |
| 25-26 | SP2 | Elo + forma/goles (SP1+SP2) | 462 | 46.97% | 1.0609 | 0.6389 |
| 25-26 | SP2 | Elo + forma/goles + corrección aprendida | 462 | 46.97% | 1.0607 | 0.6387 |
| 25-26 | SP2 | Elo (SP1+SP2) | 462 | 46.10% | 1.0600 | 0.6381 |
| 25-26 | SP2 | Elo + forma/goles (solo división) | 462 | 46.75% | 1.0631 | 0.6406 |
| 25-26 | SP2 | Frecuencia histórica división | 462 | 44.81% | 1.0772 | 0.6507 |

## Ajuste adaptativo por errores históricos

Se añade un experimento que aprende tres correcciones pequeñas de logit por división a partir de las probabilidades y resultados fuera de muestra de temporadas ya cerradas. La corrección de una temporada nunca ve sus propios resultados; solo se aplica a la siguiente. Se contrae hacia cero para evitar reaccionar en exceso al ruido. Se informa como candidato, no como reemplazo automático: compárese su acierto, log loss y Brier con el modelo base.

## Alcance e interpretación

La prueba responde al rendimiento 1-X-2 en partidos reales de Primera y Segunda, no a resultados de tarjetas de Quiniela ni a la rentabilidad de apuestas. Se incluyen todos los partidos con marcador disponible en esos dos archivos, aunque nunca aparecieran en la Quiniela. La referencia de frecuencia usa solo resultados previos de la división. Los porcentajes no garantizan el rendimiento futuro; las métricas de log loss y Brier evalúan además si las probabilidades asignadas son razonables.

Predicciones partido a partido: `data/laliga/predicciones_sp1_sp2_walk_forward.csv`. Métricas por temporada/división: `data/laliga/evaluacion_sp1_sp2_walk_forward.csv`.
