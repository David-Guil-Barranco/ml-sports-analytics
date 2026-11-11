# Diagnóstico archivado: predicción con 22 divisiones (no usar para Quiniela)

> Este fue un experimento exploratorio anterior. Mezclaba 22 divisiones de distintos países; no representa el alcance solicitado ahora. El análisis vigente, limitado a Primera y Segunda españolas, está en [evaluacion_modelo_sp1_sp2.md](evaluacion_modelo_sp1_sp2.md).

## Qué se evaluó

Se leyeron 38,779 partidos con marcador final de Football-Data en 5 temporadas y 22 divisiones (libros all-euro-data, 2021/22–2025/26). Se generaron 30,957 predicciones fuera de muestra: cada temporada se predice con un modelo ajustado solo con temporadas anteriores. Las cuotas se excluyen de las variables.

Las predicciones se hacen antes del inicio. Para partidos con el mismo día y hora, se calculan todas las probabilidades antes de actualizar cualquier equipo con esos resultados. Ataque, defensa y puntos recientes decaen por tiempo de calendario (vida media de 35 días); Elo vuelve gradualmente a 1500 con vida media de 365 días.

## Resultados por temporada

| Temporada | Variante | Partidos | Acierto | Log loss ↓ | Brier ↓ |
|---|---|---:|---:|---:|---:|
| 2022-2023 | por competición | 7830 | 47.6% | 1.0371 | 0.6212 |
| 2022-2023 | global | 7830 | 49.0% | 1.0205 | 0.6115 |
| 2023-2024 | por competición | 7800 | 48.2% | 1.0240 | 0.6140 |
| 2023-2024 | global | 7800 | 48.2% | 1.0231 | 0.6133 |
| 2024-2025 | por competición | 7681 | 48.1% | 1.0305 | 0.6176 |
| 2024-2025 | global | 7681 | 48.3% | 1.0284 | 0.6171 |
| 2025-2026 | por competición | 7646 | 48.0% | 1.0301 | 0.6181 |
| 2025-2026 | global | 7646 | 48.1% | 1.0282 | 0.6172 |

## Comparación justa en partidos de Quiniela enlazados

Para evitar comparar muestras distintas, se evaluaron las mismas filas enlazadas con probabilidades de este sistema y con el predictor anterior de Quiniela.

| Modelo | Partidos comunes | Acierto | Log loss ↓ | Brier ↓ |
|---|---:|---:|---:|---:|
| Todos los partidos (global) | 896 | 50.6% | 1.0101 | 0.6055 |
| Todos los partidos (competición) | 896 | 49.4% | 1.0136 | 0.6071 |
| Modelo Quiniela anterior | 896 | 51.8% | 0.9980 | 0.5961 |

## Cruce con las tarjetas históricas

En las temporadas 2021/22–2025/26, el cruce por fecha, nombres y marcador encontró coincidencias con alguno de los 22 libros en 20.9% de las filas Quiniela. Ese 20.9% era una cobertura del archivo local y del proceso de enlace, no la proporción de encuentros de liga en el histórico. Se verificaron 1.143 emparejamientos y ninguna tarjeta completa quedó cubierta. En el master, 15.344 de 15.484 filas válidas de los signos 1–14 están marcadas `UNKNOWN` (140 sin valor); por tanto, no es correcto asumir que cada partido es de Primera o Segunda.

Este diagnóstico global queda fuera del modelo solicitado. El análisis nuevo carga exclusivamente los archivos SP1 y SP2 y evalúa todos sus partidos, estén o no en una tarjeta. En el subconjunto enlazable con Quiniela hay 835 partidos con predicciones fuera de muestra; no hay tarjetas completas verificadas, así que no se puede interpretar el antiguo backtest de cartera como un backtest de Primera/Segunda.

## Límites

Los libros abarcan 22 divisiones de ligas nacionales, no todas las competiciones de Copa, selecciones, fútbol femenino o categorías inferiores. En partidos entre equipos de divisiones distintas, el rating global no tiene una escala interliga robusta; el log loss por separado de cada división y la cobertura del cruce deben guiar el siguiente ajuste. Este backtest demuestra capacidad de evaluación con partidos no incluidos en Quiniela, no rentabilidad ni un 13+ garantizado.

Mapa de competiciones verificadas: `data\quiniela\mapeo_competiciones_verificado.csv`. Copia completa del histórico con la columna `competition_resolved` añadida (no modifica el CSV original): `data\quiniela\historical_quiniela_competition_enriched.csv`. Archivos de evaluación: `data\quiniela\predicciones_todos_partidos_walk_forward.csv`, `data\quiniela\evaluacion_todos_partidos.csv`, `data\quiniela\cruce_quiniela_todos_partidos.csv`.
