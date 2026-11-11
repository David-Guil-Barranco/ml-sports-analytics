# Backtest walk-forward de goles: Primera y Segunda

Se evaluaron 14,314 partidos de 2009/10–2025/26. Para cada temporada, los modelos de goles se ajustaron solo con temporadas anteriores y predijeron la temporada completa siguiente. Se ajustaron por separado para SP1 y SP2. La regularización se eligió, cuando había historial suficiente, validando únicamente en la última temporada previa; el modelo final se reentrenó con todo el historial disponible antes del test. No se usaron cuotas.

Los modelos estiman ataque y defensa de cada equipo, ventaja local y una tendencia temporal. El Poisson independiente supone independencia entre goles; Dixon-Coles multiplica por un factor rho las probabilidades de 0-0, 0-1, 1-0 y 1-1. rho se aprende exclusivamente de predicciones de marcador fuera de muestra de temporadas anteriores de la misma división. Ambos generan marcadores 0–10 y suman las probabilidades de victoria local, empate y victoria visitante. La comparación usa exactamente los mismos partidos y resultados que el modelo Elo + forma/goles.

## Resultado total fuera de muestra

| Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall de X | Pronóstico X |
|---|---:|---:|---:|---:|---:|---:|
| Poisson goles independiente | 14,314 | 48.75% | 1.0255 | 0.6153 | 0.05% | 0.07% |
| Poisson Dixon-Coles | 14,314 | 48.71% | 1.0255 | 0.6153 | 0.25% | 0.26% |
| Elo + forma/goles actual | 14,314 | 48.57% | 1.0241 | 0.6142 | 3.19% | 2.80% |

## Resultado por división

| División | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall de X | Pronóstico X |
|---|---|---:|---:|---:|---:|---:|---:|
| SP1 | Poisson goles independiente | 6,460 | 53.28% | 0.9748 | 0.5796 | 0.00% | 0.00% |
| SP1 | Poisson Dixon-Coles | 6,460 | 53.22% | 0.9752 | 0.5799 | 0.31% | 0.26% |
| SP1 | Elo + forma/goles actual | 6,460 | 52.82% | 0.9814 | 0.5838 | 0.06% | 0.05% |
| SP2 | Poisson goles independiente | 7,854 | 45.02% | 1.0673 | 0.6447 | 0.09% | 0.13% |
| SP2 | Poisson Dixon-Coles | 7,854 | 45.00% | 1.0668 | 0.6444 | 0.22% | 0.25% |
| SP2 | Elo + forma/goles actual | 7,854 | 45.07% | 1.0592 | 0.6391 | 5.38% | 5.07% |

## Métricas por temporada y división

| Temporada | División | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall de X | Pronóstico X |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 09-10 | SP1 | Poisson goles independiente | 380 | 55.53% | 0.9639 | 0.5733 | 0.00% | 0.00% |
| 09-10 | SP2 | Poisson goles independiente | 462 | 42.64% | 1.0825 | 0.6545 | 0.00% | 0.00% |
| 10-11 | SP1 | Poisson goles independiente | 380 | 59.47% | 0.9525 | 0.5624 | 0.00% | 0.00% |
| 10-11 | SP2 | Poisson goles independiente | 462 | 46.75% | 1.0509 | 0.6333 | 0.00% | 0.00% |
| 11-12 | SP1 | Poisson goles independiente | 380 | 55.26% | 0.9560 | 0.5682 | 0.00% | 0.00% |
| 11-12 | SP2 | Poisson goles independiente | 462 | 47.40% | 1.0540 | 0.6338 | 0.00% | 0.00% |
| 12-13 | SP1 | Poisson goles independiente | 380 | 55.53% | 0.9437 | 0.5593 | 0.00% | 0.00% |
| 12-13 | SP2 | Poisson goles independiente | 462 | 47.62% | 1.0565 | 0.6366 | 0.00% | 0.00% |
| 13-14 | SP1 | Poisson goles independiente | 380 | 51.32% | 0.9723 | 0.5782 | 0.00% | 0.00% |
| 13-14 | SP2 | Poisson goles independiente | 462 | 42.42% | 1.1020 | 0.6700 | 0.00% | 0.00% |
| 14-15 | SP1 | Poisson goles independiente | 380 | 55.26% | 0.9389 | 0.5534 | 0.00% | 0.00% |
| 14-15 | SP2 | Poisson goles independiente | 462 | 46.97% | 1.0552 | 0.6357 | 0.00% | 0.00% |
| 15-16 | SP1 | Poisson goles independiente | 380 | 53.95% | 0.9516 | 0.5657 | 0.00% | 0.00% |
| 15-16 | SP2 | Poisson goles independiente | 462 | 43.29% | 1.0830 | 0.6548 | 0.00% | 0.00% |
| 16-17 | SP1 | Poisson goles independiente | 380 | 56.84% | 0.9322 | 0.5512 | 0.00% | 0.00% |
| 16-17 | SP2 | Poisson goles independiente | 462 | 45.67% | 1.0663 | 0.6445 | 0.00% | 0.00% |
| 17-18 | SP1 | Poisson goles independiente | 380 | 53.16% | 0.9798 | 0.5839 | 0.00% | 0.00% |
| 17-18 | SP2 | Poisson goles independiente | 462 | 48.27% | 1.0395 | 0.6251 | 0.00% | 0.00% |
| 18-19 | SP1 | Poisson goles independiente | 380 | 48.95% | 1.0221 | 0.6114 | 0.00% | 0.00% |
| 18-19 | SP2 | Poisson goles independiente | 462 | 45.02% | 1.0683 | 0.6461 | 0.00% | 1.52% |
| 19-20 | SP1 | Poisson goles independiente | 380 | 50.53% | 0.9991 | 0.5974 | 0.00% | 0.00% |
| 19-20 | SP2 | Poisson goles independiente | 462 | 40.69% | 1.0841 | 0.6567 | 0.00% | 0.00% |
| 20-21 | SP1 | Poisson goles independiente | 380 | 49.47% | 1.0120 | 0.6042 | 0.00% | 0.00% |
| 20-21 | SP2 | Poisson goles independiente | 462 | 42.86% | 1.0687 | 0.6456 | 0.00% | 0.00% |
| 21-22 | SP1 | Poisson goles independiente | 380 | 50.79% | 1.0195 | 0.6077 | 0.00% | 0.00% |
| 21-22 | SP2 | Poisson goles independiente | 462 | 44.16% | 1.0726 | 0.6486 | 0.00% | 0.00% |
| 22-23 | SP1 | Poisson goles independiente | 380 | 53.42% | 0.9888 | 0.5899 | 0.00% | 0.00% |
| 22-23 | SP2 | Poisson goles independiente | 462 | 44.16% | 1.0633 | 0.6427 | 0.00% | 0.00% |
| 23-24 | SP1 | Poisson goles independiente | 380 | 53.68% | 0.9703 | 0.5767 | 0.00% | 0.00% |
| 23-24 | SP2 | Poisson goles independiente | 462 | 47.19% | 1.0533 | 0.6371 | 1.44% | 0.65% |
| 24-25 | SP1 | Poisson goles independiente | 380 | 51.05% | 0.9882 | 0.5881 | 0.00% | 0.00% |
| 24-25 | SP2 | Poisson goles independiente | 462 | 46.75% | 1.0556 | 0.6369 | 0.00% | 0.00% |
| 25-26 | SP1 | Poisson goles independiente | 380 | 51.58% | 0.9806 | 0.5826 | 0.00% | 0.00% |
| 25-26 | SP2 | Poisson goles independiente | 462 | 43.51% | 1.0878 | 0.6582 | 0.00% | 0.00% |
| 09-10 | SP1 | Poisson Dixon-Coles | 380 | 55.53% | 0.9639 | 0.5733 | 0.00% | 0.00% |
| 09-10 | SP2 | Poisson Dixon-Coles | 462 | 42.64% | 1.0825 | 0.6545 | 0.00% | 0.00% |
| 10-11 | SP1 | Poisson Dixon-Coles | 380 | 58.68% | 0.9610 | 0.5685 | 6.33% | 4.21% |
| 10-11 | SP2 | Poisson Dixon-Coles | 462 | 46.75% | 1.0507 | 0.6331 | 0.00% | 0.00% |
| 11-12 | SP1 | Poisson Dixon-Coles | 380 | 55.26% | 0.9554 | 0.5683 | 0.00% | 0.00% |
| 11-12 | SP2 | Poisson Dixon-Coles | 462 | 47.40% | 1.0557 | 0.6346 | 0.00% | 0.00% |
| 12-13 | SP1 | Poisson Dixon-Coles | 380 | 55.53% | 0.9455 | 0.5603 | 0.00% | 0.00% |
| 12-13 | SP2 | Poisson Dixon-Coles | 462 | 47.62% | 1.0566 | 0.6366 | 0.00% | 0.00% |
| 13-14 | SP1 | Poisson Dixon-Coles | 380 | 51.32% | 0.9730 | 0.5785 | 0.00% | 0.00% |
| 13-14 | SP2 | Poisson Dixon-Coles | 462 | 42.42% | 1.1008 | 0.6691 | 0.00% | 0.00% |
| 14-15 | SP1 | Poisson Dixon-Coles | 380 | 55.00% | 0.9387 | 0.5532 | 0.00% | 0.26% |
| 14-15 | SP2 | Poisson Dixon-Coles | 462 | 46.97% | 1.0543 | 0.6353 | 0.00% | 0.00% |
| 15-16 | SP1 | Poisson Dixon-Coles | 380 | 53.95% | 0.9514 | 0.5656 | 0.00% | 0.00% |
| 15-16 | SP2 | Poisson Dixon-Coles | 462 | 43.29% | 1.0816 | 0.6538 | 0.69% | 0.43% |
| 16-17 | SP1 | Poisson Dixon-Coles | 380 | 56.84% | 0.9322 | 0.5514 | 0.00% | 0.00% |
| 16-17 | SP2 | Poisson Dixon-Coles | 462 | 45.67% | 1.0643 | 0.6433 | 0.00% | 0.00% |
| 17-18 | SP1 | Poisson Dixon-Coles | 380 | 53.16% | 0.9803 | 0.5843 | 0.00% | 0.00% |
| 17-18 | SP2 | Poisson Dixon-Coles | 462 | 48.27% | 1.0390 | 0.6250 | 0.00% | 0.00% |
| 18-19 | SP1 | Poisson Dixon-Coles | 380 | 48.95% | 1.0212 | 0.6108 | 0.00% | 0.00% |
| 18-19 | SP2 | Poisson Dixon-Coles | 462 | 45.24% | 1.0671 | 0.6455 | 0.70% | 2.16% |
| 19-20 | SP1 | Poisson Dixon-Coles | 380 | 50.53% | 0.9984 | 0.5971 | 0.00% | 0.00% |
| 19-20 | SP2 | Poisson Dixon-Coles | 462 | 40.69% | 1.0816 | 0.6551 | 0.00% | 0.00% |
| 20-21 | SP1 | Poisson Dixon-Coles | 380 | 49.47% | 1.0109 | 0.6035 | 0.00% | 0.00% |
| 20-21 | SP2 | Poisson Dixon-Coles | 462 | 42.86% | 1.0688 | 0.6456 | 0.00% | 0.00% |
| 21-22 | SP1 | Poisson Dixon-Coles | 380 | 50.79% | 1.0180 | 0.6069 | 0.00% | 0.00% |
| 21-22 | SP2 | Poisson Dixon-Coles | 462 | 44.16% | 1.0727 | 0.6487 | 0.00% | 0.00% |
| 22-23 | SP1 | Poisson Dixon-Coles | 380 | 53.42% | 0.9896 | 0.5904 | 0.00% | 0.00% |
| 22-23 | SP2 | Poisson Dixon-Coles | 462 | 44.16% | 1.0607 | 0.6412 | 0.00% | 0.00% |
| 23-24 | SP1 | Poisson Dixon-Coles | 380 | 53.68% | 0.9690 | 0.5760 | 0.00% | 0.00% |
| 23-24 | SP2 | Poisson Dixon-Coles | 462 | 46.54% | 1.0528 | 0.6369 | 1.44% | 1.30% |
| 24-25 | SP1 | Poisson Dixon-Coles | 380 | 51.05% | 0.9883 | 0.5880 | 0.00% | 0.00% |
| 24-25 | SP2 | Poisson Dixon-Coles | 462 | 46.75% | 1.0564 | 0.6375 | 0.00% | 0.00% |
| 25-26 | SP1 | Poisson Dixon-Coles | 380 | 51.58% | 0.9809 | 0.5827 | 0.00% | 0.00% |
| 25-26 | SP2 | Poisson Dixon-Coles | 462 | 43.51% | 1.0904 | 0.6594 | 0.87% | 0.43% |
| 09-10 | SP1 | Elo + forma/goles actual | 380 | 55.26% | 0.9629 | 0.5709 | 0.00% | 0.00% |
| 09-10 | SP2 | Elo + forma/goles actual | 462 | 40.91% | 1.0887 | 0.6585 | 13.10% | 11.90% |
| 10-11 | SP1 | Elo + forma/goles actual | 380 | 58.68% | 0.9480 | 0.5608 | 0.00% | 0.00% |
| 10-11 | SP2 | Elo + forma/goles actual | 462 | 47.19% | 1.0355 | 0.6217 | 12.50% | 8.66% |
| 11-12 | SP1 | Elo + forma/goles actual | 380 | 55.26% | 0.9646 | 0.5727 | 0.00% | 0.00% |
| 11-12 | SP2 | Elo + forma/goles actual | 462 | 48.48% | 1.0360 | 0.6201 | 10.71% | 8.44% |
| 12-13 | SP1 | Elo + forma/goles actual | 380 | 54.74% | 0.9763 | 0.5797 | 0.00% | 0.00% |
| 12-13 | SP2 | Elo + forma/goles actual | 462 | 48.48% | 1.0394 | 0.6244 | 5.93% | 5.63% |
| 13-14 | SP1 | Elo + forma/goles actual | 380 | 52.11% | 0.9726 | 0.5770 | 0.00% | 0.00% |
| 13-14 | SP2 | Elo + forma/goles actual | 462 | 42.42% | 1.0996 | 0.6672 | 2.92% | 2.16% |
| 14-15 | SP1 | Elo + forma/goles actual | 380 | 55.26% | 0.9408 | 0.5548 | 0.00% | 0.00% |
| 14-15 | SP2 | Elo + forma/goles actual | 462 | 46.75% | 1.0494 | 0.6329 | 3.70% | 3.03% |
| 15-16 | SP1 | Elo + forma/goles actual | 380 | 52.63% | 0.9671 | 0.5746 | 0.00% | 0.00% |
| 15-16 | SP2 | Elo + forma/goles actual | 462 | 43.72% | 1.0675 | 0.6463 | 5.56% | 6.49% |
| 16-17 | SP1 | Elo + forma/goles actual | 380 | 55.26% | 0.9401 | 0.5539 | 0.00% | 0.26% |
| 16-17 | SP2 | Elo + forma/goles actual | 462 | 45.45% | 1.0614 | 0.6414 | 4.11% | 5.41% |
| 17-18 | SP1 | Elo + forma/goles actual | 380 | 55.53% | 0.9681 | 0.5749 | 1.16% | 0.26% |
| 17-18 | SP2 | Elo + forma/goles actual | 462 | 47.84% | 1.0346 | 0.6213 | 4.55% | 5.19% |
| 18-19 | SP1 | Elo + forma/goles actual | 380 | 45.26% | 1.0349 | 0.6201 | 0.00% | 0.00% |
| 18-19 | SP2 | Elo + forma/goles actual | 462 | 44.37% | 1.0427 | 0.6288 | 2.10% | 4.55% |
| 19-20 | SP1 | Elo + forma/goles actual | 380 | 49.47% | 1.0105 | 0.6052 | 0.00% | 0.00% |
| 19-20 | SP2 | Elo + forma/goles actual | 462 | 40.48% | 1.1004 | 0.6692 | 3.18% | 3.03% |
| 20-21 | SP1 | Elo + forma/goles actual | 380 | 52.11% | 1.0147 | 0.6072 | 0.00% | 0.00% |
| 20-21 | SP2 | Elo + forma/goles actual | 462 | 41.13% | 1.0835 | 0.6556 | 2.26% | 4.98% |
| 21-22 | SP1 | Elo + forma/goles actual | 380 | 48.95% | 1.0199 | 0.6109 | 0.00% | 0.00% |
| 21-22 | SP2 | Elo + forma/goles actual | 462 | 43.94% | 1.0563 | 0.6374 | 3.65% | 3.03% |
| 22-23 | SP1 | Elo + forma/goles actual | 380 | 51.84% | 1.0047 | 0.6005 | 0.00% | 0.26% |
| 22-23 | SP2 | Elo + forma/goles actual | 462 | 46.10% | 1.0520 | 0.6353 | 7.79% | 5.63% |
| 23-24 | SP1 | Elo + forma/goles actual | 380 | 51.32% | 0.9838 | 0.5862 | 0.00% | 0.00% |
| 23-24 | SP2 | Elo + forma/goles actual | 462 | 43.94% | 1.0652 | 0.6449 | 6.47% | 5.84% |
| 24-25 | SP1 | Elo + forma/goles actual | 380 | 52.37% | 0.9888 | 0.5892 | 0.00% | 0.00% |
| 24-25 | SP2 | Elo + forma/goles actual | 462 | 48.05% | 1.0334 | 0.6212 | 2.31% | 1.73% |
| 25-26 | SP1 | Elo + forma/goles actual | 380 | 51.84% | 0.9856 | 0.5858 | 0.00% | 0.00% |
| 25-26 | SP2 | Elo + forma/goles actual | 462 | 46.97% | 1.0609 | 0.6389 | 0.87% | 0.43% |

Predicciones comparables partido a partido: `data\laliga\predicciones_poisson_sp1_sp2_walk_forward.csv`.
