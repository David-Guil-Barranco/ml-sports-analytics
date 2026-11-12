
### Todas (2009/10-2025/26) - Total (14,314 partidos)

| Modelo | Acierto | Log loss | Brier | Δ log loss vs v1 [IC95% bootstrap temporadas] | Temporadas mejores |
|---|---:|---:|---:|---:|---:|
| v1 (congelado) | 48.57% | 1.0241 | 0.6142 | - | - |
| Elo2 + forma/goles (softmax) | 49.02% | 1.0208 | 0.6119 | -0.0033 [-0.0043, -0.0020] | 16/17 |
| Elo2 solo Elo (softmax) | 48.91% | 1.0208 | 0.6121 | -0.0033 [-0.0045, -0.0022] | 16/17 |
| v1 + recalibración por división | 48.92% | 1.0233 | 0.6136 | -0.0008 [-0.0017, +0.0000] | 9/17 |
| Elo2 + recalibración por división | 49.14% | 1.0206 | 0.6117 | -0.0035 [-0.0049, -0.0020] | 15/17 |
| XGBoost (variables v2) | 48.79% | 1.0236 | 0.6136 | -0.0005 [-0.0031, +0.0025] | 11/17 |
| Ensamble v1 + DC | 49.13% | 1.0176 | 0.6098 | -0.0065 [-0.0086, -0.0046] | 17/17 |
| Ensamble Elo2 + DC | 49.13% | 1.0163 | 0.6089 | -0.0077 [-0.0097, -0.0059] | 17/17 |
| Ensamble Elo2 + XGB + DC | 49.06% | 1.0170 | 0.6094 | -0.0070 [-0.0087, -0.0055] | 17/17 |
| Ensamble v1 + Elo2 + XGB + DC | 49.05% | 1.0177 | 0.6098 | -0.0064 [-0.0077, -0.0052] | 17/17 |

### Todas (2009/10-2025/26) - SP1 (6,460 partidos)

| Modelo | Acierto | Log loss | Brier | Δ log loss vs v1 [IC95% bootstrap temporadas] | Temporadas mejores |
|---|---:|---:|---:|---:|---:|
| v1 (congelado) | 52.82% | 0.9814 | 0.5838 | - | - |
| Elo2 + forma/goles (softmax) | 52.97% | 0.9784 | 0.5816 | -0.0030 [-0.0042, -0.0018] | 16/17 |
| Elo2 solo Elo (softmax) | 52.83% | 0.9782 | 0.5820 | -0.0031 [-0.0054, -0.0008] | 14/17 |
| v1 + recalibración por división | 52.94% | 0.9810 | 0.5836 | -0.0004 [-0.0017, +0.0009] | 8/17 |
| Elo2 + recalibración por división | 53.11% | 0.9785 | 0.5817 | -0.0029 [-0.0050, -0.0009] | 12/17 |
| XGBoost (variables v2) | 52.65% | 0.9822 | 0.5841 | +0.0008 [-0.0023, +0.0040] | 9/17 |
| Ensamble v1 + DC | 53.58% | 0.9707 | 0.5766 | -0.0107 [-0.0132, -0.0082] | 17/17 |
| Ensamble Elo2 + DC | 53.58% | 0.9698 | 0.5760 | -0.0116 [-0.0141, -0.0091] | 17/17 |
| Ensamble Elo2 + XGB + DC | 53.25% | 0.9720 | 0.5775 | -0.0094 [-0.0118, -0.0070] | 17/17 |
| Ensamble v1 + Elo2 + XGB + DC | 53.30% | 0.9732 | 0.5782 | -0.0082 [-0.0100, -0.0064] | 17/17 |

### Todas (2009/10-2025/26) - SP2 (7,854 partidos)

| Modelo | Acierto | Log loss | Brier | Δ log loss vs v1 [IC95% bootstrap temporadas] | Temporadas mejores |
|---|---:|---:|---:|---:|---:|
| v1 (congelado) | 45.07% | 1.0592 | 0.6391 | - | - |
| Elo2 + forma/goles (softmax) | 45.77% | 1.0557 | 0.6368 | -0.0035 [-0.0048, -0.0019] | 15/17 |
| Elo2 solo Elo (softmax) | 45.68% | 1.0557 | 0.6367 | -0.0035 [-0.0048, -0.0020] | 16/17 |
| v1 + recalibración por división | 45.62% | 1.0581 | 0.6383 | -0.0011 [-0.0023, -0.0000] | 8/17 |
| Elo2 + recalibración por división | 45.87% | 1.0552 | 0.6364 | -0.0040 [-0.0055, -0.0023] | 15/17 |
| XGBoost (variables v2) | 45.62% | 1.0576 | 0.6378 | -0.0016 [-0.0041, +0.0015] | 11/17 |
| Ensamble v1 + DC | 45.48% | 1.0561 | 0.6370 | -0.0031 [-0.0061, -0.0003] | 12/17 |
| Ensamble Elo2 + DC | 45.48% | 1.0546 | 0.6360 | -0.0046 [-0.0076, -0.0018] | 12/17 |
| Ensamble Elo2 + XGB + DC | 45.62% | 1.0541 | 0.6356 | -0.0051 [-0.0073, -0.0031] | 15/17 |
| Ensamble v1 + Elo2 + XGB + DC | 45.56% | 1.0544 | 0.6358 | -0.0048 [-0.0064, -0.0034] | 16/17 |

### Ciegas al ajuste del Elo (2016/17-2025/26) - Total (8,420 partidos)

| Modelo | Acierto | Log loss | Brier | Δ log loss vs v1 [IC95% bootstrap temporadas] | Temporadas mejores |
|---|---:|---:|---:|---:|---:|
| v1 (congelado) | 47.79% | 1.0302 | 0.6186 | - | - |
| Elo2 + forma/goles (softmax) | 48.40% | 1.0261 | 0.6159 | -0.0041 [-0.0050, -0.0032] | 10/10 |
| Elo2 solo Elo (softmax) | 48.10% | 1.0273 | 0.6168 | -0.0029 [-0.0041, -0.0016] | 9/10 |
| v1 + recalibración por división | 48.24% | 1.0289 | 0.6178 | -0.0013 [-0.0026, -0.0001] | 6/10 |
| Elo2 + recalibración por división | 48.56% | 1.0255 | 0.6156 | -0.0046 [-0.0062, -0.0030] | 9/10 |
| XGBoost (variables v2) | 48.09% | 1.0278 | 0.6169 | -0.0024 [-0.0041, -0.0007] | 8/10 |
| Ensamble v1 + DC | 48.47% | 1.0239 | 0.6143 | -0.0063 [-0.0095, -0.0034] | 10/10 |
| Ensamble Elo2 + DC | 48.53% | 1.0225 | 0.6134 | -0.0077 [-0.0110, -0.0048] | 10/10 |
| Ensamble Elo2 + XGB + DC | 48.50% | 1.0229 | 0.6136 | -0.0073 [-0.0097, -0.0051] | 10/10 |
| Ensamble v1 + Elo2 + XGB + DC | 48.49% | 1.0237 | 0.6142 | -0.0065 [-0.0083, -0.0049] | 10/10 |

### Ciegas al ajuste del Elo (2016/17-2025/26) - SP1 (3,800 partidos)

| Modelo | Acierto | Log loss | Brier | Δ log loss vs v1 [IC95% bootstrap temporadas] | Temporadas mejores |
|---|---:|---:|---:|---:|---:|
| v1 (congelado) | 51.39% | 0.9951 | 0.5934 | - | - |
| Elo2 + forma/goles (softmax) | 51.71% | 0.9915 | 0.5909 | -0.0036 [-0.0048, -0.0024] | 10/10 |
| Elo2 solo Elo (softmax) | 51.45% | 0.9915 | 0.5912 | -0.0036 [-0.0050, -0.0021] | 9/10 |
| v1 + recalibración por división | 51.61% | 0.9935 | 0.5924 | -0.0016 [-0.0031, -0.0001] | 7/10 |
| Elo2 + recalibración por división | 51.87% | 0.9906 | 0.5904 | -0.0046 [-0.0070, -0.0023] | 9/10 |
| XGBoost (variables v2) | 51.24% | 0.9938 | 0.5925 | -0.0013 [-0.0038, +0.0010] | 6/10 |
| Ensamble v1 + DC | 52.53% | 0.9846 | 0.5860 | -0.0106 [-0.0131, -0.0076] | 10/10 |
| Ensamble Elo2 + DC | 52.53% | 0.9837 | 0.5856 | -0.0114 [-0.0140, -0.0081] | 10/10 |
| Ensamble Elo2 + XGB + DC | 52.11% | 0.9854 | 0.5867 | -0.0097 [-0.0119, -0.0070] | 10/10 |
| Ensamble v1 + Elo2 + XGB + DC | 52.11% | 0.9867 | 0.5876 | -0.0084 [-0.0101, -0.0064] | 10/10 |

### Ciegas al ajuste del Elo (2016/17-2025/26) - SP2 (4,620 partidos)

| Modelo | Acierto | Log loss | Brier | Δ log loss vs v1 [IC95% bootstrap temporadas] | Temporadas mejores |
|---|---:|---:|---:|---:|---:|
| v1 (congelado) | 44.83% | 1.0590 | 0.6394 | - | - |
| Elo2 + forma/goles (softmax) | 45.67% | 1.0545 | 0.6365 | -0.0045 [-0.0059, -0.0030] | 9/10 |
| Elo2 solo Elo (softmax) | 45.35% | 1.0568 | 0.6380 | -0.0022 [-0.0040, -0.0002] | 9/10 |
| v1 + recalibración por división | 45.48% | 1.0580 | 0.6387 | -0.0010 [-0.0026, +0.0005] | 5/10 |
| Elo2 + recalibración por división | 45.84% | 1.0543 | 0.6363 | -0.0047 [-0.0064, -0.0028] | 9/10 |
| XGBoost (variables v2) | 45.50% | 1.0557 | 0.6369 | -0.0033 [-0.0054, -0.0012] | 8/10 |
| Ensamble v1 + DC | 45.13% | 1.0563 | 0.6375 | -0.0028 [-0.0075, +0.0018] | 6/10 |
| Ensamble Elo2 + DC | 45.24% | 1.0544 | 0.6363 | -0.0047 [-0.0096, -0.0000] | 5/10 |
| Ensamble Elo2 + XGB + DC | 45.54% | 1.0537 | 0.6357 | -0.0053 [-0.0089, -0.0020] | 8/10 |
| Ensamble v1 + Elo2 + XGB + DC | 45.52% | 1.0541 | 0.6360 | -0.0049 [-0.0075, -0.0024] | 9/10 |

### Últimas 3 (2023/24-2025/26) - Total (2,526 partidos)

| Modelo | Acierto | Log loss | Brier | Δ log loss vs v1 [IC95% bootstrap temporadas] | Temporadas mejores |
|---|---:|---:|---:|---:|---:|
| v1 (congelado) | 48.81% | 1.0229 | 0.6134 | - | - |
| Elo2 + forma/goles (softmax) | 49.41% | 1.0193 | 0.6110 | -0.0035 [-0.0045, -0.0025] | 3/3 |
| Elo2 solo Elo (softmax) | 48.69% | 1.0196 | 0.6108 | -0.0033 [-0.0056, +0.0006] | 2/3 |
| v1 + recalibración por división | 49.25% | 1.0214 | 0.6124 | -0.0014 [-0.0045, +0.0003] | 2/3 |
| Elo2 + recalibración por división | 49.64% | 1.0190 | 0.6108 | -0.0038 [-0.0065, -0.0013] | 3/3 |
| XGBoost (variables v2) | 49.25% | 1.0194 | 0.6111 | -0.0034 [-0.0063, -0.0009] | 3/3 |
| Ensamble v1 + DC | 48.97% | 1.0170 | 0.6093 | -0.0059 [-0.0154, -0.0002] | 3/3 |
| Ensamble Elo2 + DC | 48.97% | 1.0162 | 0.6088 | -0.0067 [-0.0163, -0.0007] | 3/3 |
| Ensamble Elo2 + XGB + DC | 49.25% | 1.0156 | 0.6084 | -0.0072 [-0.0138, -0.0020] | 3/3 |
| Ensamble v1 + Elo2 + XGB + DC | 49.29% | 1.0163 | 0.6089 | -0.0066 [-0.0115, -0.0025] | 3/3 |

### Últimas 3 (2023/24-2025/26) - SP1 (1,140 partidos)

| Modelo | Acierto | Log loss | Brier | Δ log loss vs v1 [IC95% bootstrap temporadas] | Temporadas mejores |
|---|---:|---:|---:|---:|---:|
| v1 (congelado) | 51.84% | 0.9861 | 0.5871 | - | - |
| Elo2 + forma/goles (softmax) | 51.75% | 0.9835 | 0.5853 | -0.0026 [-0.0045, -0.0008] | 3/3 |
| Elo2 solo Elo (softmax) | 51.93% | 0.9832 | 0.5850 | -0.0029 [-0.0059, +0.0018] | 2/3 |
| v1 + recalibración por división | 52.37% | 0.9840 | 0.5858 | -0.0020 [-0.0051, +0.0012] | 2/3 |
| Elo2 + recalibración por división | 52.46% | 0.9829 | 0.5849 | -0.0032 [-0.0059, -0.0015] | 3/3 |
| XGBoost (variables v2) | 51.93% | 0.9818 | 0.5845 | -0.0043 [-0.0071, -0.0013] | 3/3 |
| Ensamble v1 + DC | 52.98% | 0.9746 | 0.5787 | -0.0115 [-0.0169, -0.0067] | 3/3 |
| Ensamble Elo2 + DC | 52.63% | 0.9741 | 0.5786 | -0.0119 [-0.0172, -0.0063] | 3/3 |
| Ensamble Elo2 + XGB + DC | 52.46% | 0.9749 | 0.5793 | -0.0112 [-0.0153, -0.0061] | 3/3 |
| Ensamble v1 + Elo2 + XGB + DC | 52.37% | 0.9765 | 0.5804 | -0.0095 [-0.0127, -0.0056] | 3/3 |

### Últimas 3 (2023/24-2025/26) - SP2 (1,386 partidos)

| Modelo | Acierto | Log loss | Brier | Δ log loss vs v1 [IC95% bootstrap temporadas] | Temporadas mejores |
|---|---:|---:|---:|---:|---:|
| v1 (congelado) | 46.32% | 1.0531 | 0.6350 | - | - |
| Elo2 + forma/goles (softmax) | 47.47% | 1.0489 | 0.6322 | -0.0043 [-0.0045, -0.0039] | 3/3 |
| Elo2 solo Elo (softmax) | 46.03% | 1.0495 | 0.6321 | -0.0037 [-0.0054, -0.0005] | 3/3 |
| v1 + recalibración por división | 46.68% | 1.0522 | 0.6344 | -0.0010 [-0.0041, +0.0024] | 2/3 |
| Elo2 + recalibración por división | 47.33% | 1.0488 | 0.6321 | -0.0043 [-0.0070, -0.0011] | 3/3 |
| XGBoost (variables v2) | 47.04% | 1.0504 | 0.6329 | -0.0028 [-0.0057, -0.0005] | 3/3 |
| Ensamble v1 + DC | 45.67% | 1.0519 | 0.6344 | -0.0012 [-0.0141, +0.0053] | 1/3 |
| Ensamble Elo2 + DC | 45.96% | 1.0508 | 0.6336 | -0.0023 [-0.0156, +0.0046] | 1/3 |
| Ensamble Elo2 + XGB + DC | 46.61% | 1.0492 | 0.6324 | -0.0039 [-0.0126, +0.0014] | 2/3 |
| Ensamble v1 + Elo2 + XGB + DC | 46.75% | 1.0490 | 0.6323 | -0.0041 [-0.0106, +0.0000] | 2/3 |