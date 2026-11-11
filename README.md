# Predictor 1-X-2 de Primera y Segunda y sistemas de Quiniela

Modelo propio para estimar probabilidades 1-X-2 de los partidos de Primera (`SP1`) y Segunda (`SP2`) a partir solo de resultados históricos (Elo, forma y goles), y herramientas para convertir esas probabilidades en boletos de La Quiniela y evaluarlos contra premios reales.

**Estado actual y conclusiones:** [`docs/ESTADO.md`](docs/ESTADO.md). Léelo antes de añadir experimentos.

## Instalación

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows (PowerShell)
# source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
pytest tests/
```

Todos los comandos se lanzan desde la raíz del repositorio.

## Pipeline

El orden importa: cada paso lee los CSV que deja el anterior.

| Paso | Comando | Salida principal | Informe |
|---|---|---|---|
| 1. Predictor base walk-forward (2009/10–2025/26) y comparación con mercado | `python src/laliga/evaluar_historico_sp1_sp2.py` | `data/laliga/predicciones_sp1_sp2_walk_forward.csv` | `docs/laliga/evaluacion_modelo_sp1_sp2.md` |
| 2. Modelo de goles Poisson / Dixon-Coles | `python src/laliga/evaluar_poisson_walk_forward.py` | `data/laliga/predicciones_poisson_sp1_sp2_walk_forward.csv` | `docs/laliga/evaluacion_poisson_sp1_sp2_walk_forward.md` |
| 3. Calibración Dixon-Coles | `python src/laliga/evaluar_calibracion_dixon_coles.py` | `data/laliga/evaluacion_calibracion_dixon_coles.csv` | `docs/laliga/calibracion_dixon_coles.md` |
| 4. Experimento xG (Understat, solo Primera 2014/15–2019/20) | `python src/laliga/evaluar_xg_walk_forward.py` y `python src/laliga/diagnosticar_errores_y_xg.py` | `data/laliga/evaluacion_xg_walk_forward.csv` | `docs/laliga/evaluacion_xg_walk_forward.md`, `docs/laliga/diagnostico_errores_y_prueba_xg.md` |
| 5. Ranking Elo actual | `python src/laliga/ranking_elo_actual.py` | `data/laliga/elo_actual_sp1_sp2.csv` | `docs/laliga/elo_actual_sp1_sp2.md` |
| 6. Backtest en 62 tarjetas oficiales con premios (2024/25–2025/26) | `python src/quiniela/backtest_tarjetas_oficiales_premios.py` | `data/quiniela/predicciones_tarjetas_oficiales_walk_forward.csv` | `docs/quiniela/backtest_premios_modelo_2024_2026.md` |
| 7. Comparación con azar y con el favorito del mercado | `python src/quiniela/comparar_baselines_premios.py` | `data/quiniela/baseline_azar_premios_2024_2026.csv` | `docs/quiniela/comparacion_baselines_2024_2026.md` |
| 8. Reducida 5 fijos + 9 dobles en 9 columnas | `python src/quiniela/evaluar_reducida_5fijos_9dobles.py` | `data/quiniela/backtest_5fijos_9dobles_9columnas.csv` | `docs/quiniela/sistema_5fijos_9dobles_9columnas.md` |
| 9. Premios y popularidad de signos (descriptivo) | `python src/quiniela/analizar_premios_historicos.py` | — | `docs/quiniela/premios_historicos_y_senales_2024_2026.md` |

## Estructura

```
src/laliga/modelo_base.py      Núcleo: nombres de equipo, estado Elo+forma/goles/xG, softmax, semanas de Quiniela
src/laliga/evaluar_*.py        Evaluaciones walk-forward del predictor y de los modelos de goles
src/laliga/xg.py               Cruce con xG de Understat
src/quiniela/cartera.py        Selección de simples/dobles/triples y columnas para 13+
src/quiniela/*.py              Backtests sobre tarjetas oficiales y premios
data/laliga/                   CSV de Football-Data SP1/SP2 (entradas) y salidas del pipeline
data/quiniela/                 Tarjetas históricas, premios y salidas de los backtests
docs/                          Informes generados por los scripts + ESTADO.md
tests/                         Tests de humo y de no fuga temporal
```

Reglas del proyecto:

- Las constantes Elo y la construcción de variables viven solo en `modelo_base.py`.
- Las cuotas nunca entran como variables del predictor; solo como referencia de evaluación.
- Cada informe lo genera su script: no se editan a mano.

## Fuentes de datos

- Resultados y cuotas: [Football-Data.co.uk](https://www.football-data.co.uk) (`SP1_*.csv`, `SP2_*.csv`).
- xG por partido: Understat (`understat_xg_per_team_match_2014-2020.csv`).
- Tarjetas históricas: [QuinielaProData](https://github.com/QuinielaProData/quinielapro-data). Premios y porcentajes LAE: archivo de ApuestaQuiniela (ver `data/quiniela/README.md`).

## Módulos heredados

`src/laliga/app.py` (Streamlit + Gemini), `src/laliga/simulador.py` y `src/tenis/` son el código original del repositorio (value bets con XGBoost y Kelly). No forman parte del pipeline de Quiniela ni se han reevaluado. `app.py` necesita `GEMINI_API_KEY` en `.env` (ver `.env.example`; `.env` está ignorado por git).

## Licencia

MIT.
