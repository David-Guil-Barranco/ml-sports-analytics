# Experimento: mejorar la selección de partidos con empate

Se comparan el detector logístico actual, una logística con curvas/interacciones (total de goles esperados, equilibrio de goles, brecha entre probabilidades) y gradient boosting poco profundo. Todos se ajustan por temporada usando solo predicciones históricas OOS anteriores. El diagnóstico 2021/22–2025/26 ya fue consultado en análisis anteriores y no intervino en la selección.

Criterio fijado antes de mirar el diagnóstico: priorizar precisión de X en el 20% de partidos con mayor puntuación; usar recall de ese 20%, log loss de empate y log loss 1-X-2 para desempatar. Son métricas promedio por temporada, por eso cada temporada pesa igual.

## Validación temporal de desarrollo (hasta 2020/21)

| Modelo | Temporadas/partidos | Precisión top 20% X | Recall X top 20% | PR-AUC X | Log loss X ↓ | Log loss 1-X-2 ↓ | Acierto 1-X-2 | Picks X |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Detector actual | 9,262 | 29.87% | 22.00% | 0.3004 | 0.5784 | 1.0216 | 48.84% | 2.93% |
| Logística con curvas | 9,262 | 29.44% | 21.58% | 0.2948 | 0.5830 | 1.0262 | 47.74% | 7.85% |
| Gradient boosting | 9,262 | 29.33% | 21.62% | 0.2957 | 0.5828 | 1.0260 | 48.32% | 5.28% |
| Detector actual guardado | 9,262 | 29.87% | 22.00% | 0.3004 | 0.5784 | 1.0216 | 48.84% | 2.93% |

Candidato seleccionado solo con desarrollo: **Detector actual**.

## Diagnóstico retrospectivo (2021/22–2025/26)

| Modelo | Temporadas/partidos | Precisión top 20% X | Recall X top 20% | PR-AUC X | Log loss X ↓ | Log loss 1-X-2 ↓ | Acierto 1-X-2 | Picks X |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Detector actual | 4,210 | 30.71% | 22.01% | 0.3100 | 0.5864 | 1.0269 | 48.05% | 2.64% |
| Logística con curvas | 4,210 | 28.81% | 20.67% | 0.2970 | 0.5888 | 1.0293 | 48.00% | 2.64% |
| Gradient boosting | 4,210 | 30.12% | 21.55% | 0.3067 | 0.5875 | 1.0280 | 48.17% | 1.78% |
| Detector actual guardado | 4,210 | 30.71% | 22.01% | 0.3100 | 0.5864 | 1.0269 | 48.05% | 2.64% |

## Lectura

Subir la probabilidad global de X no es el objetivo. El detector debe poner los partidos que acaban en empate más arriba que los demás, sin destruir las probabilidades de 1 y 2. Una mejora en el top 20% solo indica mejor selección de partidos; no significa que convenga marcar X como signo único ni demuestra más premios de Quiniela.

Predicciones por partido: `data/laliga/predicciones_detector_empates_mejorado.csv`. Métricas por temporada: `data/laliga/evaluacion_detector_empates_mejorado.csv`.
