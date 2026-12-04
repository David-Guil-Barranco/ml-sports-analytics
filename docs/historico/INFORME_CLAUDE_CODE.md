# Informe de la sesión de Claude Code (12/11/2026, rama `mejoras-modelo`)

Reparto de papeles: Codex programó (código y borradores), Claude Code revisó, ejecutó y decidió. El sandbox de Codex no podía ejecutar Python de la `.venv` ni escribir en `.git`, así que **todas las ejecuciones, tests y commits los hizo Claude Code**.

## Resumen

| Etapa | Estado | Verificación |
|---|---|---|
| 1. Registro prospectivo automático | Hecho | Tests con fixtures y CSV temporal. **No** probado con una jornada real. |
| 2. Mejorar el modelo (v3) | **Resultado negativo: v2 sigue oficial** | Ejecutado con datos reales, 33 configuraciones. |
| 3. `--descargar-resultados` solo 2026/27, validado | Hecho | Solo fixtures. **No** probada la descarga real de Football-Data. |
| 4. Bote y apuestas desde el PDF de SELAE | Hecho con reservas | Solo texto/PDF sintético. Formato real sin verificar; el PDF no siempre trae bote. |
| 5. Comparativa con otros modelos | Parcial | Mercado, Pinnacle y SPI ejecutados. ClubElo, Opta, BeSoccer y Forebet **no** comparados. |

## Etapa 2: por qué no hay v3

Arnés en `src/laliga/v3/`. Candidatos: descanso y calendario, ratings dinámicos de ataque y defensa, proxy de xG (tiros a puerta), las tres juntas, Poisson bivariado, Dixon-Coles, calibración por división y stacking. Los de variables se implementaron como modelos **residuales sobre v2** (con W=0 se reproduce v2 exactamente), para medir qué aportan encima de él.

Protocolo fijado antes de ejecutar: selección 2009/10-2020/21 (aquí se eligen hiperparámetros) y confirmación ciega 2021/22-2025/26. Para sustituir a v2 hacía falta, en confirmación, Δ log loss medio < 0, IC95 % (bootstrap por temporada) que excluya 0 y mejora en al menos 4 de 5 temporadas.

| Candidato | Δ log loss vs v2 (confirmación) | Temporadas mejores |
|---|---:|---:|
| descanso, rating, proxy xG, todas juntas | −0,0001 a +0,0001 | 2/5 |
| calibración por división | −0,0001 | 2/5 |
| stacking (el mejor) | −0,0020 [−0,0053, +0,0005] | 3/5 |
| Dixon-Coles solo | +0,0096 | 1/5 |
| Poisson bivariado | +0,0443 | 0/5 |

Conclusiones:
- Ninguno cumple el criterio. El stacking se queda corto (IC incluye 0, 3/5). No se ajustó más mirando el periodo ciego.
- Descanso, ratings y tiros no añaden información sobre v2: v2 ya recoge lo que se puede extraer de los resultados.
- El Poisson bivariado sale mucho peor porque la implementación es floja (λ3 casi nula); no debe leerse como evidencia contra los goles bivariados.
- Understat (solo 2014-2020, claves sin validar) no se incorporó. No se probó xG real, solo el proxy de tiros a puerta.
- Brecha con el mercado: v2 1,0180 frente a 0,9992 sobre los mismos partidos. No cambia.

## Etapa 5: comparativa

Detalle en `docs/laliga/comparativa_modelos_2026-11-12.md` y `docs/laliga/comparativa_modelos_2026-11-12_tablas.md`. En 11.259 partidos comunes: v2 1,0205, mercado medio 1,0036, Pinnacle 1,0025, Pinnacle de cierre 0,9998. SPI 2016-2020 empata con v2 (4 temporadas, IC amplios). El acierto de marcador modal ronda el 13 %, casi igual que apostar siempre 1-1 (12,8 %).

Limitaciones: ClubElo devuelve HTTP 502 (comprobado también desde esta máquina). BeSoccer exige API de pago; Opta y Forebet sin histórico descargable ni permiso de automatización verificado. El recolector `src/quiniela/recolector_modelos_publicos.py` es un esqueleto con adaptadores desactivados y **sin probar contra páginas reales**.

## Problemas detectados durante la revisión

- Primer intento de Codex: texto con codificación corrupta (`congelaci?n`), zona horaria fija +1 h para el cierre (corregido a Europe/Madrid) y dos tests de v2 rotos.
- Primer arnés v3: candidatos de variables sin partir de v2, comparaciones de mercado con la variable equivocada, stacking que fallaba con NaN, constantes inventadas en el Poisson bivariado e hiperparámetros sin seleccionar. Se devolvió a Codex y se rehízo.
- Dos arreglos menores hechos por Claude Code: columna `season` en el fixture de `tests/test_v3.py` y un array de solo lectura en pandas 3 (`evaluar_v3.py`). Más una salida UTF-8 en `comparar_modelos_publicos.py`.
- Apareció en `AGENTS.md` una sección «Commits y autoría» (no añadida por Claude Code) que prohíbe líneas `Co-Authored-By`. Se respeta desde entonces. A petición de David se reescribió después el historial de todas las ramas para eliminar las líneas de atribución (`Co-Authored-By`, `Generated with`, `Claude-Session`) y se subió con `--force-with-lease`; copia previa en un bundle local fuera del repo. Los hashes de los commits cambiaron.

## Pendiente para David

1. Probar con datos reales: `predecir_jornada.py --descargar-resultados` (Football-Data y PDF de SELAE) y un registro prospectivo en una jornada abierta.
2. (Hecho) Reescritura del historial sin atribuciones.
3. Instalar en la `.venv` `streamlit`, `google-genai` y `python-dotenv` si se quiere que pase `tests/test_smoke.py`.
4. Si se quiere xG real: validar la correspondencia de claves de Understat y obtener cobertura de más temporadas.
5. Decidir si merece la pena seguir intentando batir al mercado con solo resultados: la evidencia de este trabajo indica que no.
