# Modelo de goles dinámico para detectar empates

Probé actualizar la fuerza atacante y defensiva local/visitante tras cada fecha, con ponderación temporal y regresión a la media. Todos los partidos de la misma fecha se pronostican antes de incorporar cualquiera de sus resultados. Las tasas generan una distribución Poisson de marcadores y de ella salen 1-X-2.

Probé 9 combinaciones predefinidas de vida media (180/365/730 días) y prior de fuerza (4/10/20 partidos). Seleccioné por precisión X en el 20% de mayor probabilidad, con log loss X y 1-X-2 como desempates, usando solo 2015/16–2020/21. 2021/22–2025/26 es diagnóstico retrospectivo porque ya fue inspeccionado antes.

Configuración escogida: vida media **730 días**, prior **4 partidos**.

## Comparación del incumbente y candidato seleccionado

| Periodo | Modelo | Partidos | Precisión top 20% X | Recall top 20% X | PR-AUC X | Log loss X ↓ | Log loss 1-X-2 ↓ | Acierto 1-X-2 | Picks X |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| validacion_2015_16_a_2020_21 | Goles dinámicos | 5,052 | 32.18% | 22.48% | 0.3089 | 0.5956 | 1.0266 | 48.22% | 0.04% |
| diagnostico_2021_22_a_2025_26 | Goles dinámicos | 4,210 | 32.42% | 23.29% | 0.3092 | 0.5873 | 1.0279 | 48.46% | 0.00% |
| validacion_2015_16_a_2020_21 | Detector actual | 5,052 | 31.19% | 21.78% | 0.3072 | 0.5947 | 1.0301 | 47.47% | 3.23% |
| diagnostico_2021_22_a_2025_26 | Detector actual | 4,210 | 31.00% | 22.27% | 0.3071 | 0.5864 | 1.0269 | 48.05% | 2.64% |

## Resultado de la búsqueda

Se conservaron métricas de las nueve configuraciones para evitar ocultar la sensibilidad a vida media y prior. No debe interpretarse la configuración ganadora del periodo de validación como mejora confirmada hasta que sobreviva en un bloque futuro sin consultar.

Métricas y configuración: `data\laliga\evaluacion_goles_dinamicos_empates.csv`. Pronósticos del candidato: `data\laliga\predicciones_goles_dinamicos_empates.csv`.
