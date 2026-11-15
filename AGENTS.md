# AGENTS.md - Predictor 1-X-2 de Primera y Segunda (Quiniela)

Contexto para cualquier agente (Claude Code, Codex, Gemini CLI...). Idioma del proyecto: español (código, comentarios, informes). Dueño: David (docente en un instituto en España, Python en Windows).

## Qué es
Predice el signo 1-X-2 de Primera (SP1) y Segunda (SP2) para quinielas con solo resultados históricos (Football-Data, 2008/09-2025/26). Las cuotas nunca son variables del modelo; solo referencia de evaluación. Validación walk-forward por temporada (2009/10-2025/26, ~14.300 partidos).

## Modelo oficial y archivado (decisión 2026-11-12, `src/quiniela/config_modelo.json`)
- **Oficial: v2** (la usa `predecir_jornada` para `propuesta` y `propuesta_ev`). Criterio: log loss con bootstrap por temporada (mejor en 17/17) y sin empeorar log loss en las 868 posiciones de las tarjetas; ROI de tarjetas sin diferencias significativas.
- **Archivado: v1** (Elo + forma/goles, `src/laliga/modelo_base.py`, `data/laliga/predicciones_sp1_sp2_walk_forward.csv`, `docs/laliga/evaluacion_modelo_sp1_sp2.md`). No se ha borrado ni movido: sigue funcionando, se calcula en paralelo en el JSON (`propuesta_archivada`, campos `v1`) y en el registro prospectivo. Para cambiar de oficial basta editar `config_modelo.json`.

## Estado (leer `docs/ESTADO.md` y `README.md` antes de añadir experimentos)
- **v1 (ARCHIVADO; congelado, no modificar; sigue en paralelo en el registro prospectivo):** Elo + forma/goles, softmax. `src/laliga/modelo_base.py` y sus salidas en `data/laliga/predicciones_sp1_sp2_walk_forward.csv`. NO modificar; cualquier mejora va como versión nueva.
- Acierto v1 ~48,6 % (log loss 1,0241); el mercado (cuota media sin margen) va por delante (log loss 0,9992). Backtest de 62 tarjetas oficiales: ROI negativo en todas las estrategias.
- La línea "empates / dobles con X" está retirada (ver ESTADO.md): que la X casi nunca sea el signo modal es normal, también en el mercado.
- **v2 (informe `docs/informe_mejoras_2026-11-12.md`):** ensamble Elo v2 (margen de goles, K=16, ventaja local por equipo) + XGBoost + Poisson/Dixon-Coles. Mejora de log loss de ~0,007 frente a v1, 17/17 temporadas, IC95% (bootstrap por temporada) lejos de 0; mejora de acierto no demostrable. Código en `src/laliga/v2/` (`elo_v2.py`, `evaluar_v2.py`, `predecir_v2.py`), salidas en `data/laliga/v2/`.

## Comandos (desde la raíz)
- Tests: `pytest tests/` (48 tests: 45 pasan, 3 fallan, 1 omitido; ~5 min la suite completa, medido 2026-11-13; los 3 fallos son `tests/test_smoke.py` por faltar streamlit, google-genai y python-dotenv en la .venv).
- Experimentos v3: `python -W ignore src/laliga/v3/evaluar_v3.py --todos` (o `--candidato X`); salidas y veredicto en `data/laliga/v3/resumen_v3.md`.
- Comparativa con modelos públicos: `python -I -W ignore src/laliga/v2/comparar_modelos_publicos.py` -> `docs/comparativa_modelos_2026-11-12_tablas.md`.
- `gh` no está en el PATH de Git Bash: `C:\Program Files\GitHub CLI\gh.exe` (sesión iniciada).
- Evaluar v2: `python src/laliga/v2/evaluar_v2.py` (con `--tuning`, repetir hasta completar la rejilla; reanudable).
- Predecir con v2: `python src/laliga/v2/predecir_v2.py --temporada 26-27 --extra <CSV...> --partidos partidos.csv --salida out.csv`.
- Pipeline v1: ver tabla en `README.md`.

## Fase 4: intento de v3 (2026-11-12, rama `mejoras-modelo`) - RESULTADO NEGATIVO
- Arnés `src/laliga/v3/` (`candidatos_v3.py`, `evaluar_v3.py`), 33 configuraciones: descanso/calendario, ratings ataque-defensa, proxy de xG (tiros a puerta), todas las variables juntas (modelos residuales sobre v2), Poisson bivariado, Dixon-Coles, calibración por división y stacking. Selección 2009/10-2020/21, confirmación ciega 2021/22-2025/26; criterio fijado antes de ejecutar (Δ log loss medio < 0, IC95% por temporada excluye 0, mejora en ≥4/5 temporadas).
- **Ninguno supera a v2; v2 sigue oficial, no existe v3.** Mejor: stacking (Δ −0,0020, IC95% [−0,0053, +0,0005], 3/5). Residuales sobre v2: Δ ≈ 0. Poisson bivariado (+0,044) es una implementación floja, no evidencia contra el modelo. Understat y ClubElo no incorporados. No seguir ajustando mirando 2021/22-2025/26 (sería sobreajuste al periodo ciego).
- **Comparativa** (`docs/comparativa_modelos_2026-11-12.md`): el mercado supera a v2 en 0,018-0,021 de log loss (IC95% lejos de 0); SPI 2016-2020 ≈ v2. ClubElo da HTTP 502; Opta, BeSoccer y Forebet sin histórico descargable verificado. `src/quiniela/recolector_modelos_publicos.py` es un esqueleto SIN PROBAR con adaptadores desactivados.

## Fase 2 (2026-11-12)
- **Tarjetas oficiales v1 vs v2** (`python src/quiniela/backtest_tarjetas_v1_v2.py`, informe `docs/quiniela/backtest_tarjetas_v1_v2.md`, salidas en `data/quiniela/v2/`). Mismo protocolo que v1 (corte viernes 00:00, 0,75 €/columna). v2 mejora log loss por partido (1,0179 vs 1,0249 en las 868 posiciones) pero NO el acierto (47,9 % vs 48,3 %); el ROI sigue negativo en todo y las diferencias son ruido. **El archivo de premios es de terceros (ApuestaQuiniela), sin contraste con SELAE.**
- **v2 vs mercado** (`python src/laliga/v2/comparar_mercado_v2.py`, `docs/laliga/v2_vs_mercado.md`): v2 sigue peor que el mercado (log loss 1,0173 vs 0,9992) y el peso óptimo de v2 en una mezcla con el mercado es 0.
- **`predecir_jornada`** (abajo) y **registro prospectivo** (`src/quiniela/registro_prospectivo.py`): registra automáticamente antes del cierre; `--registrar` fuerza y `--no-registrar` desactiva.

## predecir_jornada: comando y formato de salida
Lanzar desde la raíz (Windows, con la .venv del proyecto):
`.venv\Scripts\python.exe src\quiniela\predecir_jornada.py [--presupuesto 6] [--descargar-resultados]`
(código de salida 0 = ok, 1 = error; tarda ~20-40 s). Escribe siempre `outputs/jornada_actual.json` y `outputs/jornada_actual.csv` (se sobrescriben). Opciones: `--sin-red --proximos P --fecha F --estadisticas E` (JSON de la API, como `seguimiento_excel.py`; ejemplos en `tests/fixtures/quiniela/`), `--temporada 26-27`, `--registrar`.

Datos necesarios: (1) la jornada abierta, que baja de la API de SELAE como `seguimiento_excel.py` (necesita red; si el antibots da 403, `pip install curl_cffi`); (2) resultados de 2026/27 al día en `data/laliga/SP1_26-27_*.csv` y `SP2_26-27_*.csv`: David debe actualizarlos (con `--descargar-resultados` se bajan de football-data.co.uk a `data/laliga/SP{1,2}_26-27_football-data.csv`; los `*_actualizado.csv` los generó otro proceso, y a 12/11/2026 acaban el 12/10). Si los datos tienen más de 10 días el JSON trae un aviso. Probado solo con los JSON de ejemplo: la descarga real de SELAE/Football-Data no se ha podido probar desde el entorno del agente.

`outputs/jornada_actual.json` (schema_version 2; cambios respecto a la 1: `propuesta` pasa a usar el modelo oficial, `propuesta_v1` -> `propuesta_archivada`, nuevos `modelo_oficial`, `modelo_archivado`, `propuesta_ev`):
- `estado`: `"ok"` | `"error"` (si es error: `error` con el mensaje y nada más relevante). `generado_utc`, `jornada`, `temporada` (`"26-27"`), `fecha_sorteo`, `cierre` (dd/mm/aaaa hh:mm), `fecha_corte` (viernes 00:00 ISO; historial usado hasta ese instante), `modelo_oficial`, `modelo_archivado`.
- `modelos`: descripción de `v1` y `v2`. `datos`: `ultimo_resultado_temporada`, `dias_desde_ultimo_resultado`, `partidos_en_modelo`.
- `partidos[14]`: `n`, `local`, `visitante`, `division` (`SP1`/`SP2`/null), `en_modelo` (bool), `fuente_prob` (`modelo` | `publico_LAE` | `frecuencia_historica`), `publico_pct` ([1,X,2] de LAE o null), `v1` y `v2`: `{"p": [p1,pX,p2], "signo": "1|X|2"}`, `lambda_goles` (solo en modelo), `avisos`. Los partidos fuera de Primera/Segunda masculinas (femenino, selecciones, otras ligas) NO tienen modelo: sus probabilidades son de respaldo (% público LAE o frecuencia) y así se marca.
- `pleno15`: `local`, `visitante`, `en_modelo`, y si hay modelo `categorias` `["0","1","2","M"]`, `p_goles_local`, `p_goles_visitante`, `propuesta` (p. ej. `"1-0"`), aproximación Poisson; si no, `propuesta: null`.
- `propuesta` (modelo oficial, máxima P(13+)) y `propuesta_archivada` (el otro modelo): `modelo`, `presupuesto_eur`, `columnas`, `coste_eur`, `p13_estimada`, `signos_por_partido[14]` (p. ej. `"12"` = doble), `columna_base` (signo más probable de cada partido, 14 caracteres), `dobles`/`triples` (números de partido), `pleno15`, `nota`. No usa cuotas ni el % del público; no es una recomendación de apuesta (ROI negativo en todos los backtests).
- `propuesta_ev` (null si faltan % del público o con `--sin-ev`): sistema columna + dobles que maximiza el EV pari-mutuel con los % de LAE. Campos: `modelo`, `objetivo`, `presupuesto_eur`, `columnas`, `coste_eur`, `ev_total_eur`, `ev_por_euro` (1,00 = equilibrio; < 1 = pérdida esperada), `signos_por_partido[14]`, `dobles`, `columnas_lista` (hasta 200), `p13_estimada`, `pleno15`, `comparacion_max_prob` (`ev_por_euro` de la propuesta de máxima probabilidad con el mismo modelo de EV), `supuestos` (apuestas estimadas, recaudación, bote, factor de concentración) y `aviso` (**el EV está sobreestimado**: ver `docs/quiniela/ev_pari_mutuel.md`; no tratar `ev_por_euro` > 1 como oportunidad).
- `avisos`: lista de textos (datos antiguos, partidos fuera del modelo, fallos de descarga, captura de público).
CSV: una fila por partido con `jornada,n,local,visitante,division,en_modelo,fuente_prob,p1_v1,pX_v1,p2_v1,signo_v1,p1_v2,pX_v2,p2_v2,signo_v2,pct1,pctX,pct2,propuesta_oficial,propuesta_ev`.
Parámetros útiles para el dashboard: `--presupuesto` (€), `--apuestas` (nº de boletos estimado), `--bote` (€ de la Categoría Especial; la API usada no lo da, mirar loteriasyapuestas.es), `--sin-ev` (omite el EV; ahorra ~15 s).

## Valor esperado y público (fase 3)
Informe y conclusión: `docs/quiniela/ev_pari_mutuel.md` (**no hay evidencia de EV positivo**), `docs/quiniela/backtest_ev.md`, `docs/quiniela/ev_bote.md`. Código: `src/quiniela/reglas_premios.py` (reglas SELAE 2017/18 verificadas: 16/7,5/7,5/7,5/9 % + 7,5 % Especial), `ev_quiniela.py` (motor; usa numba si está, ver requirements), `backtest_ev.py`, `analisis_bote.py`. Los % del público por signo de jornadas pasadas NO existen en el repo: `recolector_publico.py` los captura (automático en cada `predecir_jornada` con jornada abierta, archivo `data/quiniela/publico/porcentajes_publico.csv`, append-only). Hay que ejecutar `predecir_jornada` (o el recolector) cada jornada, idealmente el día de cierre; `recolector_publico.py --historico` (sin probar) intenta traer jornadas pasadas.

## Registro prospectivo 2026/27 (ACTIVO desde 2026-11-13; v1 y v2 CONGELADOS)
- **Congelación** (`src/quiniela/congelacion.py`, manifiesto versionado `data/prospectivo_2026_27/congelacion_modelos.json`): huella SHA-256 (saltos de línea normalizados) de cada archivo del que dependen las probabilidades de v1 (`modelo_base.py`, `evaluar_historico_sp1_sp2.py`, `v2/evaluar_v2.py`, `v2/predecir_v2.py`) y de v2 (los anteriores + `elo_v2.py`, `evaluar_poisson_walk_forward.py`, `params_elo_v2.json`, `rho_dc_v2.json`), parámetros (Elo v2, rho DC, hiperparámetros XGBoost) y huella de los datos de entrenamiento (SP1/SP2 2008/09-2025/26). Huellas: **v1 `4b96a1f13544d14d`, v2 `90aafa432799ea31`**. Los CSV de 2026/27 no entran en la huella (se actualizan cada semana). El código de la herramienta (`predecir_jornada.py`, etc.) se registra como `flujo` pero no bloquea.
- `rho_dc_v2.json`: rho de Dixon-Coles congelado (antes `predecir_v2` lo leía de `predicciones_poisson_sp1_sp2_walk_forward.csv`, que no está versionado y cambiaba al regenerar el pipeline). Predicciones idénticas.
- **Activación:** cada ejecución de `predecir_jornada.py` antes del cierre (hora de Madrid) registra v1 y v2 en paralelo en `data/prospectivo_2026_27/registro_prospectivo.csv` (append-only, hash encadenado, columnas `huella_v1`/`huella_v2` y `version_codigo` = git + huellas). No duplica si ya hay congelación de esa jornada con las mismas huellas. Se niega (aviso en el JSON, el JSON se escribe igual) si v1/v2 no coinciden con la congelación, si el cierre ha pasado (salvo `--registrar`) o si el CSV está dañado. `--no-registrar` lo desactiva para una ejecución.
- **No tocar** los archivos congelados durante 2026/27. Un cambio deliberado exige `python src/quiniela/congelacion.py crear --forzar --motivo "..."` (queda en `historial`) y se evalúa aparte. `tests/test_congelacion.py::test_congelacion_real_intacta` falla si alguien los cambia.
- Comandos: `python src/quiniela/congelacion.py comprobar`; `python src/quiniela/registro_prospectivo.py verificar | registrar <json> | evaluar` (`evaluar`: log loss/acierto/Brier de v1, v2 y **mercado** —cuotas de Football-Data de 26-27, solo referencia— con la primera congelación de cada jornada, solo partidos en modelo).

## Simulador de temporadas: formato de salida (lo manda el dashboard, 2026-11-14)

El simulador (Monte Carlo desde clasificación + calendario) escribe **`outputs/simulacion_temporada.json`** y el dashboard lo lee (solo lectura; la ruta es `[quiniela].simulacion_json` en su `config.toml`).
Los tipos son estrictos: un número tiene que ser número JSON (no texto, ni `true`, ni `NaN`); si no, el panel muestra "respuesta inesperada" con el motivo. Cobertura: `tests/test_simulador.py` del dashboard.

| Campo | Tipo | ¿Obligatorio? | Notas |
|---|---|---|---|
| `schema_version` | entero | **sí** | siempre `1` |
| `generado` | texto ISO 8601 | no | si tiene más de 7 días, el panel avisa de que está desactualizado |
| `temporada` | texto | no | `"2026/27"` |
| `modelo` | texto | no | cómo se estimó cada partido (`"Elo"`, `"v2"`, ...) |
| `n_simulaciones` | entero ≥ 1 | no | |
| `jornadas_jugadas`, `jornadas_totales` | entero | no | |
| `divisiones[]` | lista (1 a 6) | **sí** | normalmente `SP1` y `SP2` |
| `divisiones[].codigo` | texto | **sí** | único (`"SP1"`) |
| `divisiones[].nombre` | texto | no | por defecto el código (`"Primera"`) |
| `divisiones[].zonas[]` | lista (1 a 6) | no | si falta: título (puesto 1) y descenso (los 3 últimos). Cada zona: `id` (texto único), `etiqueta`, `desde`, `hasta` (puestos, 1-based, ambos incluidos, `desde ≤ hasta ≤ nº de equipos`) y `tipo` (`"bueno"`, `"neutro"` o `"malo"`, por defecto `"neutro"`; solo cambia el color) |
| `divisiones[].equipos[]` | lista (2 a 30) | **sí** | nombres únicos, igual que en el Excel/Elo del proyecto |
| `equipos[].equipo` | texto | **sí** | |
| `equipos[].posiciones` | lista de números 0-1 | **sí** | **exactamente un valor por puesto**: `posiciones[0]` = probabilidad de acabar 1º, etc. Debe sumar 1 ± 0,02 |
| `equipos[].puntos_actuales` | número | no | |
| `equipos[].puntos_esperados` | número | no | media de puntos al final |
| `equipos[].puesto_actual` | entero | no | |

**Zonas acordadas con David (2026-11-14), a escribir en `zonas` de cada división:**
- `SP1` (Primera, 20 equipos): `titulo` 1-1 (bueno), `europa` 1-7 (bueno), `descenso` 18-20 (malo).
- `SP2` (Segunda, 22 equipos): `ascenso` 1-2 (bueno), `playoff` 3-6 (neutro), `descenso` 19-22 (malo).

Las probabilidades se dan como fracción 0-1 (no porcentaje). **No hace falta calcular `p_titulo`, `p_europa` ni `p_descenso`**: el dashboard las deduce sumando `posiciones` en el rango de cada zona (así hay una sola fuente de verdad). El orden de `equipos` da igual (se ordenan por puesto medio).

Ejemplo (Primera con zonas explícitas; abreviado a 3 equipos solo para ilustrar: en real hay tantos valores en `posiciones` como equipos):
```json
{
  "schema_version": 1, "generado": "2026-11-14T09:00:00+01:00", "temporada": "2026/27", "modelo": "Elo", "n_simulaciones": 10000,
  "jornadas_jugadas": 12, "jornadas_totales": 38,
  "divisiones": [{
    "codigo": "SP1", "nombre": "Primera",
    "zonas": [{"id": "titulo", "etiqueta": "Título", "desde": 1, "hasta": 1, "tipo": "bueno"},
              {"id": "europa", "etiqueta": "Europa", "desde": 1, "hasta": 7, "tipo": "bueno"},
              {"id": "descenso", "etiqueta": "Descenso", "desde": 18, "hasta": 20, "tipo": "malo"}],
    "equipos": [{"equipo": "Barcelona", "puntos_actuales": 31, "puntos_esperados": 84.2, "puesto_actual": 1,
                 "posiciones": [0.52, 0.27, 0.12, 0.05, 0.02, 0.01, 0.01, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]}]
  }]
}
```
Estados del panel (Quiniela → «Simulador de temporada»): archivo ausente = "Sin simulación todavía"; JSON ilegible o fuera de contrato = "No disponible" con el motivo.

Este contrato lo definió la sesión del dashboard (`Desktop\dashboard`, sección «Simulador de temporadas» de su AGENTS.md). Si hay que cambiarlo, se acuerda con David y se actualizan los dos archivos.

## v4 en producción (14/11/2026)
- `src/quiniela/mercado_v4.py`: descarga `fixtures.csv` de Football-Data en cada `predecir_jornada` (no con `--sin-red`), guarda cada descarga entera en `data/quiniela/cuotas/fixtures_<UTC>.csv` y las filas SP1/SP2 con hora de captura en `data/quiniela/cuotas/cuotas_capturadas.csv`; p v4 = cuota `Avg` sin margen + calibración M2 (`data/laliga/v4/params_m2_produccion.json`, ajustada con 2008/09-2025/26, 14.293 partidos). Los nombres de Football-Data se casan con las claves internas por el histórico.
- En `outputs/jornada_actual.json`: cada partido trae `v4` (`p`, `signo`), `fuente_v4` (`v4_mercado` | `v2_respaldo` | `publico_LAE` | `frecuencia_historica`), `cuota_v4` (Avg, captura UTC) y `claves_v4`. Si hay alguna cuota, `modelo_oficial` = `"v4"` y `propuesta`/`propuesta_ev` usan v4 (respaldo en el resto); si no (p. ej. `--sin-red`), todo sigue como antes con v2. `config_modelo.json` mantiene `modelo_oficial: v2` (modelo estadístico y respaldo) y añade `p_oficial_mercado`. El CSV añade `p1_v4,pX_v4,p2_v4,fuente_v4`. `fuente_prob` sigue describiendo v1/v2.
- Registro prospectivo propio y paralelo: `data/prospectivo_2026_27/registro_v4_mercado.csv` (append-only, hash encadenado, guarda cuota y captura) con congelación `congelacion_v4.json` (huella **`5a518943bc991e30`**: `candidatos_v4.py`, `evaluar_v4.py`, `mercado_v4.py`, `seleccion.json`, `params_m2_produccion.json`). No toca la cadena ni las huellas de v1/v2. Comandos: `python src/quiniela/mercado_v4.py comprobar | verificar | evaluar | congelar --forzar --motivo ...`. Primera fila real: R0001, jornada 21 (9 de 14 partidos con cuota).
- Cambiar `mercado_v4.py` o los parámetros exige `congelar --forzar` con motivo. Cada jornada v4 solo se registra antes del cierre y si la huella coincide.
- Una ejecución de `predecir_jornada` tras cambiar el código de la herramienta crea otra congelación v1/v2 de la misma jornada (R0002 de la jornada 21): probabilidades idénticas.

## Histórico del % del público (14/11/2026)
- `src/quiniela/historico_publico.py descargar | construir`: baja de la API de SELAE (`estadisticas?jornada&temporada`, ~1.073 sorteos de 2009/10-2025/26, caché en `data/quiniela/selae_cache/estadisticas`, ignorada por git) y los TXT oficiales de pronósticos (332 jornadas, para contraste). Salida `data/quiniela/publico/historico_selae_estadisticas.csv` (una fila por partido, con `fecha_foto`, `valida`, `motivo_exclusion`) e informe generado `docs/quiniela/historico_publico_cobertura.md`.
- **Calidad:** la API no devuelve nada de 2009/10 a 2011/12 y 2012/13 es casi todo vacío; desde 2013/14 hay datos, pero en muchas jornadas devuelve la foto de OTRA temporada (hasta 716 días de diferencia) y esas filas discrepan de los TXT oficiales. Regla de validez: datos presentes, suma 100±1, foto a ≤ 2 días del sorteo y, si hay TXT, sin diferencias > 1 punto. Resultado: 10.673 filas válidas (829 de 1.073 sorteos con los 14 partidos válidos; 2021/22-2025/26 ≈ 97-100 %). **Usar solo `valida == True` y jornadas completas** en cualquier backtest (tarea 3). No se sabe si la foto "acumulada hasta el día" coincide con lo que veía el público el viernes/sábado: es una limitación a documentar en el protocolo.
- Cuotas para femenino y selecciones (búsqueda 14/11/2026): no hay fuente gratuita sin clave. Football-Data no cubre ni femenino ni selecciones. The Odds API (listado oficial de claves) cubre selecciones solo en `soccer_uefa_nations_league`, `soccer_uefa_euro_qualification`, `soccer_fifa_world_cup*`, y de femenino solo Frauen-Bundesliga, Champions femenina y Mundial femenino: **sin Liga F ni amistosos**; exige clave (la cuota del plan gratuito no consta en su web). **Decisión de David (14/11/2026): sin API de momento; no se cubren selecciones ni femenino** (siguen con el % del público de LAE, `fuente_v4 = publico_LAE`) y se buscará otra fuente más adelante.

## Reglas
- Constantes Elo y variables de v1 solo en `modelo_base.py`; v2 en `src/laliga/v2/`.
- Los informes de `docs/laliga` y `docs/quiniela` los generan sus scripts; no se editan a mano.
- Decidir por log loss/Brier con bootstrap por temporada, no por acierto.
- No tocar `.env` (secretos). `.venv` es de Windows.
- Mantener este archivo actualizado al trabajar en el proyecto; `CLAUDE.md` solo contiene `@AGENTS.md`.

## Historial de trabajo
- 2026-11-13 (rama `agente/2026-11-13`): primera prueba real (jornada 21): descarga SELAE/Football-Data y registro R0001 correctos; fallos corregidos: nota de prensa (urllib 403 y parser que no leía el PDF real), UTF-8, EV sin datos. Congelación de v1/v2 (huellas, rho DC versionado), registro prospectivo activo y exigiendo la congelación, `evaluar` frente al mercado, `predecir_jornada` escribe el JSON aunque falle el registro. Formato de `jornada_actual.json` sin cambios.
- 2026-11-12 (fase 3): v2 oficial / v1 archivado, reglas de premios, motor de EV, backtest EV con público estimado, recolector de % del público, `propuesta_ev` en el JSON.
- 2026-11-12 (fase 2): backtest de tarjetas v1 vs v2, v2 vs mercado, `predecir_jornada`, registro prospectivo preparado.
- 2026-11-12: auditoría de v1 (sin fugas temporales), construcción y evaluación de v2, informe de mejoras.

## Backtest de EV con q real (15/11/2026): RESULTADO NEGATIVO
- Protocolo `docs/protocolo_ev_real.md` (aprobado, huella congelada), código `src/quiniela/backtest_ev_real.py` (fases `cobertura | calibracion | confirmacion | informe`; la confirmación es reanudable y se bloquea con `data/quiniela/ev_real/confirmacion.lock`, no relanzar desde cero), salidas en `data/quiniela/ev_real/`, informe `docs/quiniela/backtest_ev_real.md`.
- Confirmación ciega 2021/22-2025/26: S2 (EV) no supera a S1 ni a S0 (IC95 % incluye 0); regla S4 «jugar solo si EV > 1»: ROI total −74 % (6 €) y −53 % (30 €). `hay_evidencia_ev_positivo: False`. No tratar `ev_por_euro` > 1 como oportunidad.

## Base de datos local (15/11/2026, SQLite `data/bd/futbol.sqlite`, ignorada por git)
- Código en `src/bd/` (fase 1: `cargar.py` recrea la BD desde cero; `consultas.py` clasificación por jornada/fecha y exportación a Excel), `src/bd/champions/` y `src/bd/calendario/`; informes generados en `docs/bd/` (`cobertura_bd.md`, `cobertura_champions.md`, `cobertura_calendario.md`); tests `tests/test_bd*.py` (50). Los CSV descargados están cacheados en `data/externos/` (no repetir descargas).
- **Orden de recreación:** `python src/bd/cargar.py`, luego `python src/bd/champions/cargar_champions.py` y `python src/bd/calendario/cargar_calendario.py` (cargar.py borra todo).
- Fase 1: Primera 1993/94- y Segunda 1996/97- (Football-Data; 12.823 y 13.918 partidos, cuotas y estadísticas); equipos con clave Football-Data y alias. Sin discrepancias con el histórico del proyecto.
- Fase 2: Champions 1992/93-2025/26 (footballcsv hasta 2010/11, openfootball desde 2011/12; CC0); `champions_partidos`, `champions_clubes`; goles = marcador a los 90'. Sin 2026/27 (fuente pendiente: Wikipedia o football-data.org con clave).
- Fase 3: calendario 2026/27 (`calendario`, vista `partidos_pendientes`): Primera openfootball (CC0, desfasada en resultados), Segunda TheSportsDB (dato comunitario, solo uso personal, 8 s entre llamadas; `--refrescar` para repetir). Los pendientes se calculan con `partidos`, no con el estado de la fuente.
- Decisión de David (15/11/2026): histórico desde los años 90; Segunda anterior a 1996/97 descartada (solo estaría en Wikipedia es, CC BY-SA, sin fechas).
- Siguiente: simulador de temporadas sobre `partidos_pendientes` y las p de v4/v2.

## Simulador de ligas (15/11/2026)
- Protocolo aprobado `docs/protocolo_simulador.md`; código `src/simulador/`; ejecutar `PYTHONPATH=src .venv\Scripts\python.exe -m simulador --liga SP1|SP2|todas --sims 10000` (~16 s por división); salidas `outputs/simulacion_temporada.json` (contrato del dashboard), `outputs/simulacion_meta.json` y `outputs/simulacion_temporada.xlsx` (clasificación, posiciones, zonas con gráficas, partidos clave, calendario, selector de equipo; sin abrir aún en Excel: revisar fórmulas y gráficas a mano). `outputs/` está ignorado por git.
- p por partido: v4_M2 si hay cuota capturada, v2 en el resto. Desempates LaLiga con enfrentamiento directo: reproducen 32 de 34 clasificaciones finales 2009/10-2025/26 (las 2 que fallan, SP2 2013/14 y 2020/21, difieren en los datos de partidos; `docs/simulador/verificacion_desempates.md`).
- Validación retrospectiva (84 cortes, jornadas 10/19/28, 2012/13-2025/26; `docs/simulador/validacion_simulador.md`): Brier 0,0676 frente a 0,1045 y 0,1075 de las referencias, mejora 14/14 temporadas, **cumple el criterio**. Las referencias son clasificadores 0/1 (literal del protocolo), por lo que la ventaja está inflada; optimismo declarado (parámetros fijados con todo el histórico, cuotas sin hora).
- Desviación del protocolo: el playoff de Segunda es a ida y vuelta (fuente laliga.com), no a partido único; no se valida retrospectivamente. Antes de usar el JSON, actualizar los CSV 26-27 y la BD (aviso si el último resultado tiene > 7 días).

## Actualización semanal (15/11/2026)
- `python src/actualizar_todo.py [--sin-red] [--sims N] [--solo-simulador] [--refrescar-calendario] [--temporada 26-27]`: descarga los resultados 26-27 (solo `predecir_jornada.descargar_resultados`; NO ejecuta `predecir_jornada`, así que no toca SELAE, el registro prospectivo ni la congelación), recrea la BD (copia `.bak` y restauración si falla), regenera el simulador (JSON y Excel; si el Excel está abierto lo guarda con sufijo de fecha) y escribe `outputs/ultima_actualizacion.{txt,json}` y `outputs/logs/`. Archiva la simulación anterior en `outputs/historial_simulaciones/`.
- Tarea programada de Windows «Quiniela - actualizar semanal»: lunes 10:00, `pythonw`, solo con sesión iniciada y red, StartWhenAvailable. Registrar: `powershell -NoProfile -ExecutionPolicy Bypass -File src\programar_tarea_semanal.ps1`; quitar: `src\quitar_tarea_semanal.ps1`. La descarga real de Football-Data desde este flujo no se ha probado (solo `--sin-red`).
- Las cuotas de la jornada próxima (v4) solo se capturan al ejecutar `predecir_jornada`; sin eso, el simulador usa v2 en esos partidos.

## Simulador de la Champions (15/11/2026)
- Protocolo aprobado `docs/protocolo_champions.md`; código `src/champions/`; `PYTHONPATH=src .venv\Scripts\python.exe -m champions --sims 10000 [--sin-red] [--semilla N] [--sin-excel]`; validación `python -m champions.validar`. Salidas `outputs/simulacion_champions.json` (propio, contrato en `docs/champions/contrato_json.md`) y `.xlsx`. Integrado en `actualizar_todo.py` como paso opcional (`--sin-champions`; un fallo no frena el resto).
- Datos: calendario y resultados 2026/27 de Wikipedia (CC BY-SA 4.0, 1 petición, caché en `data/externos/champions_2026_27/`); 10 ligas de Football-Data en `data/externos/ligas_europa/`; Elo europeo propio (`docs/champions/elo_europeo.md`; ancla entre ligas = 0,4). Clubes sin liga (Bodø/Glimt, Shakhtar, Slavia, Slovan, LASK, Viking, Sabah) arrancan 60 puntos por debajo y se marcan.
- Validación 2024/25-2025/26 (solo 72 equipos-temporada y 2 campeones): Brier top 8 0,1167 frente a 0,1759 (Elo sin simulación) y 0,1728 (uniforme) -> publicable; **para el campeón no supera al uniforme** (0,0456 frente a 0,0428) y es algo sobreconfiado en p altas. Cuadro reconstruido de 2024/25 y 2025/26 con certeza media (`docs/champions/cuadro_champions.md`); cuartos y semifinales se sortean dentro de bloques.
- Desviación declarada: la rejilla del ancla del Elo se amplió una vez después de ver la confirmación con 0,4 (0,4 y 0,7 prácticamente empatan). Sin cuotas de Champions, no se usa v4; la lista de equipos es la de Wikipedia (provisional hasta la admisión final de UEFA).
- **Corrección del Elo (autorizada por David el 15/11/2026): sin cambios en el modelo.** Auditoría (`docs/champions/auditoria_elo.md`, `python -m champions.auditoria_elo`), protocolo previo `docs/protocolo_elo_europeo_v2.md`, candidatos de regresión a la media, desplazamientos y K/margen (`src/champions/candidatos_elo.py`; selección 2009/10-2022/23, confirmación ciega 2023/24-2025/26 ejecutada una vez, resultados en `data/champions/elo_candidatos/`). Ningún candidato cumple el criterio (el mejor, K=10, no excluye 0 y no mejora la calibración): el Elo vigente (versión 1, ancla 0,4) sigue en producción. `elo.construir` admite ya `k`, `rho_interno`, `rho_offset`, `margen` (por defecto = versión 1). No repetir la confirmación.

## Pendiente (plan acordado con David el 13/11/2026; detalle en `docs/PLAN_2026-11-13.md`)
Orden: 0 -> 1 (decide qué p se usa en todo lo demás) -> 4 (BD mínima: partidos + equipos) -> 2 -> 3. Cada fase con tests, informe breve y commit. v1/v2 congelados; código delegado a Codex, Claude Code revisa, ejecuta y commitea.
- **0. En curso.** Hecho: UTF-8 en consola (`50b0652`); lectura real de la nota de prensa de SELAE (curl_cffi + pdfplumber), bote solo si es verificable (0 si hubo acertantes de Pleno al 15; la nota nunca da el importe de un BOTE) y `propuesta_ev` marcada `fiable: false` sin bote/apuestas (`bbf18a4`). Falta: `.venv` propia con uv (propuesta hecha, esperando el sí de David); histórico de % del público (SELAE "Estadísticas de pronósticos": la carpeta no se puede listar y los nombres son irregulares; hace falta el listado) y de premios: HECHO el de premios (`src/quiniela/historico_notas_prensa.py`, 119 notas de SELAE de 2024-2026 en `data/quiniela/premios_selae_notas.csv`, cobertura 66-72 % de las jornadas por temporada, informe `docs/quiniela/cruce_premios_selae_vs_terceros.md`: 24 de 27 sorteos comparables coinciden con el archivo de terceros y los 3 que difieren, mayo de 2026, son datos de terceros con apuestas redondeadas; el de SELAE manda), HECHO el del % del público (14/11/2026, ver «Histórico del % del público»); cuotas sin margen como p en los partidos fuera del modelo (no hay fuente de cuotas para femenino/selecciones; decisión pendiente de David).
- **1. Modelo anclado en el mercado (v4): HECHO el 14/11/2026.** Protocolo aprobado y congelado (`data/laliga/v4/huella_protocolo.json`), arnés `src/laliga/v4/`. Selección 2012/13-2020/21 eligió M2 (mercado `Avg` sin margen + calibración: pendiente común y sesgo por signo); confirmación ciega 2021/22-2025/26 ejecutada una vez: Δ log loss −0,0022 frente al mercado, IC95 % por temporadas [−0,0029, −0,0016], mejora 5/5 → **cumple el criterio; la p oficial de la quiniela es v4_M2** (no M0 como se esperaba; el acierto no mejora: 50,24 % vs 50,45 %). Informe `docs/laliga/v4_vs_mercado.md`, salidas en `data/laliga/v4/`, decisión en `config_modelo.json` (`p_oficial_mercado`). **Integrado el 14/11/2026** (ver sección «v4 en producción»). Limitaciones: Football-Data no da la hora de captura de las cuotas (el mercado histórico puede ser optimista); descanso corregido antes de la confirmación (calendario completo del equipo); el informe no incluye aún la sensibilidad Pinnacle/B365/AvgC prometida en el protocolo.
- **Backtest de EV con q real (tarea 3 del 14/11): HECHO el 15/11/2026, resultado negativo** (ver sección «Backtest de EV con q real»).
- **2. Simulador de ligas: HECHO el 15/11/2026** (ver sección «Simulador de ligas»). Segunda fase (Champions con eliminatorias): HECHA el 15/11/2026, ver «Simulador de la Champions».
- **3. Excels y gráficos**: Excel por jornada (clasificación, probabilidades con formato condicional, mercado/modelo/% público/valor p/q, hoja de datos), PNG compartibles y módulo en `Desktop\dashboard` que lea el JSON.
- **4. Base de datos local: HECHO el 15/11/2026** (SQLite; ver sección «Base de datos local»). Queda para más adelante: % del público, premios y predicciones congeladas dentro de la BD, consultas guardadas y lenguaje natural a SQL.
- Capturar % del público cada jornada (automático en `predecir_jornada`) y repetir `backtest_ev.py` con q real **solo tras revisar la calidad de los datos**.
- Registro prospectivo: commit del CSV tras cada jornada registrada (primera fila real: jornada 21, R0001).
- Sesgo posible del Poisson/DC en tarjetas: se ajusta por temporada, sin actualización semanal.

## Cambios operativos (2026-11-12)
- `predecir_jornada` registra v1/v2 automáticamente antes del cierre; `--registrar` permite forzarlo después y `--no-registrar` lo desactiva. Usa Europe/Madrid. Para pruebas, inyectar hora y ruta CSV temporal.
- `--descargar-resultados` solo actualiza SP1/SP2 26-27 tras validar datos, con backup `.bak` y reemplazo atómico.
- Recaudación/apuestas pueden leerse de la nota de prensa PDF SELAE; apuestas estimadas = recaudación / 0,75. El PDF observado no siempre incluye bote: si falta, se usa bote manual o 0 por defecto. Formato revisado en la nota real del 08/11/2026 ([PDF](https://www.loteriasyapuestas.es/f/loterias/documentos/Quiniela/Notas%20de%20prensa/NOTA_DE_PRENSA_LA_QUINIELA_08_11_26.pdf)); la descarga/parsing local y otros formatos quedan pendientes de probar.

## Commits y autoría
- Los commits deben aparecer hechos solo por David: NO añadir líneas `Co-Authored-By: Claude ...` ni "Generated with Claude Code" ni `Claude-Session: ...` ni ninguna otra atribución a Claude o a cualquier otro agente (Codex, Gemini...) en mensajes de commit ni en descripciones de PR. Se reescribió el historial el 2026-11-12 para eliminarlas; no volver a introducirlas.
