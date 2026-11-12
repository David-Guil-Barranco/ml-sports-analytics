# Tablas de la comparativa de v2 con modelos y mercados públicos (2026-11-12)

Generado por `src/laliga/v2/comparar_modelos_publicos.py`. Cada bloque usa SOLO los partidos que tiene esa fuente y compara con v2 sobre exactamente esos partidos. IC95 % por bootstrap de temporadas (ponderado por partidos). ECE = error de calibración esperado (10 bins, tres signos agrupados). Δ log loss negativo = la fuente es mejor que v2.

Marcador modal: v1/v2 no producen marcador; se usa el componente Dixon-Coles (lambdas y rho de `predicciones_poisson_sp1_sp2_walk_forward.csv`). SPI solo publica goles esperados (Poisson independiente aproximada). Football-Data no trae cuotas de marcador exacto ('n/d').

Partidos con predicción v2: 14,314. Emparejado SPI por fecha y nombres (sin usar resultado): 2378/2918 (81.5 %). Marcador modal más frecuente del DC: 1-1 (53 %), 1-0 (34 %), 2-0 (4 %), 0-0 (3 %).

## v1 frente a v2

| División | Fuente | Partidos | Temp. | Acierto signo | Log loss [IC95 %] | Brier | ECE | Acierto marcador modal | Δ log loss fuente - v2 [IC95 %] |
|---|---|---:|---:|---:|---|---:|---:|---:|---|
| Total | v1 | 14,314 | 17 | 48.6 % | 1.0241 [1.0152, 1.0327] | 0.6142 | 0.0094 | n/d | +0.0070 [+0.0054, +0.0087] |
| Total | v2 (mismos partidos) | 14,314 | 17 | 49.1 % | 1.0170 [1.0090, 1.0252] | 0.6094 | 0.0074 | 13.2 % |  |
| SP1 | v1 | 6,460 | 17 | 52.8 % | 0.9814 [0.9684, 0.9941] | 0.5838 | 0.0075 | n/d | +0.0094 [+0.0070, +0.0118] |
| SP1 | v2 (mismos partidos) | 6,460 | 17 | 53.3 % | 0.9720 [0.9602, 0.9839] | 0.5775 | 0.0112 | 12.8 % |  |
| SP2 | v1 | 7,854 | 17 | 45.1 % | 1.0592 [1.0495, 1.0702] | 0.6391 | 0.0129 | n/d | +0.0051 [+0.0031, +0.0073] |
| SP2 | v2 (mismos partidos) | 7,854 | 17 | 45.6 % | 1.0541 [1.0452, 1.0637] | 0.6356 | 0.0044 | 13.5 % |  |

## Dixon-Coles puro frente a v2

| División | Fuente | Partidos | Temp. | Acierto signo | Log loss [IC95 %] | Brier | ECE | Acierto marcador modal | Δ log loss fuente - v2 [IC95 %] |
|---|---|---:|---:|---:|---|---:|---:|---:|---|
| Total | Dixon-Coles | 14,314 | 17 | 48.7 % | 1.0255 [1.0181, 1.0329] | 0.6153 | 0.0048 | 13.2 % | +0.0084 [+0.0055, +0.0113] |
| Total | v2 (mismos partidos) | 14,314 | 17 | 49.1 % | 1.0170 [1.0090, 1.0252] | 0.6094 | 0.0074 | 13.2 % |  |
| SP1 | Dixon-Coles | 6,460 | 17 | 53.2 % | 0.9752 [0.9629, 0.9873] | 0.5799 | 0.0068 | 12.8 % | +0.0031 [+0.0001, +0.0060] |
| SP1 | v2 (mismos partidos) | 6,460 | 17 | 53.3 % | 0.9720 [0.9602, 0.9839] | 0.5775 | 0.0112 | 12.8 % |  |
| SP2 | Dixon-Coles | 7,854 | 17 | 45.0 % | 1.0668 [1.0597, 1.0745] | 0.6444 | 0.0091 | 13.5 % | +0.0128 [+0.0078, +0.0175] |
| SP2 | v2 (mismos partidos) | 7,854 | 17 | 45.6 % | 1.0541 [1.0452, 1.0637] | 0.6356 | 0.0044 | 13.5 % |  |

## Mercado medio

| División | Fuente | Partidos | Temp. | Acierto signo | Log loss [IC95 %] | Brier | ECE | Acierto marcador modal | Δ log loss fuente - v2 [IC95 %] |
|---|---|---:|---:|---:|---|---:|---:|---:|---|
| Total | Mercado medio | 14,293 | 17 | 50.5 % | 0.9992 [0.9909, 1.0075] | 0.5974 | 0.0134 | n/d | -0.0181 [-0.0216, -0.0150] |
| Total | v2 (mismos partidos) | 14,293 | 17 | 49.0 % | 1.0173 [1.0091, 1.0256] | 0.6095 | 0.0074 | 13.2 % |  |
| SP1 | Mercado medio | 6,460 | 17 | 54.8 % | 0.9528 [0.9391, 0.9661] | 0.5649 | 0.0143 | n/d | -0.0193 [-0.0232, -0.0156] |
| SP1 | v2 (mismos partidos) | 6,460 | 17 | 53.3 % | 0.9720 [0.9602, 0.9839] | 0.5775 | 0.0112 | 12.8 % |  |
| SP2 | Mercado medio | 7,833 | 17 | 46.9 % | 1.0374 [1.0290, 1.0469] | 0.6241 | 0.0130 | n/d | -0.0172 [-0.0219, -0.0128] |
| SP2 | v2 (mismos partidos) | 7,833 | 17 | 45.5 % | 1.0547 [1.0460, 1.0641] | 0.6360 | 0.0045 | 13.5 % |  |

## Bet365

| División | Fuente | Partidos | Temp. | Acierto signo | Log loss [IC95 %] | Brier | ECE | Acierto marcador modal | Δ log loss fuente - v2 [IC95 %] |
|---|---|---:|---:|---:|---|---:|---:|---:|---|
| Total | Bet365 | 14,272 | 17 | 50.6 % | 0.9989 [0.9906, 1.0072] | 0.5971 | 0.0102 | n/d | -0.0182 [-0.0218, -0.0150] |
| Total | v2 (mismos partidos) | 14,272 | 17 | 49.0 % | 1.0171 [1.0090, 1.0251] | 0.6094 | 0.0075 | 13.2 % |  |
| SP1 | Bet365 | 6,460 | 17 | 54.8 % | 0.9532 [0.9392, 0.9668] | 0.5652 | 0.0122 | n/d | -0.0189 [-0.0232, -0.0150] |
| SP1 | v2 (mismos partidos) | 6,460 | 17 | 53.3 % | 0.9720 [0.9602, 0.9839] | 0.5775 | 0.0112 | 12.8 % |  |
| SP2 | Bet365 | 7,812 | 17 | 47.1 % | 1.0367 [1.0283, 1.0463] | 0.6236 | 0.0086 | n/d | -0.0177 [-0.0223, -0.0132] |
| SP2 | v2 (mismos partidos) | 7,812 | 17 | 45.6 % | 1.0543 [1.0458, 1.0636] | 0.6358 | 0.0046 | 13.5 % |  |

## Pinnacle

| División | Fuente | Partidos | Temp. | Acierto signo | Log loss [IC95 %] | Brier | ECE | Acierto marcador modal | Δ log loss fuente - v2 [IC95 %] |
|---|---|---:|---:|---:|---|---:|---:|---:|---|
| Total | Pinnacle | 11,265 | 14 | 49.9 % | 1.0024 [0.9932, 1.0125] | 0.5999 | 0.0064 | n/d | -0.0181 [-0.0214, -0.0148] |
| Total | v2 (mismos partidos) | 11,265 | 14 | 48.6 % | 1.0206 [1.0113, 1.0300] | 0.6121 | 0.0072 | 13.6 % |  |
| SP1 | Pinnacle | 5,123 | 14 | 54.2 % | 0.9564 [0.9410, 0.9719] | 0.5673 | 0.0085 | n/d | -0.0199 [-0.0241, -0.0157] |
| SP1 | v2 (mismos partidos) | 5,123 | 14 | 52.5 % | 0.9763 [0.9626, 0.9902] | 0.5806 | 0.0134 | 13.4 % |  |
| SP2 | Pinnacle | 6,142 | 14 | 46.3 % | 1.0408 [1.0303, 1.0528] | 0.6270 | 0.0062 | n/d | -0.0167 [-0.0207, -0.0128] |
| SP2 | v2 (mismos partidos) | 6,142 | 14 | 45.2 % | 1.0575 [1.0472, 1.0685] | 0.6384 | 0.0035 | 13.9 % |  |

## Pinnacle cierre

| División | Fuente | Partidos | Temp. | Acierto signo | Log loss [IC95 %] | Brier | ECE | Acierto marcador modal | Δ log loss fuente - v2 [IC95 %] |
|---|---|---:|---:|---:|---|---:|---:|---:|---|
| Total | Pinnacle cierre | 11,298 | 14 | 50.3 % | 0.9994 [0.9904, 1.0091] | 0.5978 | 0.0076 | n/d | -0.0209 [-0.0236, -0.0180] |
| Total | v2 (mismos partidos) | 11,298 | 14 | 48.6 % | 1.0203 [1.0111, 1.0298] | 0.6119 | 0.0072 | 13.6 % |  |
| SP1 | Pinnacle cierre | 5,127 | 14 | 54.7 % | 0.9526 [0.9371, 0.9680] | 0.5647 | 0.0099 | n/d | -0.0231 [-0.0275, -0.0189] |
| SP1 | v2 (mismos partidos) | 5,127 | 14 | 52.6 % | 0.9757 [0.9620, 0.9896] | 0.5802 | 0.0134 | 13.3 % |  |
| SP2 | Pinnacle cierre | 6,171 | 14 | 46.7 % | 1.0383 [1.0279, 1.0502] | 0.6253 | 0.0086 | n/d | -0.0190 [-0.0226, -0.0155] |
| SP2 | v2 (mismos partidos) | 6,171 | 14 | 45.3 % | 1.0573 [1.0473, 1.0683] | 0.6383 | 0.0031 | 13.9 % |  |

## Mercado medio cierre

| División | Fuente | Partidos | Temp. | Acierto signo | Log loss [IC95 %] | Brier | ECE | Acierto marcador modal | Δ log loss fuente - v2 [IC95 %] |
|---|---|---:|---:|---:|---|---:|---:|---:|---|
| Total | Mercado medio cierre | 5,894 | 7 | 49.8 % | 1.0073 [0.9967, 1.0179] | 0.6030 | 0.0126 | n/d | -0.0208 [-0.0252, -0.0163] |
| Total | v2 (mismos partidos) | 5,894 | 7 | 48.0 % | 1.0281 [1.0187, 1.0374] | 0.6173 | 0.0067 | 14.5 % |  |
| SP1 | Mercado medio cierre | 2,660 | 7 | 54.0 % | 0.9697 [0.9580, 0.9802] | 0.5764 | 0.0162 | n/d | -0.0208 [-0.0268, -0.0152] |
| SP1 | v2 (mismos partidos) | 2,660 | 7 | 51.7 % | 0.9905 [0.9792, 1.0014] | 0.5903 | 0.0073 | 15.0 % |  |
| SP2 | Mercado medio cierre | 3,234 | 7 | 46.4 % | 1.0382 [1.0260, 1.0535] | 0.6249 | 0.0107 | n/d | -0.0208 [-0.0271, -0.0142] |
| SP2 | v2 (mismos partidos) | 3,234 | 7 | 45.0 % | 1.0591 [1.0483, 1.0707] | 0.6394 | 0.0069 | 14.1 % |  |

## SPI de FiveThirtyEight (2016/17-2019/20)

Pocas temporadas: el bootstrap por temporada es poco informativo (IC amplios).

| División | Fuente | Partidos | Temp. | Acierto signo | Log loss [IC95 %] | Brier | ECE | Acierto marcador modal | Δ log loss fuente - v2 [IC95 %] |
|---|---|---:|---:|---:|---|---:|---:|---:|---|
| Total | SPI | 2,378 | 4 | 48.7 % | 1.0156 [0.9709, 1.0431] | 0.6090 | 0.0208 | 14.8 % | +0.0021 [-0.0029, +0.0058] |
| Total | v2 (mismos partidos) | 2,378 | 4 | 48.7 % | 1.0135 [0.9686, 1.0411] | 0.6076 | 0.0125 | 13.8 % |  |
| SP1 | SPI | 1,222 | 4 | 52.9 % | 0.9687 [0.9360, 1.0041] | 0.5758 | 0.0201 | 13.6 % | -0.0028 [-0.0166, +0.0109] |
| SP1 | v2 (mismos partidos) | 1,222 | 4 | 52.3 % | 0.9714 [0.9435, 0.9997] | 0.5776 | 0.0269 | 12.4 % |  |
| SP2 | SPI | 1,156 | 3 | 44.2 % | 1.0652 [1.0185, 1.1102] | 0.6441 | 0.0267 | 16.0 % | +0.0073 [-0.0031, +0.0230] |
| SP2 | v2 (mismos partidos) | 1,156 | 3 | 44.9 % | 1.0579 [1.0204, 1.0872] | 0.6394 | 0.0082 | 15.2 % |  |

## Referencias de marcador modal (todos los partidos con predicción)

| Predictor | Partidos | Acierto marcador |
|---|---:|---:|
| Siempre 1-0 | 14,314 | 12.5 % |
| Siempre 1-1 | 14,314 | 12.8 % |
| Dixon-Coles (modal) | 14,314 | 13.2 % |
| Dixon-Coles (modal), solo partidos SPI | 2,378 | 13.8 % |
| SPI (Poisson con proj_score) | 2,378 | 14.8 % |

## Intersección común: v1, v2, DC, Mercado medio, Pinnacle y Pinnacle cierre

| Fuente | Partidos | Acierto | Log loss | Brier | ECE |
|---|---:|---:|---:|---:|---:|
| v1 | 11,259 | 47.9 % | 1.0287 | 0.6176 | 0.0101 |
| v2 | 11,259 | 48.6 % | 1.0205 | 0.6121 | 0.0071 |
| Dixon-Coles | 11,259 | 48.3 % | 1.0270 | 0.6166 | 0.0052 |
| Mercado medio | 11,259 | 49.9 % | 1.0036 | 0.6005 | 0.0105 |
| Pinnacle | 11,259 | 49.9 % | 1.0025 | 0.5999 | 0.0063 |
| Pinnacle cierre | 11,259 | 50.3 % | 0.9998 | 0.5981 | 0.0074 |

