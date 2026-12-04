<div align="center">

<img src="docs/img/banner.svg" alt="1-X-2 predictor for LaLiga, Segunda, the Champions League and La Quiniela" width="100%">

<br>

[Español](README.md) · **English**

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![pandas](https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![XGBoost](https://img.shields.io/badge/XGBoost-1f6feb?style=flat-square)](https://xgboost.ai/)
[![SQLite](https://img.shields.io/badge/SQLite-local_DB-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-daily-2088FF?style=flat-square&logo=githubactions&logoColor=white)](.github/workflows/actualizar_diario.yml)
[![Tests](https://img.shields.io/badge/tests-~190_pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white)](tests/)
[![MIT License](https://img.shields.io/badge/license-MIT-green?style=flat-square)](LICENSE)

**1-X-2 probabilities for Spain's first and second divisions, league and Champions League simulations, interactive Excel workbooks and an honest test bench for La Quiniela, the Spanish football pools.**

[Full guide](docs/guias/GUIA_COMPLETA.md) · [Mathematical models](MODELOS_MATEMATICOS.md) · [Excel guide](docs/guias/EXCELS.md) · [User guide](docs/guias/GUIA_DE_USO.md) · [Status](docs/ESTADO.md)

<sub>The code, the reports and the detailed documentation are in Spanish. This page is an English summary.</sub>

</div>

---

## Contents

- [In short](#in-short)
- [What it does](#what-it-does)
- [The four models](#the-four-models)
- [Results](#results)
- [The Excel workbooks](#the-excel-workbooks)
- [How it works](#how-it-works)
- [The maths in one minute](#the-maths-in-one-minute)
- [Quick start](#quick-start)
- [Layout](#layout)
- [Documentation](#documentation)
- [Rigour](#rigour)
- [Limitations](#limitations)
- [Data sources](#data-sources)
- [License](#license)

---

## In short

It started as an attempt to win more football pools and turned into a different question: **how much can you really know about a match from public data, and what is that worth?** What the project measured:

- A model built only on past results gets you part of the way, and **the betting market still predicts better**.
- Starting from the market and correcting its biases beats it **by a small but consistent margin**.
- In La Quiniela, which pays out 55 % of the stakes, **no strategy made a profit** in backtests with real prizes.

> **Honest note.** This is an analysis tool, not a way to make money. Negative results are documented in as much detail as positive ones.

**Status (December 2026):** the system runs by itself every day on GitHub Actions and development is **parked**. The 2026/27 season is a clean prospective test, with the models frozen.

---

## What it does

| Component | Output |
|---|---|
| **Match predictor** | $`p(1), p(X), p(2)`$ for every first- and second-division match (see [the four models](#the-four-models)) |
| **Matchday tool** | Reads the open Quiniela matchday, proposes the entry with the highest P(13+) and the one with the highest pari-mutuel expected value, and predicts the 15th match (*Pleno al 15*) |
| **League simulator** | 10,000 Monte Carlo seasons with LaLiga's tie-breakers and the Segunda play-off: probability of each final position |
| **Champions League simulator** | League phase and knockout rounds with a custom European Elo that links the national leagues |
| **Interactive Excel workbooks** | Matchday-by-matchday league simulator, Champions League and Quiniela tracker, with drop-down lists and charts ([see](#the-excel-workbooks)) |
| **Prospective log** | Models frozen with SHA-256 fingerprints; every prediction is recorded before kick-off in a hash chain |
| **Database** | SQLite with LaLiga since 1993/94, Segunda since 1996/97, the Champions League since 1992/93 and the current fixtures |
| **Automation** | GitHub Actions downloads, simulates and records every day; the home PC only syncs and opens the workbooks |

---

## The four models

The code refers to them by number; each one also has a name that says what it is.

| Code | Name | What it is | Status and why |
|---|---|---|---|
| **v1** | **Classic Elo** | Elo + recent form + softmax regression | **Archived.** v2 beats it in all 17 seasons; still computed in parallel as a baseline |
| **v2** | **Elo + XGBoost + goals** | Three results-only models (improved Elo, XGBoost and Poisson/Dixon-Coles) combined | **Official when there are no odds.** The market beats it by 0.018 log loss |
| **v3** | **Extra features** | 33 attempts to improve v2: rest days, shots on target, attack-defence ratings, stacking… | **Discarded.** None met the pre-registered criterion, so there is no v3 |
| **v4** | **Calibrated market** | Average bookmaker odds without the margin + a correction of the market's biases | **Official when odds exist.** Beats the raw market in 5/5 blind seasons |

Every step was decided by log loss with season-level confidence intervals, against a criterion written before looking at the results. The full story is in the [guide](docs/guias/GUIA_COMPLETA.md#6-los-cuatro-modelos-de-partido-de-v1-a-v4) and the formulas in [`MODELOS_MATEMATICOS.md`](MODELOS_MATEMATICOS.md).

---

## Results

<p align="center">
  <img src="docs/img/logloss_modelos.png" width="720" alt="Log loss of each predictor: frequency, v1, v2 and market">
</p>

| Signal | Result |
|---|---|
| Matches evaluated walk-forward | 14,293 (first and second division, 2009/10–2025/26) |
| v2 vs v1 | Log loss −0.0070, 95 % CI [−0.0087, −0.0055], **better in 17/17 seasons** |
| v2 vs market | 0.018 worse; optimal weight of v2 in a blend with the market: **0** |
| v4 vs market | −0.0022, 95 % CI [−0.0029, −0.0016], **5/5 blind seasons** → official probability |
| League simulator | Brier 0.068 vs 0.10 for the baselines, **14/14 seasons** |
| National-team Elo | Log loss 0.860 vs 0.870 for plain Elo, 6/6 years (validated, not yet integrated) |
| Quiniela, 62 matchdays with real prizes | ROI between **−38 % and −87 %**: no strategy wins |
| EV with the real public betting shares | Playing only when EV > 1: **−74 %**. No evidence of positive value |

<table>
<tr>
<td width="50%"><img src="docs/img/simulador_posiciones_primera.png" alt="Probability of each final position in LaLiga"></td>
<td width="50%"><img src="docs/img/champions_rondas.png" alt="Probability of reaching each Champions League round"></td>
</tr>
<tr>
<td align="center"><sub>LaLiga 2026/27: probability of each final position</sub></td>
<td align="center"><sub>Champions League 2026/27: probability of reaching each round</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/img/brecha_mercado_temporadas.png" alt="Log loss by season for v1, v2 and the market"></td>
<td width="50%"><img src="docs/img/quiniela_roi.png" alt="ROI of the Quiniela backtest"></td>
</tr>
<tr>
<td align="center"><sub>The gap with the market, season by season</sub></td>
<td align="center"><sub>Backtest with real prizes: every strategy loses</sub></td>
</tr>
</table>

---

## The Excel workbooks

Three workbooks generated by the code, with drop-down lists (yellow cells), data bars, heat maps and charts that recalculate by themselves. The [Excel guide](docs/guias/EXCELS.md) (in Spanish) goes through them sheet by sheet.

<p align="center"><img src="docs/img/excel/excel_sim_resumen.png" width="860" alt="League simulator workbook: probability of each zone per team"></p>

| Workbook | Highlights |
|---|---|
| **`simulacion_temporada.xlsx`** | Each team's chance of the title, Europe, promotion or relegation **today or after any completed matchday**; a "Cambios" sheet showing who gained or lost the most each matchday and which result caused it; a heat map of final positions; the fixtures that move the odds the most; a team sheet with its matchday-by-matchday evolution |
| **`simulacion_champions.xlsx`** | Each club's probability of reaching the last 16, quarter-finals, semi-finals, final and winning; a sheet for the Spanish clubs; the bracket rules |
| **`Quiniela_seguimiento.xlsx`** | The matchday entry with the official 16-bet reduced system, a hit record against ChatGPT, Claude, Gemini and the public, and a balance with SELAE's official prizes (filled in by a script) |

<table>
<tr>
<td width="50%"><img src="docs/img/excel/excel_sim_cambios.png" alt="Changes sheet of the league simulator"></td>
<td width="50%"><img src="docs/img/excel/excel_ucl_resumen.png" alt="Summary sheet of the Champions League workbook"></td>
</tr>
<tr>
<td align="center"><sub>Who gains and who loses ground each matchday</sub></td>
<td align="center"><sub>Champions League: probability of each round</sub></td>
</tr>
</table>

---

## How it works

```mermaid
flowchart LR
    FD["Football-Data<br/>results and odds"] --> M["Models<br/>v1 · v2 · v4"]
    SELAE["SELAE<br/>matchday and public %"] --> PJ["predecir_jornada"]
    M --> PJ
    M --> SIM["League<br/>simulator"]
    FD --> BD[("SQLite")] --> SIM
    WIKI["Wikipedia<br/>Champions League"] --> CH["Champions<br/>simulator"]
    PJ --> REG[("Prospective<br/>log")]
    PJ --> OUT["JSON · Excel<br/>dashboard"]
    SIM --> OUT
    CH --> OUT
```

Every day on GitHub Actions: results → database → simulations → Quiniela matchday → prospective log → commit of the data. When the home PC starts, a sync script pulls the data and copies the workbooks to `EXCELS/`. Details are in the [full guide](docs/guias/GUIA_COMPLETA.md#3-arquitectura).

---

## The maths in one minute

**Elo.** Each team has a rating. The home side's expected score and the update after the match (v2, with goal margin) are:

```math
E_H = \frac{1}{1 + 10^{-(R_H + 55 - R_A)/400}}, \qquad
\Delta R = 16\,\big(\ln(|g_H - g_A| + 1) + 1\big)\,(S_H - E_H).
```

**Goals.** Poisson with attack, defence and home advantage, plus the Dixon-Coles correction for low scores:

```math
\log\lambda = \beta_0 + \alpha_{\text{attack}} + \delta_{\text{defence}} + \eta\,\mathbb 1[\text{home}], \qquad P(i,j) \propto \tau_\rho(i,j)\,\mathrm{Pois}(i;\lambda_H)\,\mathrm{Pois}(j;\lambda_A).
```

**Elo + XGBoost + goals (v2)** combines its three models with a geometric mean. The **calibrated market (v4)** corrects the margin-free market probabilities $`\boldsymbol\pi`$:

```math
\mathbf p = \mathrm{softmax}\big(1.11\,\boldsymbol\ell(\boldsymbol\pi) + (0,\ 0.017,\ -0.058)\big).
```

Every decision is made on **log loss** with season-level confidence intervals. The full derivation, citing about 35 papers, is in [`MODELOS_MATEMATICOS.md`](MODELOS_MATEMATICOS.md).

---

## Quick start

```powershell
git clone https://github.com/David-Guil-Barranco/ml-sports-analytics.git
cd ml-sports-analytics
python -m venv .venv
.venv\Scripts\Activate.ps1          # Linux / WSL: source .venv/bin/activate
pip install -r requirements.txt
pytest tests/
```

| Command | What it does | Output |
|---|---|---|
| `python src\quiniela\predecir_jornada.py --no-registrar` | Open matchday: probabilities, proposed entries, 15th match | `outputs/jornada_actual.{json,csv}` |
| `python src\actualizar_todo.py` | Results, database, league and Champions League simulators | `outputs/`, `EXCELS/` |
| `python -m simulador --liga todas` (with `PYTHONPATH=src`) | First and second division simulation | JSON and Excel |
| `python -m champions` (with `PYTHONPATH=src`) | Champions League simulation | JSON and Excel |
| `python src\quiniela\seguimiento_excel.py` | Quiniela tracking workbook | `EXCELS/Quiniela_seguimiento.xlsx` |
| `python src\quiniela\registro_prospectivo.py evaluar` | How v1, v2 and the market are doing in 2026/27 | Console |

> [!TIP]
> If Windows blocks the `.venv` (error `0x800711C7`), use the WSL launchers listed in [`LEEME_COMANDOS.txt`](LEEME_COMANDOS.txt). The [user guide](docs/guias/GUIA_DE_USO.md) covers it all.

---

## Layout

```
src/
├── laliga/         match models: v1 (modelo_base.py), v2/, v3/ (discarded), v4/
├── quiniela/       matchday tool, portfolio, EV, freezing, prospective log, backtests, tracking workbook
├── simulador/      Monte Carlo for the first and second division + Excel
├── champions/      European Elo, tournament simulation + Excel
├── selecciones/    national-team Elo
├── bd/             SQLite database
├── docs/           figure generator
└── wsl/            WSL launchers
data/               input CSVs, versioned outputs and prospective logs
docs/
├── guias/          full guide, user guide and Excel guide
├── protocolo_*.md  protocols written before each experiment
├── laliga/ quiniela/ simulador/ champions/ selecciones/ bd/   generated reports
├── historico/      dated plans and reports
└── img/            figures and workbook screenshots
tests/              ~190 pytest tests
```

---

## Documentation

All documents are in Spanish.

| Document | Covers |
|---|---|
| [**Full guide**](docs/guias/GUIA_COMPLETA.md) | Architecture, data, the four models, tools, automation, results, what was dropped, limitations and glossary |
| [**Mathematical models**](MODELOS_MATEMATICOS.md) | Every formula with the constants used in the code, APA bibliography with DOIs and cited data sources |
| [**Excel guide**](docs/guias/EXCELS.md) | Every sheet of the three workbooks, with screenshots |
| [**User guide**](docs/guias/GUIA_DE_USO.md) | Installation, weekly routine, commands and troubleshooting |
| [**Status**](docs/ESTADO.md) | Where the project stands and what is left |
| [**Documentation index**](docs/README.md) | Protocols, generated reports, archive and figure gallery |
| [`AGENTS.md`](AGENTS.md) | Operational context and JSON contracts |

---

## Rigour

- **No temporal leakage.** Matches played at the same time are predicted before any state is updated, and for the Quiniela everything is frozen at 00:00 on Friday. There are dedicated tests.
- **Walk-forward** in every evaluation: each season is predicted using only earlier seasons.
- **Pre-registered protocols.** Every new experiment has a protocol written before looking at the results and a blind confirmation that is run only once.
- **Season-level intervals.** Differences come with 95 % CIs from a bootstrap over seasons, not over matches.
- **Models frozen for 2026/27** with SHA-256 fingerprints and a chained prospective log: the only clean test left.
- **Reports generated by scripts**, never edited by hand.

---

## Limitations

- The market is still ahead of any model built only on results.
- Football-Data's historical odds have no capture time.
- P(13+) and the EV assume matches are independent; the public's EV comes out overestimated.
- Women's and national-team matches use the public's betting shares, not a model.
- The Champions League validation has only two winners.

---

## Data sources

[Football-Data.co.uk](https://www.football-data.co.uk) (results and odds) · SELAE, the Spanish state lottery operator (matchdays, public betting shares, press releases) · [QuinielaProData](https://github.com/QuinielaProData/quinielapro-data) (entries) · ApuestaQuiniela (prizes 2024–2026) · footballcsv and openfootball (Champions League and fixtures, CC0) · TheSportsDB (Segunda fixtures, personal use) · Wikipedia (Champions League 2026/27, CC BY-SA 4.0) · [martj42/international_results](https://github.com/martj42/international_results) (national teams, CC0).

Full citations (APA 7, with licences) are in [`MODELOS_MATEMATICOS.md` §16](MODELOS_MATEMATICOS.md#16-fuentes-de-datos) and the academic bibliography in [§15](MODELOS_MATEMATICOS.md#15-referencias). To cite the project, see [`CITATION.cff`](CITATION.cff).

---

## License

[MIT](LICENSE). Third-party data keeps its own licences (see [data sources](#data-sources)).

<div align="center"><sub>Personal project by David Guil · 2026/27 season in progress · Development parked since December 2026</sub></div>
