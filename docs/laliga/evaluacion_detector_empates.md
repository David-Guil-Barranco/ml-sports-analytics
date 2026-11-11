# Evaluación walk-forward de un detector específico de empates

El detector usa las probabilidades OOS del modelo Elo + forma/goles y Dixon-Coles, tasas esperadas de gol, diferencia de goles esperados y variables prepartido del modelo actual. Se entrena como un clasificador binario X/no-X usando solo temporadas ya evaluadas y para la siguiente temporada. Tras estimar P(X), reparte la probabilidad restante entre 1 y 2 manteniendo la proporción del modelo actual. No usa resultados de la temporada que predice ni cuotas.

Evaluación: 13,472 partidos de 2010/11–2025/26; 2009/10 sirve como primera temporada de datos OOS para entrenar el detector posterior. Para medir si el detector encuentra partidos propicios al empate se comparan log loss binario, Brier binario, área precisión-recall y empates capturados al ordenar el 10 %, 20 % o 30 % de partidos con mayor P(X).

## Resultado 1-X-2

| Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall X | Predice X |
|---|---:|---:|---:|---:|---:|---:|
| Modelo actual Elo + forma/goles | 13,472 | 48.64% | 1.0236 | 0.6139 | 2.88% | 2.57% |
| Poisson Dixon-Coles | 13,472 | 48.72% | 1.0252 | 0.6152 | 0.27% | 0.27% |
| Detector de empate (dos etapas) | 13,472 | 48.60% | 1.0232 | 0.6134 | 3.10% | 2.84% |

## Capacidad para ordenar empates

| Modelo / puntuación P(X) | Tasa X base | PR-AUC | Log loss X ↓ | Brier X ↓ | Precisión top 10 % | Empates capturados top 10 % | Precisión top 20 % | Empates capturados top 20 % | Precisión top 30 % | Empates capturados top 30 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Modelo actual Elo + forma/goles | 27.33% | 0.2991 | 0.5812 | 0.1968 | 30.29% | 11.08% | 30.07% | 22.00% | 30.28% | 33.24% |
| Poisson Dixon-Coles | 27.33% | 0.2947 | 0.5813 | 0.1968 | 29.25% | 10.70% | 29.77% | 21.78% | 30.41% | 33.38% |
| Detector de empate (dos etapas) | 27.33% | 0.2993 | 0.5809 | 0.1967 | 30.59% | 11.19% | 30.22% | 22.11% | 30.53% | 33.51% |

## Métricas 1-X-2 por división

| División | Modelo | Partidos | Acierto | Log loss ↓ | Brier ↓ | Recall X | Predice X |
|---|---|---:|---:|---:|---:|---:|---:|
| SP1 | Modelo actual Elo + forma/goles | 6,080 | 52.66% | 0.9825 | 0.5846 | 0.07% | 0.05% |
| SP1 | Poisson Dixon-Coles | 6,080 | 53.08% | 0.9759 | 0.5803 | 0.33% | 0.28% |
| SP1 | Detector de empate (dos etapas) | 6,080 | 52.58% | 0.9821 | 0.5839 | 0.99% | 0.79% |
| SP2 | Modelo actual Elo + forma/goles | 7,392 | 45.33% | 1.0574 | 0.6379 | 4.86% | 4.64% |
| SP2 | Poisson Dixon-Coles | 7,392 | 45.14% | 1.0659 | 0.6438 | 0.23% | 0.27% |
| SP2 | Detector de empate (dos etapas) | 7,392 | 45.32% | 1.0571 | 0.6376 | 4.58% | 4.52% |

## Acierto por temporada

| Temporada | Modelo | Acierto | Log loss ↓ | Brier ↓ | Recall X | Predice X |
|---|---|---:|---:|---:|---:|---:|
| 10-11 | Modelo actual Elo + forma/goles | 52.38% | 0.9960 | 0.5942 | 7.73% | 4.75% |
| 10-11 | Poisson Dixon-Coles | 52.14% | 1.0102 | 0.6039 | 2.42% | 1.90% |
| 10-11 | Detector de empate (dos etapas) | 51.66% | 1.0064 | 0.6013 | 9.66% | 7.72% |
| 11-12 | Modelo actual Elo + forma/goles | 51.54% | 1.0038 | 0.5987 | 5.83% | 4.63% |
| 11-12 | Poisson Dixon-Coles | 50.95% | 1.0104 | 0.6047 | 0.00% | 0.00% |
| 11-12 | Detector de empate (dos etapas) | 51.54% | 1.0026 | 0.5976 | 1.46% | 1.31% |
| 12-13 | Modelo actual Elo + forma/goles | 51.31% | 1.0109 | 0.6042 | 3.47% | 3.09% |
| 12-13 | Poisson Dixon-Coles | 51.19% | 1.0065 | 0.6022 | 0.00% | 0.00% |
| 12-13 | Detector de empate (dos etapas) | 52.14% | 1.0073 | 0.6016 | 1.49% | 0.83% |
| 13-14 | Modelo actual Elo + forma/goles | 46.79% | 1.0423 | 0.6265 | 1.79% | 1.19% |
| 13-14 | Poisson Dixon-Coles | 46.44% | 1.0431 | 0.6282 | 0.00% | 0.00% |
| 13-14 | Detector de empate (dos etapas) | 46.56% | 1.0422 | 0.6261 | 0.45% | 0.48% |
| 14-15 | Modelo actual Elo + forma/goles | 50.59% | 1.0004 | 0.5977 | 2.21% | 1.66% |
| 14-15 | Poisson Dixon-Coles | 50.59% | 1.0021 | 0.5983 | 0.00% | 0.12% |
| 14-15 | Detector de empate (dos etapas) | 50.59% | 0.9979 | 0.5963 | 3.98% | 2.49% |
| 15-16 | Modelo actual Elo + forma/goles | 47.74% | 1.0222 | 0.6140 | 3.39% | 3.56% |
| 15-16 | Poisson Dixon-Coles | 48.10% | 1.0229 | 0.6140 | 0.42% | 0.24% |
| 15-16 | Detector de empate (dos etapas) | 47.27% | 1.0200 | 0.6124 | 3.81% | 4.75% |
| 16-17 | Modelo actual Elo + forma/goles | 49.88% | 1.0066 | 0.6019 | 2.55% | 3.09% |
| 16-17 | Poisson Dixon-Coles | 50.71% | 1.0047 | 0.6018 | 0.00% | 0.00% |
| 16-17 | Detector de empate (dos etapas) | 50.24% | 1.0078 | 0.6018 | 1.70% | 1.90% |
| 17-18 | Modelo actual Elo + forma/goles | 51.31% | 1.0046 | 0.6004 | 3.21% | 2.97% |
| 17-18 | Poisson Dixon-Coles | 50.48% | 1.0125 | 0.6066 | 0.00% | 0.00% |
| 17-18 | Detector de empate (dos etapas) | 51.66% | 1.0067 | 0.6012 | 4.13% | 2.97% |
| 18-19 | Modelo actual Elo + forma/goles | 44.77% | 1.0392 | 0.6249 | 1.19% | 2.49% |
| 18-19 | Poisson Dixon-Coles | 46.91% | 1.0464 | 0.6298 | 0.40% | 1.19% |
| 18-19 | Detector de empate (dos etapas) | 44.66% | 1.0388 | 0.6249 | 2.37% | 3.44% |
| 19-20 | Modelo actual Elo + forma/goles | 44.54% | 1.0598 | 0.6403 | 1.91% | 1.66% |
| 19-20 | Poisson Dixon-Coles | 45.13% | 1.0441 | 0.6289 | 0.00% | 0.00% |
| 19-20 | Detector de empate (dos etapas) | 44.18% | 1.0561 | 0.6372 | 1.91% | 2.49% |
| 20-21 | Modelo actual Elo + forma/goles | 46.08% | 1.0524 | 0.6338 | 1.24% | 2.73% |
| 20-21 | Poisson Dixon-Coles | 45.84% | 1.0427 | 0.6266 | 0.00% | 0.00% |
| 20-21 | Detector de empate (dos etapas) | 46.79% | 1.0514 | 0.6328 | 3.72% | 3.80% |
| 21-22 | Modelo actual Elo + forma/goles | 46.20% | 1.0399 | 0.6255 | 2.02% | 1.66% |
| 21-22 | Poisson Dixon-Coles | 47.15% | 1.0480 | 0.6298 | 0.00% | 0.00% |
| 21-22 | Detector de empate (dos etapas) | 46.44% | 1.0384 | 0.6242 | 3.63% | 2.73% |
| 22-23 | Modelo actual Elo + forma/goles | 48.69% | 1.0307 | 0.6196 | 4.94% | 3.21% |
| 22-23 | Poisson Dixon-Coles | 48.34% | 1.0286 | 0.6183 | 0.00% | 0.00% |
| 22-23 | Detector de empate (dos etapas) | 48.22% | 1.0316 | 0.6199 | 4.53% | 3.56% |
| 23-24 | Modelo actual Elo + forma/goles | 47.27% | 1.0284 | 0.6184 | 3.66% | 3.21% |
| 23-24 | Poisson Dixon-Coles | 49.76% | 1.0150 | 0.6094 | 0.81% | 0.71% |
| 23-24 | Detector de empate (dos etapas) | 46.44% | 1.0257 | 0.6164 | 3.66% | 4.51% |
| 24-25 | Modelo actual Elo + forma/goles | 50.00% | 1.0133 | 0.6068 | 1.32% | 0.95% |
| 24-25 | Poisson Dixon-Coles | 48.69% | 1.0257 | 0.6152 | 0.00% | 0.00% |
| 24-25 | Detector de empate (dos etapas) | 50.12% | 1.0120 | 0.6060 | 2.20% | 1.66% |
| 25-26 | Modelo actual Elo + forma/goles | 49.17% | 1.0269 | 0.6149 | 0.48% | 0.24% |
| 25-26 | Poisson Dixon-Coles | 47.15% | 1.0410 | 0.6248 | 0.48% | 0.24% |
| 25-26 | Detector de empate (dos etapas) | 49.05% | 1.0270 | 0.6146 | 0.96% | 0.71% |

Predicciones detector: `data\laliga\predicciones_detector_empates_walk_forward.csv`.
