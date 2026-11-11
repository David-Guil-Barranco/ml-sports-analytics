# Calibración de probabilidades Dixon-Coles 1-X-2

Se evaluaron 14,314 pronósticos walk-forward de Primera y Segunda. La calibración no cambia el modelo de goles; solo transforma sus probabilidades 1-X-2.

## Protocolo

En la validación temporal de desarrollo, cada temporada se calibra usando únicamente pronósticos fuera de muestra de temporadas anteriores. Se comparan el modelo sin calibrar, escalado de temperatura (ajusta confianza global) y sesgo regularizado por signo (ajusta la frecuencia general de 1/X/2). La familia se selecciona solo en desarrollo hasta 2020/21; sus parámetros se vuelven a ajustar con todo ese periodo y se aplican sin cambios a 2021/22–2025/26.

El bloque 2021/22–2025/26 ya se había inspeccionado en análisis previos de Quiniela; por tanto, aquí es un diagnóstico retrospectivo, no una prueba final intacta. No se usa para elegir calibrador ni sus parámetros.

## Validación temporal de desarrollo

| Método | Partidos | Acierto | Log loss ↓ | Brier ↓ | Frecuencia real X | P(X) media | % picks X |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sesgo por signo | 8,420 | 48.60% | 1.0239 | 0.6144 | 27.35% | 26.24% | 0.14% |
| Sin calibrar | 8,420 | 48.63% | 1.0235 | 0.6141 | 27.35% | 26.42% | 0.15% |
| Temperatura | 8,420 | 48.63% | 1.0238 | 0.6143 | 27.35% | 26.17% | 0.15% |

Calibrador elegido únicamente con desarrollo: **Sin calibrar**.

## Diagnóstico en 2021/22–2025/26

| Método | Partidos | Acierto | Log loss ↓ | Brier ↓ | Frecuencia real X | P(X) media | % picks X |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sin calibrar | 4,210 | 48.22% | 1.0317 | 0.6195 | 27.84% | 27.92% | 0.19% |
| Temperatura | 4,210 | 48.22% | 1.0316 | 0.6195 | 27.84% | 27.95% | 0.19% |
| Sesgo por signo | 4,210 | 47.98% | 1.0317 | 0.6195 | 27.84% | 28.59% | 0.43% |

## Fiabilidad por bandas

El archivo `data\laliga\fiabilidad_calibracion_dixon_coles.csv` compara probabilidad y frecuencia observada por signo en bandas de 10 puntos usando el calibrador seleccionado (Sin calibrar). Las bandas con pocas observaciones son ruidosas; no deben leerse como tasas exactas.

## Límite y siguiente evaluación

La calibración solo puede mejorar la calidad de las probabilidades si el error era sistemático. No puede crear información nueva ni garantiza más aciertos. La exactitud del signo puede quedarse igual aunque log loss/Brier mejoren. El siguiente backtest útil para la Quiniela debe usar un periodo futuro no consultado para elegir ni calibrador ni selector de columnas.

Detalle temporal: `data\laliga\evaluacion_calibracion_dixon_coles.csv`. Bandas de fiabilidad: `data\laliga\fiabilidad_calibracion_dixon_coles.csv`.
