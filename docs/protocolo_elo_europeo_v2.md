# Protocolo de corrección del Elo europeo (desviación autorizada por David el 15/11/2026)

Estado: lista de candidatos y criterios fijados ANTES de ejecutar ningún candidato. Su huella SHA-256 queda registrada en `data/champions/elo_candidatos/resultados.json` (la calcula `src/champions/candidatos_elo.py` al ejecutarse). Este documento no contiene resultados.

## 1. Qué se había visto antes de fijarlo (auditoría, `docs/champions/auditoria_elo.md`)
Se había visto: el top-25 del Elo actual y los desplazamientos de liga; la comparación del Elo interno de cada club con un rating de mercado (cuotas `Avg` sin margen de 2025/26 y 2026/27, por liga); la evolución, por temporada, de la dispersión del Elo interno frente a la del mercado y de la pendiente mercado-sobre-Elo al empezar cada temporada; y la fiabilidad del modelo de partido. NO se había visto ningún resultado de los candidatos de abajo. Las probabilidades públicas de campeón (Football Meets Data) se conocían como pista, y no se usan como objetivo ni en ningún criterio.

## 2. Datos y periodos
Los de `docs/protocolo_champions.md`: partidos de la fase principal de la Champions (grupos, fase de liga y eliminatorias) de la BD; p(1X2) calibrada en walk-forward solo con temporadas anteriores. Selección 2009/10-2022/23; confirmación ciega 2023/24-2025/26, que se ejecuta UNA vez con el candidato elegido y la referencia. Métrica: log loss por partido.

## 3. Lista cerrada de candidatos
Cada candidato se evalúa con `ancla` ∈ {0,2; 0,4; 0,7} (valores de la rejilla ya existente; el actual es 0,4). Todo lo demás, igual que el Elo vigente (K = 16 con multiplicador de margen ln(|dg|+1)+1, ventaja local 55, entrada de equipos nuevos a media − 60).

| id | cambio | justificación |
|---|---|---|
| E0 | ninguno (Elo vigente, versión 1) | referencia |
| R90, R80, R70 | regresión a la media al empezar cada temporada: Elo interno ← media de su liga + ρ·(interno − media), ρ = 0,9; 0,8; 0,7 (clubes sin liga: hacia 1500) | el Elo no regresa nunca: la dispersión interna crece con los años |
| O90, O70 | los desplazamientos de liga se acercan a la media de las ligas al empezar cada temporada, ρ = 0,9; 0,7 (el de «sin liga», a su valor inicial) | el desplazamiento de liga solo se acumula |
| K10 | K = 10 con el multiplicador de margen | el multiplicador de margen sube de hecho la K efectiva |
| M20 | K = 20 sin multiplicador de margen | regla de margen alternativa estándar |
| COMB | composición decidida por regla ya fijada: de cada familia (R, O, K10/M20) se toma el mejor candidato SOLO si mejora a E0 en la selección con su mejor ancla; COMB combina los que lo cumplan. Si ninguna familia lo cumple, COMB no existe | combina cambios que ya mejoran por separado |

Total: 10 candidatos (más COMB si procede) × 3 anclas. No se añade, quita ni modifica ningún candidato después de ver resultados.

Candidatos considerados y excluidos antes de ejecutar (con motivo): mezcla con el rating de mercado (las cuotas de las ligas nacionales solo dan fuerza relativa dentro de cada liga, no entre ligas, y no hay cuotas de Champions; el rating de mercado se usa solo como diagnóstico); la plantilla actual (no hay dato histórico, solo resultados); Understat/ClubElo (no hay fuente abierta verificada). Ajuste de la pendiente de Elo a p: ya es walk-forward y no puede mejorarse sin fuga.

## 4. Selección
Se elige el par (candidato, ancla) con menor log loss medio en 2009/10-2022/23 entre E0 y los demás. Si es E0, se acaba aquí: el modelo no cambia.

## 5. Criterio de adopción (confirmación ciega, una sola ejecución)
Diferencia emparejada Δ = log loss(candidato elegido) − log loss(E0 con su ancla de producción, 0,4) en 2023/24-2025/26.
- **Adopción plena:** Δ medio < 0, el IC95 % de Δ excluye 0 y Δ < 0 en al menos 2 de las 3 temporadas. IC95 % por bootstrap emparejado de bloques (temporada, fecha) con 10.000 remuestreos y semilla fija; se informa también el rango por temporada (con 3 temporadas un IC «por temporada» no tiene potencia, y se dice).
- **Adopción por calibración:** Δ medio ≤ 0 con el extremo superior del IC95 % ≤ +0,003 y calibración mejor que E0, medida como error de calibración esperado (ECE) de las tres probabilidades con 10 grupos de igual tamaño, menor que el de E0.
- En cualquier otro caso, NO se cambia el modelo.

## 6. Si hay adopción
Se implementa como versión 2 del Elo (parámetros versionados en `data/champions/elo_europeo_params.json`; la versión 1 se conserva en `elo_europeo_params_v1.json` y sigue funcionando con los parámetros por defecto de `elo.construir`), se regenera el simulador y se repite `champions.validar` con el protocolo de `docs/protocolo_champions.md` sin tocar nada. Se informa honestamente si el Brier del campeón sigue sin superar al uniforme.
