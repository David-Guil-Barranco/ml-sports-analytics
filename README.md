<div align="center">

<img src="docs/img/banner.svg" alt="Predictor 1-X-2 de Primera, Segunda, Champions y La Quiniela" width="100%">

<br>

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![pandas](https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![XGBoost](https://img.shields.io/badge/XGBoost-ensamble-1f6feb?style=flat-square)](https://xgboost.ai/)
[![SQLite](https://img.shields.io/badge/SQLite-BD_local-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-diario-2088FF?style=flat-square&logo=githubactions&logoColor=white)](.github/workflows/actualizar_diario.yml)
[![Tests](https://img.shields.io/badge/tests-~190_pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white)](tests/)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-green?style=flat-square)](#licencia)

**Probabilidades 1-X-2 para Primera y Segunda, simulaciones de liga y Champions, y un banco de pruebas honesto para La Quiniela.**

[Guía completa](docs/GUIA_COMPLETA.md) · [Modelos matemáticos](MODELOS_MATEMATICOS.md) · [Guía de uso](docs/GUIA_DE_USO.md) · [Estado](docs/ESTADO.md)

</div>

---

## Contenido

- [Qué hace](#qué-hace)
- [Por qué existe](#por-qué-existe)
- [Resultados](#resultados)
- [Cómo funciona](#cómo-funciona)
- [Las matemáticas en un minuto](#las-matemáticas-en-un-minuto)
- [Inicio rápido](#inicio-rápido)
- [Uso diario](#uso-diario)
- [Estructura](#estructura)
- [Documentación](#documentación)
- [Rigor y calidad](#rigor-y-calidad)
- [Limitaciones](#limitaciones)
- [Fuentes de datos](#fuentes-de-datos)
- [Licencia](#licencia)

---

## Qué hace

| Pieza | Qué produce |
|---|---|
| **Predictor de partidos** | $`p(1), p(X), p(2)`$ para cada partido de Primera y Segunda: mercado calibrado (v4) cuando hay cuota y un ensamble propio (v2: Elo + XGBoost + Dixon-Coles) cuando no |
| **Herramienta de jornada** | Lee la jornada abierta de La Quiniela, propone el sistema de máxima P(13+) y el de máximo valor esperado pari-mutuel, y predice el Pleno al 15 |
| **Simulador de ligas** | 10.000 temporadas Monte Carlo con los desempates de LaLiga y el playoff de Segunda: probabilidad de cada puesto final |
| **Simulador de Champions** | Fase de liga y eliminatorias con un Elo europeo propio que conecta las ligas entre sí |
| **Registro prospectivo** | Modelos congelados con huellas SHA-256 y cada predicción apuntada antes del cierre en una cadena de hashes |
| **Base de datos** | SQLite con Primera desde 1993/94, Segunda desde 1996/97, Champions desde 1992/93 y el calendario actual |
| **Automatización** | GitHub Actions descarga, simula y registra cada día; el PC de casa solo sincroniza y abre los Excel |

---

## Por qué existe

Empezó como un intento de acertar más quinielas y se convirtió en otra pregunta: **¿cuánto se puede saber de verdad de un partido con datos públicos, y cuánto vale eso?**

La respuesta del proyecto, medida con cuidado:

- Un modelo propio basado solo en resultados llega hasta cierto punto, y **el mercado de apuestas sigue siendo mejor**.
- Partiendo del mercado y corrigiendo sus sesgos se le gana **por poco pero de forma estable**.
- En La Quiniela, que devuelve el 55 % de lo recaudado, **ninguna estrategia ha dado beneficio** en los backtests con premios reales.

> **Nota honesta.** Esto es una herramienta de análisis, no un sistema para ganar dinero. Los resultados negativos están documentados con el mismo detalle que los positivos.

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
| Elo de selecciones | Log loss 0,860 frente a 0,870 del Elo simple, 6/6 años |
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

Cada día, en GitHub Actions: resultados → base de datos → simulaciones → jornada de Quiniela → registro prospectivo → commit de los datos. El detalle está en la [guía completa](docs/GUIA_COMPLETA.md#3-arquitectura).

---

## Las matemáticas en un minuto

**Elo.** Cada equipo tiene un rating; la puntuación esperada del local y la actualización tras el partido (v2, con margen de goles) son

```math
E_H = \frac{1}{1 + 10^{-(R_H + 55 - R_A)/400}}, \qquad
\Delta R = 16\,\big(\ln(|g_H - g_A| + 1) + 1\big)\,(S_H - E_H).
```

**Goles.** Poisson con ataque, defensa y ventaja local, más la corrección de Dixon-Coles para los marcadores bajos:

```math
\log\lambda = \beta_0 + \alpha_{\text{ataque}} + \delta_{\text{defensa}} + \eta\,\mathbb 1[\text{local}], \qquad P(i,j) \propto \tau_\rho(i,j)\,\mathrm{Pois}(i;\lambda_H)\,\mathrm{Pois}(j;\lambda_A).
```

**v2** combina softmax, XGBoost y Dixon-Coles por media geométrica. **v4** recalibra el mercado sin margen $`\boldsymbol\pi`$:

```math
\mathbf p = \mathrm{softmax}\big(1.11\,\boldsymbol\ell(\boldsymbol\pi) + (0,\ 0.017,\ -0.058)\big).
```

Todo se decide por **log loss** con intervalos de confianza por temporada. Desarrollo completo en [`MODELOS_MATEMATICOS.md`](MODELOS_MATEMATICOS.md).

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

Predecir la jornada abierta de La Quiniela (sin tocar el registro prospectivo):

```powershell
python src\quiniela\predecir_jornada.py --no-registrar --presupuesto 6
```

Simular Primera y Segunda:

```powershell
$env:PYTHONPATH = "src"; python -m simulador --liga todas --sims 10000
```

> [!TIP]
> Si Windows bloquea la `.venv` (error `0x800711C7`), usa los lanzadores de WSL de [`LEEME_COMANDOS.txt`](LEEME_COMANDOS.txt). Todo está explicado en la [guía de uso](docs/GUIA_DE_USO.md).

---

## Uso diario

| Comando | Qué hace | Salida |
|---|---|---|
| `src/quiniela/predecir_jornada.py` | Jornada abierta: probabilidades, propuestas, Pleno al 15 | `outputs/jornada_actual.{json,csv}` |
| `src/actualizar_todo.py` | Resultados, BD, simulador de ligas y Champions | `outputs/`, `EXCELS/` |
| `python -m simulador` | Simulación de Primera y Segunda | `outputs/simulacion_temporada.json`, Excel |
| `python -m champions` | Simulación de la Champions | `outputs/simulacion_champions.json`, Excel |
| `src/quiniela/seguimiento_excel.py` | Excel de seguimiento de la Quiniela | `EXCELS/Quiniela_seguimiento.xlsx` |
| `src/quiniela/registro_prospectivo.py evaluar` | Cómo van v1, v2 y el mercado en 2026/27 | Consola |
| `src/docs/generar_figuras.py` | Figuras de esta documentación | `docs/img/` |

---

## Estructura

```
src/
├── laliga/         modelos de partido: v1 (modelo_base.py), v2/, v3/ (negativo), v4/
├── quiniela/       herramienta de jornada, cartera, EV, congelación, registro, backtests
├── simulador/      Monte Carlo de Primera y Segunda
├── champions/      Elo europeo y simulación del torneo
├── selecciones/    Elo de selecciones
├── bd/             base de datos SQLite
├── docs/           generador de figuras
└── wsl/            lanzadores para WSL
data/               CSV de entrada, salidas versionadas y registros prospectivos
docs/               documentación, protocolos e informes generados
tests/              ~190 tests con pytest
```

Árbol completo y explicado en la [guía completa](docs/GUIA_COMPLETA.md#4-estructura-del-repositorio).

---

## Documentación

| Documento | Qué cubre |
|---|---|
| [**Guía completa**](docs/GUIA_COMPLETA.md) | Arquitectura, datos, cada modelo y herramienta, automatización, resultados, limitaciones y glosario |
| [**Modelos matemáticos**](MODELOS_MATEMATICOS.md) | Todas las fórmulas con las constantes reales del código, bibliografía APA con DOI y fuentes de datos citadas |
| [**Guía de uso**](docs/GUIA_DE_USO.md) | Instalar, rutina semanal, comandos y problemas frecuentes |
| [**Estado**](docs/ESTADO.md) | Dónde está el proyecto hoy y qué viene después |
| [**Índice de documentación**](docs/README.md) | Protocolos, informes generados y galería de figuras |
| [`AGENTS.md`](AGENTS.md) | Contexto operativo y contratos de los JSON |

---

## Rigor y calidad

- **Sin fuga temporal.** Los partidos simultáneos se predicen antes de actualizar ningún estado; en la Quiniela todo se congela el viernes 00:00. Hay tests específicos.
- **Walk-forward** en todas las evaluaciones: cada temporada se predice solo con las anteriores.
- **Protocolos previos.** Cada experimento nuevo tiene un protocolo escrito antes de mirar resultados y una confirmación ciega que se ejecuta una sola vez (bloqueada con `.lock`).
- **Intervalos por temporada.** Las diferencias se dan con IC95 % por bootstrap de temporadas, no de partidos.
- **Modelos congelados en 2026/27** con huellas SHA-256 y un registro prospectivo encadenado: la única prueba limpia.
- **Informes generados por scripts**, nunca editados a mano.

---

## Limitaciones

- El mercado sigue por delante de cualquier modelo basado solo en resultados.
- Las cuotas históricas de Football-Data no tienen hora de captura.
- P(13+) y el EV suponen independencia entre partidos; el EV del público sale sobreestimado.
- Los partidos de femenino y de selecciones usan el % del público, no un modelo.
- La validación de la Champions tiene solo dos campeones.

Lista completa en la [guía](docs/GUIA_COMPLETA.md#16-limitaciones-conocidas).

---

## Fuentes de datos

[Football-Data.co.uk](https://www.football-data.co.uk) (resultados y cuotas) · SELAE (jornadas, % del público, notas de prensa) · [QuinielaProData](https://github.com/QuinielaProData/quinielapro-data) (tarjetas) · ApuestaQuiniela (premios 2024–2026) · footballcsv y openfootball (Champions y calendario, CC0) · TheSportsDB (calendario de Segunda, uso personal) · Wikipedia (Champions 2026/27, CC BY-SA 4.0) · [martj42/international_results](https://github.com/martj42/international_results) (selecciones, CC0). Citas completas (APA 7, con licencias) en [`MODELOS_MATEMATICOS.md` §16](MODELOS_MATEMATICOS.md#16-fuentes-de-datos); precauciones de uso en la [guía](docs/GUIA_COMPLETA.md#5-datos-y-fuentes). La bibliografía académica (unos 35 artículos con DOI) está en la [§15](MODELOS_MATEMATICOS.md#15-referencias).

<details>
<summary><b>Código heredado</b></summary>

`src/laliga/app.py` (Streamlit + Gemini), `src/laliga/simulador.py` y `src/tenis/` son el código original del repositorio (value bets con XGBoost y Kelly). No forman parte del flujo actual ni se han reevaluado. `app.py` necesita `GEMINI_API_KEY` en `.env` (ver `.env.example`).
</details>

---

## Licencia

MIT. Los datos de terceros conservan sus propias licencias (ver [fuentes](#fuentes-de-datos)).

<div align="center"><sub>Proyecto personal de David Guil · Temporada 2026/27 en curso · Última revisión de la documentación: diciembre de 2026</sub></div>
