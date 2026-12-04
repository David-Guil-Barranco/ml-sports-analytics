# Documentación

La documentación está organizada según qué necesitas en cada momento (inspirada en [Diátaxis](https://diataxis.fr/): aprender, hacer, consultar, entender). El proyecto está **aparcado desde el 04/12/2026**: ver [`ESTADO.md`](ESTADO.md).

```
docs/
├── README.md            este índice
├── ESTADO.md            dónde está el proyecto hoy
├── guias/               lo que se lee: guía completa, guía de uso, guía de los Excel
├── protocolo_*.md       protocolos aprobados antes de cada experimento
├── laliga/  quiniela/  simulador/  champions/  selecciones/  bd/
│                        informes generados por scripts (no editar a mano)
├── historico/           planes e informes fechados, ya no se actualizan
└── img/                 figuras generadas y capturas de los Excel (img/excel/)
```

## Empieza aquí

| Documento | Qué cubre | Cuándo leerlo |
|---|---|---|
| [`../README.md`](../README.md) · [English](../README.en.md) | Portada: resumen de todo el proyecto | Primera visita |
| [`guias/GUIA_COMPLETA.md`](guias/GUIA_COMPLETA.md) | Todo el proyecto en detalle: arquitectura, datos, los cuatro modelos (y por qué se archivaron o descartaron), herramientas, automatización, resultados, limitaciones, glosario | Para entender cómo encaja todo |
| [`../MODELOS_MATEMATICOS.md`](../MODELOS_MATEMATICOS.md) | Las fórmulas de cada modelo con sus constantes reales, bibliografía y fuentes de datos | Para entender o revisar las matemáticas |
| [`guias/EXCELS.md`](guias/EXCELS.md) | Los tres Excel hoja por hoja, con capturas | Para sacarles partido |
| [`guias/GUIA_DE_USO.md`](guias/GUIA_DE_USO.md) | Recetas: instalar, rutina semanal, comandos, problemas frecuentes | Para hacer algo concreto |
| [`ESTADO.md`](ESTADO.md) | Estado actual, cifras de referencia y qué hacer si se retoma | Antes de tocar nada |
| [`../AGENTS.md`](../AGENTS.md) | Contexto operativo completo y contratos de los JSON (para agentes y para consulta fina) | Referencia |

## Los modelos de partido

| Código | Nombre | Estado |
|---|---|---|
| v1 | Elo clásico | Archivado (en paralelo) |
| v2 | Elo + XGBoost + goles | Oficial sin cuotas |
| v3 | Variables extra | Descartado |
| v4 | Mercado calibrado | Oficial con cuotas |

## Protocolos (escritos y aprobados antes de cada experimento)

Se quedan en la raíz de `docs/` porque su ruta forma parte de la huella con la que el código comprueba que no se han tocado.

| Protocolo | Experimento | Resultado |
|---|---|---|
| [`protocolo_v4_mercado.md`](protocolo_v4_mercado.md) | v4, Mercado calibrado | Cumple: Δ −0,0022, 5/5 |
| [`protocolo_ev_real.md`](protocolo_ev_real.md) | EV con el % real del público | Negativo |
| [`protocolo_simulador.md`](protocolo_simulador.md) | Simulador de ligas | Cumple: 14/14 temporadas |
| [`protocolo_champions.md`](protocolo_champions.md) | Simulador de la Champions | Publicable (top 8), no para el campeón |
| [`protocolo_elo_europeo_v2.md`](protocolo_elo_europeo_v2.md) | Corrección del Elo europeo | Ningún candidato cumple |
| [`protocolo_elo_selecciones.md`](protocolo_elo_selecciones.md) | Elo de selecciones | Cumple, sin integrar |

## Informes generados por scripts (no editar a mano)

| Carpeta | Contenido |
|---|---|
| [`laliga/`](laliga/) | Evaluación de v1, Poisson/DC, calibración, xG, v2 y v4 frente al mercado, comparativa con modelos públicos, ranking Elo |
| [`quiniela/`](quiniela/) | Backtests de tarjetas y premios, EV pari-mutuel, bote, % del público, cruce de premios SELAE |
| [`simulador/`](simulador/) | Validación del simulador y verificación de desempates |
| [`champions/`](champions/) | Elo europeo, auditoría, cuadro, validación, contrato del JSON |
| [`selecciones/`](selecciones/) | Informe del Elo de selecciones |
| [`bd/`](bd/) | Cobertura de la base de datos |
| [`img/`](img/) | Figuras (`src/docs/generar_figuras.py`) y capturas de los Excel (`img/excel/`, hechas con Excel el 04/12/2026) |

## Histórico (fechados, no se actualizan)

[`historico/informe_mejoras_2026-11-12.md`](historico/informe_mejoras_2026-11-12.md) (construcción de v2) · [`historico/INFORME_CLAUDE_CODE.md`](historico/INFORME_CLAUDE_CODE.md) (sesión del 12/11) · [`historico/PLAN_2026-11-13.md`](historico/PLAN_2026-11-13.md) · [`historico/PLAN_2026-11-14.md`](historico/PLAN_2026-11-14.md)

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
