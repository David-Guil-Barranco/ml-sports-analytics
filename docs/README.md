# Documentación

La documentación está organizada según qué necesitas en cada momento (inspirado en [Diátaxis](https://diataxis.fr/): aprender, hacer, consultar, entender).

## Empieza aquí

| Documento | Qué cubre | Cuándo leerlo |
|---|---|---|
| [`../README.md`](../README.md) | Portada: qué es, resultados, inicio rápido | Primera visita |
| [`GUIA_COMPLETA.md`](GUIA_COMPLETA.md) | Todo el proyecto en detalle: arquitectura, datos, modelos, herramientas, automatización, resultados, limitaciones, glosario | Para entender cómo encaja todo |
| [`../MODELOS_MATEMATICOS.md`](../MODELOS_MATEMATICOS.md) | Las fórmulas de cada modelo con sus constantes reales: Elo, softmax, Poisson/Dixon-Coles, ensamble, v4, EV pari-mutuel, Monte Carlo | Para entender o revisar las matemáticas |
| [`GUIA_DE_USO.md`](GUIA_DE_USO.md) | Recetas: instalar, rutina semanal, comandos, problemas frecuentes | Para hacer algo concreto |
| [`ESTADO.md`](ESTADO.md) | Estado actual, cifras de referencia y próximos pasos | Antes de empezar un experimento |
| [`../AGENTS.md`](../AGENTS.md) | Contexto operativo completo y contratos de los JSON (para agentes y para consulta fina) | Referencia |

## Protocolos (escritos y aprobados antes de cada experimento)

| Protocolo | Experimento | Resultado |
|---|---|---|
| [`protocolo_v4_mercado.md`](protocolo_v4_mercado.md) | Mercado calibrado (v4) | Cumple: Δ −0,0022, 5/5 |
| [`protocolo_ev_real.md`](protocolo_ev_real.md) | EV con el % real del público | Negativo |
| [`protocolo_simulador.md`](protocolo_simulador.md) | Simulador de ligas | Cumple: 14/14 temporadas |
| [`protocolo_champions.md`](protocolo_champions.md) | Simulador de la Champions | Publicable (top 8), no para el campeón |
| [`protocolo_elo_europeo_v2.md`](protocolo_elo_europeo_v2.md) | Corrección del Elo europeo | Ningún candidato cumple |
| [`protocolo_elo_selecciones.md`](protocolo_elo_selecciones.md) | Elo de selecciones | Cumple, sin integrar |

## Informes generados por scripts (no editar a mano)

| Carpeta | Contenido |
|---|---|
| [`laliga/`](laliga/) | Evaluación de v1, Poisson/DC, calibración, xG, v2 y v4 frente al mercado, ranking Elo |
| [`quiniela/`](quiniela/) | Backtests de tarjetas y premios, EV pari-mutuel, bote, % del público, cruce de premios SELAE |
| [`simulador/`](simulador/) | Validación del simulador y verificación de desempates |
| [`champions/`](champions/) | Elo europeo, auditoría, cuadro, validación, contrato del JSON |
| [`selecciones/`](selecciones/) | Informe del Elo de selecciones |
| [`bd/`](bd/) | Cobertura de la base de datos |
| [`img/`](img/) | Figuras de la documentación (`src/docs/generar_figuras.py`) |

## Histórico (fechados, no se actualizan)

[`informe_mejoras_2026-11-12.md`](informe_mejoras_2026-11-12.md) · [`comparativa_modelos_2026-11-12.md`](comparativa_modelos_2026-11-12.md) · [`INFORME_CLAUDE_CODE.md`](INFORME_CLAUDE_CODE.md) · [`PLAN_2026-11-13.md`](PLAN_2026-11-13.md) · [`PLAN_2026-11-14.md`](PLAN_2026-11-14.md)

## Figuras

| | |
|---|---|
| ![Log loss de cada predictor](img/logloss_modelos.png) | ![Brecha con el mercado por temporada](img/brecha_mercado_temporadas.png) |
| ![v2 frente a v1](img/v2_vs_v1_temporadas.png) | ![v4 en la confirmación ciega](img/v4_confirmacion.png) |
| ![Calibración de v2](img/calibracion_v2.png) | ![Del Elo a 1-X-2](img/elo_a_probabilidades.png) |
| ![Rejilla Dixon-Coles](img/dixon_coles_rejilla.png) | ![Reparto de resultados](img/reparto_resultados.png) |
| ![Simulador de Primera](img/simulador_posiciones_primera.png) | ![Validación del simulador](img/simulador_validacion.png) |
| ![Champions por rondas](img/champions_rondas.png) | ![ROI de la Quiniela](img/quiniela_roi.png) |
| ![Ranking Elo de Primera](img/elo_actual_primera.png) | ![Elo de selecciones](img/selecciones_logloss.png) |
