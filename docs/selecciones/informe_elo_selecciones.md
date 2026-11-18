# Informe: Elo de selecciones (generado por `src/selecciones/evaluar_sel.py informe`)

Protocolo: `docs/protocolo_elo_selecciones.md`. Datos: `martj42/international_results` (CC0), hasta 17/11/2026.

## Selección (2010-2019, 9800 partidos)
Configuración elegida (rejilla del protocolo): escala K 1.0, ventaja local 100, regresión 0.0.
La elegida está en el **borde** de la rejilla (escala K máxima); la rejilla no se amplió tras verlo.
Log loss en selección: modelo 0.8985, Elo simple 0.9077, frecuencias 1.0475.

## Confirmación ciega (2021-2026, 6362 partidos; 2026 incompleto), ejecutada una vez
Log loss medio por año: modelo **0.8597**, Elo simple 0.8702, frecuencias 1.0427.
Mejor referencia: `elo_plano`. Δ medio -0.0105, IC95 % por años [-0.0138, -0.0065], mejora en 6/6 años.
Acierto del modelo: 0.612 (solo informativo).

| Año | Δ log loss (modelo - referencia) |
|---|---|
| 2021 | -0.0151 |
| 2022 | -0.0013 |
| 2023 | -0.0136 |
| 2024 | -0.0084 |
| 2025 | -0.0139 |
| 2026 | -0.0109 |

**Criterio del protocolo: CUMPLE.**

## Subconjunto: las 60 selecciones con más partidos (1240 partidos)
Modelo 0.9547, Elo simple 0.9565, frecuencias 1.0705.
La ventaja sobre el Elo simple se reduce mucho entre selecciones habituales (la de la Quiniela), aunque sigue siendo claramente mejor que las frecuencias.

## Limitaciones
- **No se ha comparado con el % del público de LAE**, que es lo que se usa hoy para estos partidos: casar los nombres de la Quiniela con los del conjunto exige una tabla de alias que no existe. Que el modelo supere a las frecuencias no demuestra que supere al público.
- Elo de solo resultados: no ve alineaciones ni bajas (relevante en amistosos).
- 2026 llega solo hasta el 17/11.
