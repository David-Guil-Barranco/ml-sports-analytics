<div align="center">

<img src="docs/img/banner.svg" alt="Predictor 1-X-2 de Primera, Segunda, Champions y La Quiniela" width="100%">

<br>

**Español** · [English](README.en.md)

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![pandas](https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![XGBoost](https://img.shields.io/badge/XGBoost-1f6feb?style=flat-square)](https://xgboost.ai/)
[![SQLite](https://img.shields.io/badge/SQLite-BD_local-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-diario-2088FF?style=flat-square&logo=githubactions&logoColor=white)](.github/workflows/actualizar_diario.yml)
[![Tests](https://img.shields.io/badge/tests-~190_pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white)](tests/)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green?style=flat-square)](LICENSE)

**Probabilidades 1-X-2 para Primera y Segunda, simulaciones de liga y Champions, Excel interactivos y un banco de pruebas honesto para La Quiniela.**

[Guía completa](docs/guias/GUIA_COMPLETA.md) · [Modelos matemáticos](MODELOS_MATEMATICOS.md) · [Guía de los Excel](docs/guias/EXCELS.md) · [Guía de uso](docs/guias/GUIA_DE_USO.md) · [Estado](docs/ESTADO.md)

</div>

---

## Contenido

- [En resumen](#en-resumen)
- [Qué hace](#qué-hace)
- [Los cuatro modelos](#los-cuatro-modelos)
- [Resultados](#resultados)
- [Los Excel](#los-excel)
- [Cómo funciona](#cómo-funciona)
- [Las matemáticas en un minuto](#las-matemáticas-en-un-minuto)
- [Inicio rápido](#inicio-rápido)
- [Estructura](#estructura)
- [Documentación](#documentación)
- [Rigor](#rigor)
- [Limitaciones](#limitaciones)
- [Fuentes de datos](#fuentes-de-datos)
- [Licencia](#licencia)

---

## En resumen

Empezó como un intento de acertar más quinielas y acabó siendo otra pregunta: **¿cuánto se puede saber de verdad de un partido con datos públicos, y cuánto vale eso?** Lo que ha medido el proyecto:

- Un modelo propio basado solo en resultados llega hasta cierto punto, y **el mercado de apuestas sigue prediciendo mejor**.
- Si se parte del mercado y se corrigen sus sesgos, se le gana **por poco, pero de forma estable**.
- En La Quiniela, que reparte el 55 % de lo recaudado, **ninguna estrategia ha dado beneficio** en los backtests con premios reales.

> **Nota honesta.** Esto es una herramienta de análisis, no un sistema para ganar dinero. Los resultados negativos están documentados con el mismo detalle que los positivos.

**Estado (diciembre de 2026):** el sistema funciona solo cada día en GitHub Actions y el desarrollo está **aparcado**. La temporada 2026/27 sirve de prueba prospectiva limpia, con los modelos congelados.

---

## Qué hace

| Pieza | Qué produce |
|---|---|
| **Predictor de partidos** | $`p(1), p(X), p(2)`$ para cada partido de Primera y Segunda (ver [los cuatro modelos](#los-cuatro-modelos)) |
| **Herramienta de jornada** | Lee la jornada abierta de La Quiniela, propone el sistema de máxima P(13+) y el de máximo valor esperado pari-mutuel, y predice el Pleno al 15 |
| **Simulador de ligas** | 10.000 temporadas Monte Carlo con los desempates de LaLiga y el playoff de Segunda: probabilidad de cada puesto final |
| **Simulador de Champions** | Fase de liga y eliminatorias con un Elo europeo propio que conecta las ligas entre sí |
| **Excel interactivos** | Simulador por jornada, Champions y seguimiento de la Quiniela, con listas desplegables y gráficas ([ver](#los-excel)) |
| **Registro prospectivo** | Modelos congelados con huellas SHA-256 y cada predicción apuntada antes del cierre en una cadena de hashes |
| **Base de datos** | SQLite con Primera desde 1993/94, Segunda desde 1996/97, Champions desde 1992/93 y el calendario actual |
| **Automatización** | GitHub Actions descarga, simula y registra cada día; el PC de casa solo sincroniza y abre los Excel |

---

## Los cuatro modelos

El código los llama por su número; cada uno tiene además un nombre que dice qué es.

| Código | Nombre | Qué es | Estado y por qué |
|---|---|---|---|
| **v1** | **Elo clásico** | Elo + forma reciente + regresión softmax | **Archivado.** v2 lo mejora en las 17 temporadas; se sigue calculando en paralelo como referencia |
| **v2** | **Elo + XGBoost + goles** | Tres modelos de solo resultados (Elo mejorado, XGBoost y Poisson/Dixon-Coles) combinados | **Oficial cuando no hay cuota.** El mercado lo supera en 0,018 de log loss |
| **v3** | **Variables extra** | 33 intentos de mejorar v2: descanso, tiros a puerta, ataque-defensa, *stacking*… | **Descartado.** Ninguno cumplió el criterio; por eso no existe v3 |
| **v4** | **Mercado calibrado** | Cuota media sin margen + corrección de los sesgos del mercado | **Oficial cuando hay cuota.** Gana al mercado bruto en 5/5 temporadas ciegas |

Cada paso se decidió con log loss e intervalos de confianza por temporada, con un criterio escrito antes de mirar los resultados. La historia completa está en la [guía](docs/guias/GUIA_COMPLETA.md#6-los-cuatro-modelos-de-partido-de-v1-a-v4) y las fórmulas, en [`MODELOS_MATEMATICOS.md`](MODELOS_MATEMATICOS.md).

---

## Resultados

<p align="center">
  <img src="docs/img/logloss_modelos.png" width="720" alt="Log loss de cada predictor: frecuencia, v1, v2 y mercado">
</p>

| Señal | Resultado |
|---|---|
| Partidos evaluados walk-forward | 14.293 (Primera y Segunda, 2009/10–2025/26) |
| v2 frente a v1 | Log loss −0,0070, IC95 % [−0,0087; −0,0055], **mejor en 17/17 temporadas** |
| v2 frente al mercado | +0,018 peor; peso óptimo de v2 en una mezcla con el mercado: **0** |
| v4 frente al mercado | −0,0022, IC95 % [−0,0029; −0,0016], **5/5 temporadas ciegas** → probabilidad oficial |
| Simulador de ligas | Brier 0,068 frente a 0,10 de las referencias, **14/14 temporadas** |
| Elo de selecciones | Log loss 0,860 frente a 0,870 del Elo simple, 6/6 años (validado, sin integrar) |
| Quiniela, 62 jornadas con premios reales | ROI entre **−38 % y −87 %**: ninguna estrategia gana |
| EV con el % real del público | Jugar solo si EV > 1: **−74 %**. Sin evidencia de valor positivo |

<table>
<tr>
<td width="50%"><img src="docs/img/simulador_posiciones_primera.png" alt="Probabilidad de cada puesto final en Primera"></td>
<td width="50%"><img src="docs/img/champions_rondas.png" alt="Probabilidad de llegar a cada ronda de la Champions"></td>
</tr>
<tr>
<td align="center"><sub>Primera 2026/27: probabilidad de cada puesto final</sub></td>
<td align="center"><sub>Champions 2026/27: probabilidad de llegar a cada ronda</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/img/brecha_mercado_temporadas.png" alt="Log loss por temporada de v1, v2 y el mercado"></td>
<td width="50%"><img src="docs/img/quiniela_roi.png" alt="ROI del backtest de la Quiniela"></td>
</tr>
<tr>
<td align="center"><sub>La distancia con el mercado, temporada a temporada</sub></td>
<td align="center"><sub>Backtest con premios reales: todo en pérdidas</sub></td>
</tr>
</table>

---

## Los Excel

Tres libros generados por el código, con listas desplegables (celdas amarillas), barras de datos, mapas de calor y gráficas que se recalculan solas. Se explican hoja por hoja en la **[guía de los Excel](docs/guias/EXCELS.md)**.

<p align="center"><img src="docs/img/excel/excel_sim_resumen.png" width="860" alt="Excel del simulador: probabilidad de cada zona por equipo"></p>

| Libro | Lo mejor que tiene |
|---|---|
| **`simulacion_temporada.xlsx`** | Probabilidad de título, Europa, ascenso o descenso de cada equipo **hoy o tras cualquier jornada ya jugada**; hoja «Cambios» con quién gana y quién pierde opciones cada jornada y por qué resultado; mapa de calor de puestos; los partidos que más mueven las opciones; ficha de cada equipo con su evolución jornada a jornada |
| **`simulacion_champions.xlsx`** | Probabilidad de cada club de llegar a octavos, cuartos, semifinales, final y campeón; hoja de clubes españoles; reglas del cuadro |
| **`Quiniela_seguimiento.xlsx`** | Pronóstico de la jornada con la reducción oficial de 16 apuestas, historial de aciertos frente a ChatGPT, Claude, Gemini y el público, y balance con los premios oficiales de SELAE (lo rellena un script) |

<table>
<tr>
<td width="50%"><img src="docs/img/excel/excel_sim_cambios.png" alt="Hoja Cambios del simulador"></td>
<td width="50%"><img src="docs/img/excel/excel_ucl_resumen.png" alt="Resumen del Excel de la Champions"></td>
</tr>
<tr>
<td align="center"><sub>Quién gana y quién pierde opciones en cada jornada</sub></td>
<td align="center"><sub>Champions: probabilidad de cada ronda</sub></td>
</tr>
</table>

---

## Cómo funciona

```mermaid
flowchart LR
    FD["Football-Data<br/>resultados y cuotas"] --> M["Modelos<br/>v1 · v2 · v4"]
    SELAE["SELAE<br/>jornada y % público"] --> PJ["predecir_jornada"]
    M --> PJ
    M --> SIM["Simulador<br/>de ligas"]
    FD --> BD[("SQLite")] --> SIM
    WIKI["Wikipedia<br/>Champions"] --> CH["Simulador<br/>Champions"]
    PJ --> REG[("Registro<br/>prospectivo")]
    PJ --> OUT["JSON · Excel<br/>dashboard"]
    SIM --> OUT
    CH --> OUT
```

Cada día, en GitHub Actions: resultados → base de datos → simulaciones → jornada de Quiniela → registro prospectivo → commit de los datos. Al encender el PC, un script de sincronización baja los datos y copia los Excel a `EXCELS/`. El detalle está en la [guía completa](docs/guias/GUIA_COMPLETA.md#3-arquitectura).

---

## Las matemáticas en un minuto

**Elo.** Cada equipo tiene un rating. La puntuación esperada del local y la actualización tras el partido (v2, con margen de goles) son:

```math
E_H = \frac{1}{1 + 10^{-(R_H + 55 - R_A)/400}}, \qquad
\Delta R = 16\,\big(\ln(|g_H - g_A| + 1) + 1\big)\,(S_H - E_H).
```

**Goles.** Poisson con ataque, defensa y ventaja local, más la corrección de Dixon-Coles para los marcadores bajos:

```math
\log\lambda = \beta_0 + \alpha_{\text{ataque}} + \delta_{\text{defensa}} + \eta\,\mathbb 1[\text{local}], \qquad P(i,j) \propto \tau_\rho(i,j)\,\mathrm{Pois}(i;\lambda_H)\,\mathrm{Pois}(j;\lambda_A).
```

**Elo + XGBoost + goles (v2)** combina sus tres modelos por media geométrica. El **Mercado calibrado (v4)** corrige el mercado sin margen $`\boldsymbol\pi`$:

```math
\mathbf p = \mathrm{softmax}\big(1.11\,\boldsymbol\ell(\boldsymbol\pi) + (0,\ 0.017,\ -0.058)\big).
```

Todo se decide por **log loss** con intervalos de confianza por temporada. El desarrollo completo, con unos 35 artículos citados, está en [`MODELOS_MATEMATICOS.md`](MODELOS_MATEMATICOS.md).

---

## Inicio rápido

```powershell
git clone https://github.com/David-Guil-Barranco/ml-sports-analytics.git
cd ml-sports-analytics
python -m venv .venv
.venv\Scripts\Activate.ps1          # Linux / WSL: source .venv/bin/activate
pip install -r requirements.txt
pytest tests/
```

| Comando | Qué hace | Salida |
|---|---|---|
| `python src\quiniela\predecir_jornada.py --no-registrar` | Jornada abierta: probabilidades, propuestas, Pleno al 15 | `outputs/jornada_actual.{json,csv}` |
| `python src\actualizar_todo.py` | Resultados, BD, simulador de ligas y Champions | `outputs/`, `EXCELS/` |
| `python -m simulador --liga todas` (con `PYTHONPATH=src`) | Simulación de Primera y Segunda | JSON y Excel |
| `python -m champions` (con `PYTHONPATH=src`) | Simulación de la Champions | JSON y Excel |
| `python src\quiniela\seguimiento_excel.py` | Excel de seguimiento de la Quiniela | `EXCELS/Quiniela_seguimiento.xlsx` |
| `python src\quiniela\registro_prospectivo.py evaluar` | Cómo van v1, v2 y el mercado en 2026/27 | Consola |

> [!TIP]
> Si Windows bloquea la `.venv` (error `0x800711C7`), usa los lanzadores de WSL de [`LEEME_COMANDOS.txt`](LEEME_COMANDOS.txt). Todo está explicado en la [guía de uso](docs/guias/GUIA_DE_USO.md).

---

## Estructura

```
src/
├── laliga/         modelos de partido: v1 (modelo_base.py), v2/, v3/ (descartado), v4/
├── quiniela/       herramienta de jornada, cartera, EV, congelación, registro, backtests, Excel de seguimiento
├── simulador/      Monte Carlo de Primera y Segunda + Excel
├── champions/      Elo europeo, simulación del torneo + Excel
├── selecciones/    Elo de selecciones
├── bd/             base de datos SQLite
├── docs/           generador de figuras
└── wsl/            lanzadores para WSL
data/               CSV de entrada, salidas versionadas y registros prospectivos
docs/
├── guias/          guía completa, guía de uso y guía de los Excel
├── protocolo_*.md  protocolos escritos antes de cada experimento
├── laliga/ quiniela/ simulador/ champions/ selecciones/ bd/   informes generados
├── historico/      planes e informes fechados
└── img/            figuras y capturas de los Excel
tests/              ~190 tests con pytest
```

El árbol completo y explicado está en la [guía completa](docs/guias/GUIA_COMPLETA.md#4-estructura-del-repositorio).

---

## Documentación

| Documento | Qué cubre |
|---|---|
| [**Guía completa**](docs/guias/GUIA_COMPLETA.md) | Arquitectura, datos, los cuatro modelos, herramientas, automatización, resultados, lo descartado, limitaciones y glosario |
| [**Modelos matemáticos**](MODELOS_MATEMATICOS.md) | Todas las fórmulas con las constantes reales del código, bibliografía APA con DOI y fuentes de datos citadas |
| [**Guía de los Excel**](docs/guias/EXCELS.md) | Cada hoja de los tres libros, con capturas |
| [**Guía de uso**](docs/guias/GUIA_DE_USO.md) | Instalar, rutina semanal, comandos y problemas frecuentes |
| [**Estado**](docs/ESTADO.md) | Dónde está el proyecto hoy y qué quedaría por hacer |
| [**Índice de documentación**](docs/README.md) | Protocolos, informes generados, histórico y galería de figuras |
| [`AGENTS.md`](AGENTS.md) | Contexto operativo y contratos de los JSON |

---

## Rigor

- **Sin fuga temporal.** Los partidos simultáneos se predicen antes de actualizar ningún estado y en la Quiniela todo se congela el viernes a las 00:00. Hay tests específicos.
- **Walk-forward** en todas las evaluaciones: cada temporada se predice solo con las anteriores.
- **Protocolos previos.** Cada experimento nuevo tiene un protocolo escrito antes de mirar los resultados y una confirmación ciega que se ejecuta una sola vez.
- **Intervalos por temporada.** Las diferencias se dan con IC95 % por bootstrap de temporadas, no de partidos.
- **Modelos congelados en 2026/27** con huellas SHA-256 y un registro prospectivo encadenado: es la única prueba limpia que queda.
- **Informes generados por scripts**, nunca editados a mano.

---

## Limitaciones

- El mercado sigue por delante de cualquier modelo basado solo en resultados.
- Las cuotas históricas de Football-Data no tienen hora de captura.
- P(13+) y el EV suponen que los partidos son independientes; el EV del público sale sobreestimado.
- Los partidos de femenino y de selecciones usan el % del público, no un modelo.
- La validación de la Champions solo tiene dos campeones.

La lista completa está en la [guía](docs/guias/GUIA_COMPLETA.md#16-limitaciones-conocidas).

---

## Fuentes de datos

[Football-Data.co.uk](https://www.football-data.co.uk) (resultados y cuotas) · SELAE (jornadas, % del público, notas de prensa) · [QuinielaProData](https://github.com/QuinielaProData/quinielapro-data) (tarjetas) · ApuestaQuiniela (premios 2024–2026) · footballcsv y openfootball (Champions y calendario, CC0) · TheSportsDB (calendario de Segunda, uso personal) · Wikipedia (Champions 2026/27, CC BY-SA 4.0) · [martj42/international_results](https://github.com/martj42/international_results) (selecciones, CC0).

Las citas completas (APA 7, con licencias) están en [`MODELOS_MATEMATICOS.md` §16](MODELOS_MATEMATICOS.md#16-fuentes-de-datos) y la bibliografía académica en la [§15](MODELOS_MATEMATICOS.md#15-referencias). Para citar el proyecto, ver [`CITATION.cff`](CITATION.cff).

---

## Licencia

[MIT](LICENSE). Los datos de terceros conservan sus propias licencias (ver [fuentes](#fuentes-de-datos)).

<div align="center"><sub>Proyecto personal de David Guil · Temporada 2026/27 en curso · Desarrollo aparcado desde diciembre de 2026</sub></div>
