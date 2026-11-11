# Diagnóstico condicional de la X

Análisis descriptivo de probabilidades 1-X-2 ya generadas en walk-forward. No se reentrena el modelo, no se ajusta ningún umbral y no se elige una estrategia con estos resultados.

Se analizan 13,472 partidos con pronósticos previos al partido en Primera y Segunda. La primera temporada disponible se excluye porque no hay temporadas previas para producir una evaluación walk-forward válida. Los intervalos del porcentaje real de empates usan bootstrap de bloques viernes–jueves (1.200 réplicas).

**Cautela sobre el test:** las temporadas 2021/22–2025/26 ya aparecieron en backtests e informes anteriores; están incluidas para describir los patrones, pero no son un test independiente para seleccionar una nueva regla. Las próximas jornadas aún no evaluadas son la comprobación prospectiva más limpia.

## Calidad global de P(X), separada por división

PR-AUC se compara con la tasa base de empates de la división; Brier y log loss evalúan la probabilidad, mientras que la tasa modal indica con qué frecuencia X gana al argmax 1-X-2.

| División | Periodo | Modelo | N | X real | media P(X) | Error medio | PR-AUC | Brier X | Log loss X | X modal | Precisión X modal | Recall X modal |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SP1 | 21/22–25/26 (holdout ya examinado) | Elo + forma/goles | 1,900 | 26.16% | 25.13% | -1.03% | 0.301 | 0.1906 | 0.5676 | 0.05% | 0.00% | 0.00% |
| SP1 | 21/22–25/26 (holdout ya examinado) | Dixon-Coles | 1,900 | 26.16% | 25.52% | -0.64% | 0.320 | 0.1901 | 0.5666 | 0.00% | — | 0.00% |
| SP1 | 21/22–25/26 (holdout ya examinado) | Detector X | 1,900 | 26.16% | 25.93% | -0.23% | 0.308 | 0.1898 | 0.5654 | 0.68% | 46.15% | 1.21% |
| SP1 | hasta 20/21 (histórico) | Elo + forma/goles | 4,180 | 24.52% | 23.21% | -1.31% | 0.291 | 0.1820 | 0.5476 | 0.05% | 50.00% | 0.10% |
| SP1 | hasta 20/21 (histórico) | Dixon-Coles | 4,180 | 24.52% | 25.02% | +0.50% | 0.275 | 0.1822 | 0.5476 | 0.41% | 29.41% | 0.49% |
| SP1 | hasta 20/21 (histórico) | Detector X | 4,180 | 24.52% | 23.98% | -0.54% | 0.282 | 0.1823 | 0.5479 | 0.84% | 25.71% | 0.88% |
| SP2 | 21/22–25/26 (holdout ya examinado) | Elo + forma/goles | 2,310 | 29.22% | 29.59% | +0.37% | 0.316 | 0.2066 | 0.6035 | 3.33% | 38.96% | 4.44% |
| SP2 | 21/22–25/26 (holdout ya examinado) | Dixon-Coles | 2,310 | 29.22% | 29.90% | +0.68% | 0.295 | 0.2070 | 0.6044 | 0.35% | 37.50% | 0.44% |
| SP2 | 21/22–25/26 (holdout ya examinado) | Detector X | 2,310 | 29.22% | 30.45% | +1.22% | 0.310 | 0.2067 | 0.6037 | 4.24% | 30.61% | 4.44% |
| SP2 | hasta 20/21 (histórico) | Elo + forma/goles | 5,082 | 29.22% | 29.65% | +0.42% | 0.297 | 0.2069 | 0.6038 | 5.23% | 28.20% | 5.05% |
| SP2 | hasta 20/21 (histórico) | Dixon-Coles | 5,082 | 29.22% | 27.94% | -1.28% | 0.306 | 0.2067 | 0.6039 | 0.24% | 16.67% | 0.13% |
| SP2 | hasta 20/21 (histórico) | Detector X | 5,082 | 29.22% | 29.47% | +0.25% | 0.303 | 0.2066 | 0.6034 | 4.64% | 29.24% | 4.65% |

## Empates por condiciones del partido (modelo Elo + forma/goles)

La precisión modal de X se muestra como comparación descriptiva dentro de cada tramo; no significa que convenga cambiar a X en ese tramo. Los intervalos cuantifican la incertidumbre del porcentaje de empates observados, remuestreando semanas completas.

| División | Periodo | Agrupación | Tramo | N | X real (IC95% por semana) | media P(X) | X real − P(X) | Acierto argmax | Acierto si siempre X | Ganancia esperada doble X vs 1+2 | Ganancia observada doble X vs 1+2 |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SP1 | hasta 20/21 (histórico) | P(X) modelo actual | 20–25% | 1,264 | 25.16% (22.76%–27.42%) | 22.75% | +2.40% | 52.69% | 25.16% | +0.19% | +3.01% |
| SP1 | hasta 20/21 (histórico) | P(X) modelo actual | 25–30% | 1,571 | 28.01% (25.88%–30.22%) | 27.32% | +0.69% | 43.28% | 28.01% | -0.66% | -0.70% |
| SP1 | hasta 20/21 (histórico) | P(X) modelo actual | 30–35% | 327 | 31.50% (26.51%–36.76%) | 31.14% | +0.36% | 41.59% | 31.50% | +0.93% | +4.59% |
| SP1 | hasta 20/21 (histórico) | P(X) modelo actual | <15% | 423 | 10.64% (8.11%–13.69%) | 10.64% | +0.00% | 84.16% | 10.64% | +0.20% | +5.44% |
| SP1 | hasta 20/21 (histórico) | P(X) modelo actual | 15–20% | 594 | 20.03% (16.96%–23.43%) | 17.89% | +2.15% | 65.66% | 20.03% | +1.27% | +5.72% |
| SP1 | hasta 20/21 (histórico) | P(X) modelo actual | 35–40% | 1 | 0.00% (—) | 35.46% | -35.46% | 0.00% | 0.00% | +16.62% | -100.00% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X) modelo actual | 25–30% | 938 | 28.68% (25.83%–31.64%) | 27.52% | +1.16% | 43.28% | 28.68% | -0.14% | +0.64% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X) modelo actual | 20–25% | 503 | 25.84% (21.71%–29.68%) | 22.92% | +2.92% | 57.06% | 25.84% | +2.20% | +8.75% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X) modelo actual | 30–35% | 191 | 30.89% (23.53%–38.42%) | 30.91% | -0.02% | 41.36% | 30.89% | +0.04% | +3.14% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X) modelo actual | 15–20% | 204 | 15.69% (10.96%–20.85%) | 17.90% | -2.22% | 74.51% | 15.69% | +4.33% | +5.88% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X) modelo actual | <15% | 64 | 10.94% (4.69%–18.75%) | 13.15% | -2.21% | 78.12% | 10.94% | +4.73% | +0.00% |
| SP1 | hasta 20/21 (histórico) | Goles esperados λ local+visitante | 2.2–2.6 | 1,800 | 28.28% (26.18%–30.63%) | 25.32% | +2.96% | 45.89% | 28.28% | +0.29% | +2.44% |
| SP1 | hasta 20/21 (histórico) | Goles esperados λ local+visitante | ≤2.2 | 510 | 27.45% (23.48%–31.50%) | 25.82% | +1.63% | 46.27% | 27.45% | +1.10% | +1.18% |
| SP1 | hasta 20/21 (histórico) | Goles esperados λ local+visitante | 2.6–3.0 | 1,056 | 23.67% (21.30%–26.06%) | 22.98% | +0.69% | 56.16% | 23.67% | -0.22% | +3.50% |
| SP1 | hasta 20/21 (histórico) | Goles esperados λ local+visitante | >3.0 | 814 | 15.48% (13.03%–17.99%) | 17.21% | -1.73% | 70.39% | 15.48% | -0.59% | +1.35% |
| SP1 | 21/22–25/26 (holdout ya examinado) | Goles esperados λ local+visitante | 2.2–2.6 | 936 | 26.50% (23.75%–29.43%) | 25.91% | +0.59% | 49.47% | 26.50% | +1.12% | +2.46% |
| SP1 | 21/22–25/26 (holdout ya examinado) | Goles esperados λ local+visitante | 2.6–3.0 | 362 | 25.97% (21.88%–30.11%) | 24.86% | +1.11% | 52.76% | 25.97% | +0.46% | +4.70% |
| SP1 | 21/22–25/26 (holdout ya examinado) | Goles esperados λ local+visitante | ≤2.2 | 359 | 32.87% (28.34%–37.50%) | 27.34% | +5.53% | 39.28% | 32.87% | +0.96% | +5.01% |
| SP1 | 21/22–25/26 (holdout ya examinado) | Goles esperados λ local+visitante | >3.0 | 243 | 15.23% (10.92%–19.20%) | 19.25% | -4.03% | 73.66% | 15.23% | +2.50% | +4.12% |
| SP1 | hasta 20/21 (histórico) | Diferencia Elo absoluta (puntos) | 100–175 | 930 | 21.18% (18.31%–23.90%) | 19.06% | +2.13% | 64.09% | 21.18% | +1.93% | +6.45% |
| SP1 | hasta 20/21 (histórico) | Diferencia Elo absoluta (puntos) | 50–100 | 1,362 | 26.06% (23.73%–28.35%) | 24.11% | +1.96% | 50.51% | 26.06% | +0.61% | +2.64% |
| SP1 | hasta 20/21 (histórico) | Diferencia Elo absoluta (puntos) | <25 | 752 | 29.79% (26.66%–32.98%) | 28.81% | +0.97% | 40.16% | 29.79% | -2.11% | -0.27% |
| SP1 | hasta 20/21 (histórico) | Diferencia Elo absoluta (puntos) | 25–50 | 775 | 27.35% (24.38%–30.53%) | 27.00% | +0.36% | 43.35% | 27.35% | -1.38% | -1.94% |
| SP1 | hasta 20/21 (histórico) | Diferencia Elo absoluta (puntos) | ≥175 | 361 | 10.25% (7.24%–13.37%) | 10.74% | -0.49% | 84.76% | 10.25% | +1.08% | +5.26% |
| SP1 | 21/22–25/26 (holdout ya examinado) | Diferencia Elo absoluta (puntos) | 50–100 | 626 | 25.40% (21.55%–28.90%) | 25.89% | -0.49% | 51.28% | 25.40% | +1.65% | +2.08% |
| SP1 | 21/22–25/26 (holdout ya examinado) | Diferencia Elo absoluta (puntos) | 100–175 | 433 | 23.79% (19.27%–28.51%) | 21.63% | +2.16% | 60.51% | 23.79% | +3.90% | +8.08% |
| SP1 | 21/22–25/26 (holdout ya examinado) | Diferencia Elo absoluta (puntos) | <25 | 348 | 31.03% (25.76%–36.18%) | 29.31% | +1.73% | 36.21% | 31.03% | -2.71% | -1.72% |
| SP1 | 21/22–25/26 (holdout ya examinado) | Diferencia Elo absoluta (puntos) | 25–50 | 342 | 30.99% (26.17%–36.09%) | 28.09% | +2.90% | 42.69% | 30.99% | -1.17% | +4.68% |
| SP1 | 21/22–25/26 (holdout ya examinado) | Diferencia Elo absoluta (puntos) | ≥175 | 151 | 13.91% (9.03%–19.21%) | 15.65% | -1.74% | 78.81% | 13.91% | +5.24% | +6.62% |
| SP1 | hasta 20/21 (histórico) | P(signo 1)-P(signo 2) absoluto | ≥35 pp | 1,536 | 18.88% (16.88%–20.91%) | 17.36% | +1.52% | 67.64% | 18.88% | +2.03% | +5.40% |
| SP1 | hasta 20/21 (histórico) | P(signo 1)-P(signo 2) absoluto | 10–20 pp | 782 | 28.26% (25.35%–31.27%) | 27.35% | +0.91% | 41.05% | 28.26% | -1.38% | -2.43% |
| SP1 | hasta 20/21 (histórico) | P(signo 1)-P(signo 2) absoluto | 5–10 pp | 335 | 31.34% (26.37%–36.25%) | 28.62% | +2.72% | 39.70% | 31.34% | -3.30% | +2.39% |
| SP1 | hasta 20/21 (histórico) | P(signo 1)-P(signo 2) absoluto | 20–35 pp | 1,188 | 25.67% (23.51%–28.15%) | 24.93% | +0.74% | 50.67% | 25.67% | +1.09% | +2.02% |
| SP1 | hasta 20/21 (histórico) | P(signo 1)-P(signo 2) absoluto | <5 pp | 339 | 30.68% (25.76%–35.88%) | 28.79% | +1.89% | 39.23% | 30.68% | -5.52% | +0.59% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(signo 1)-P(signo 2) absoluto | 20–35 pp | 551 | 27.22% (23.19%–31.02%) | 25.65% | +1.57% | 49.18% | 27.22% | +2.15% | +3.63% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(signo 1)-P(signo 2) absoluto | 10–20 pp | 401 | 30.42% (26.02%–34.74%) | 28.07% | +2.35% | 43.39% | 30.42% | -0.28% | +4.24% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(signo 1)-P(signo 2) absoluto | <5 pp | 187 | 28.88% (22.40%–35.72%) | 29.38% | -0.50% | 33.16% | 28.88% | -4.65% | -9.09% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(signo 1)-P(signo 2) absoluto | 5–10 pp | 198 | 30.81% (24.53%–37.04%) | 29.04% | +1.77% | 42.93% | 30.81% | -2.57% | +4.55% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(signo 1)-P(signo 2) absoluto | ≥35 pp | 563 | 19.54% (16.41%–22.85%) | 19.73% | -0.20% | 67.85% | 19.54% | +4.39% | +6.93% |
| SP1 | hasta 20/21 (histórico) | P(signo principal no-X)-P(X) | ≥15 pp | 3,269 | 22.51% (21.07%–23.91%) | 21.52% | +1.00% | 57.39% | 22.51% | +0.73% | +2.42% |
| SP1 | hasta 20/21 (histórico) | P(signo principal no-X)-P(X) | 5–8 pp | 192 | 28.65% (22.87%–34.98%) | 30.43% | -1.78% | 41.67% | 28.65% | -2.04% | -1.04% |
| SP1 | hasta 20/21 (histórico) | P(signo principal no-X)-P(X) | 8–15 pp | 639 | 32.24% (28.72%–35.57%) | 28.62% | +3.62% | 37.72% | 32.24% | -2.44% | +2.19% |
| SP1 | hasta 20/21 (histórico) | P(signo principal no-X)-P(X) | 3–5 pp | 64 | 34.38% (21.87%–47.69%) | 31.58% | +2.79% | 39.06% | 34.38% | -1.13% | +7.81% |
| SP1 | hasta 20/21 (histórico) | P(signo principal no-X)-P(X) | 0–3 pp | 14 | 35.71% (13.33%–61.54%) | 32.73% | +2.99% | 35.71% | 35.71% | +0.25% | +7.14% |
| SP1 | hasta 20/21 (histórico) | P(signo principal no-X)-P(X) | X modal | 2 | 50.00% (0.00%–100.00%) | 34.55% | +15.45% | 50.00% | 50.00% | +2.80% | +50.00% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(signo principal no-X)-P(X) | ≥15 pp | 1,352 | 24.41% (22.24%–26.60%) | 23.40% | +1.00% | 56.14% | 24.41% | +2.43% | +4.96% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(signo principal no-X)-P(X) | 3–5 pp | 42 | 23.81% (12.49%–35.90%) | 31.35% | -7.54% | 40.48% | 23.81% | -1.73% | -11.90% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(signo principal no-X)-P(X) | 8–15 pp | 391 | 29.16% (24.80%–33.66%) | 28.86% | +0.29% | 40.15% | 29.16% | -2.01% | -1.53% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(signo principal no-X)-P(X) | 5–8 pp | 108 | 37.96% (28.44%–46.94%) | 30.26% | +7.71% | 34.26% | 37.96% | -2.43% | +10.19% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(signo principal no-X)-P(X) | 0–3 pp | 6 | 33.33% (0.00%–80.00%) | 32.54% | +0.80% | 66.67% | 33.33% | +0.12% | +33.33% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(signo principal no-X)-P(X) | X modal | 1 | 0.00% (—) | 34.18% | -34.18% | 0.00% | 0.00% | +2.42% | -100.00% |
| SP1 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | 0 a 3 pp | 1,406 | 23.54% (21.10%–25.88%) | 22.22% | +1.32% | 56.76% | 23.54% | +1.49% | +3.84% |
| SP1 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | −3 a 0 pp | 960 | 25.62% (23.07%–28.35%) | 23.31% | +2.32% | 53.12% | 25.62% | -1.36% | +4.38% |
| SP1 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | 5 a 10 pp | 323 | 22.29% (17.96%–27.33%) | 23.58% | -1.29% | 57.59% | 22.29% | +6.25% | +2.17% |
| SP1 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | ≤−10 pp | 75 | 33.33% (22.97%–44.00%) | 21.85% | +11.48% | 32.00% | 33.33% | -12.78% | -1.33% |
| SP1 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | −5 a −3 pp | 372 | 27.69% (23.53%–32.17%) | 25.12% | +2.57% | 45.97% | 27.69% | -3.90% | +1.34% |
| SP1 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | 3 a 5 pp | 662 | 23.87% (20.89%–27.06%) | 22.93% | +0.94% | 53.93% | 23.87% | +3.84% | +1.66% |
| SP1 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | −10 a −5 pp | 379 | 23.75% (19.63%–27.61%) | 25.18% | -1.44% | 47.76% | 23.75% | -6.89% | -4.75% |
| SP1 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | >10 pp | 3 | 0.00% (0.00%–0.00%) | 29.00% | -29.00% | 33.33% | 0.00% | +12.72% | -66.67% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | 3 a 5 pp | 414 | 22.95% (18.61%–27.40%) | 23.10% | -0.15% | 59.42% | 22.95% | +4.04% | +5.31% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | 0 a 3 pp | 544 | 27.39% (23.56%–31.22%) | 26.02% | +1.37% | 49.45% | 27.39% | +1.57% | +4.23% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | −3 a 0 pp | 374 | 30.21% (25.77%–34.90%) | 27.46% | +2.75% | 43.05% | 30.21% | -1.35% | +3.48% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | −5 a −3 pp | 141 | 32.62% (25.00%–40.31%) | 27.52% | +5.11% | 40.43% | 32.62% | -3.92% | +5.67% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | 5 a 10 pp | 285 | 21.05% (17.02%–25.39%) | 21.25% | -0.20% | 65.96% | 21.05% | +5.94% | +8.07% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | −10 a −5 pp | 131 | 22.14% (15.22%–28.91%) | 27.05% | -4.91% | 37.40% | 22.14% | -6.63% | -18.32% |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | ≤−10 pp | 11 | 45.45% (18.18%–81.82%) | 24.69% | +20.76% | 36.36% | 45.45% | -11.27% | +27.27% |
| SP2 | hasta 20/21 (histórico) | P(X) modelo actual | ≥40% | 11 | 27.27% (0.00%–60.00%) | 40.77% | -13.50% | 9.09% | 27.27% | +17.45% | -9.09% |
| SP2 | hasta 20/21 (histórico) | P(X) modelo actual | 30–35% | 2,230 | 30.58% (28.58%–32.49%) | 32.26% | -1.68% | 42.65% | 30.58% | +5.42% | +4.22% |
| SP2 | hasta 20/21 (histórico) | P(X) modelo actual | 35–40% | 340 | 28.24% (23.12%–33.73%) | 36.23% | -7.99% | 34.41% | 28.24% | +8.69% | -3.24% |
| SP2 | hasta 20/21 (histórico) | P(X) modelo actual | 25–30% | 1,834 | 30.26% (28.29%–32.24%) | 27.89% | +2.37% | 46.35% | 30.26% | +5.06% | +6.87% |
| SP2 | hasta 20/21 (histórico) | P(X) modelo actual | 20–25% | 558 | 24.19% (20.34%–27.95%) | 23.03% | +1.16% | 53.76% | 24.19% | +4.99% | +2.15% |
| SP2 | hasta 20/21 (histórico) | P(X) modelo actual | 15–20% | 98 | 14.29% (7.78%–20.79%) | 18.44% | -4.16% | 67.35% | 14.29% | +4.63% | -4.08% |
| SP2 | hasta 20/21 (histórico) | P(X) modelo actual | <15% | 11 | 0.00% (0.00%–0.00%) | 13.18% | -13.18% | 72.73% | 0.00% | +4.02% | -27.27% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X) modelo actual | 30–35% | 1,127 | 29.19% (26.60%–31.99%) | 32.05% | -2.86% | 41.97% | 29.19% | +4.41% | -0.35% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X) modelo actual | 35–40% | 57 | 35.09% (22.22%–47.62%) | 35.80% | -0.72% | 40.35% | 35.09% | +6.46% | +8.77% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X) modelo actual | 25–30% | 887 | 30.44% (27.29%–33.44%) | 27.95% | +2.49% | 47.35% | 30.44% | +5.81% | +8.23% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X) modelo actual | 20–25% | 211 | 23.22% (17.59%–28.92%) | 23.09% | +0.14% | 58.77% | 23.22% | +7.47% | +5.21% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X) modelo actual | 15–20% | 28 | 25.00% (10.71%–40.63%) | 18.78% | +6.22% | 64.29% | 25.00% | +8.10% | +14.29% |
| SP2 | hasta 20/21 (histórico) | Goles esperados λ local+visitante | 2.6–3.0 | 1,058 | 27.32% (24.57%–29.93%) | 28.94% | -1.62% | 47.07% | 27.32% | +4.95% | +1.98% |
| SP2 | hasta 20/21 (histórico) | Goles esperados λ local+visitante | ≤2.2 | 1,272 | 31.13% (28.74%–33.66%) | 30.19% | +0.94% | 41.82% | 31.13% | +6.06% | +5.82% |
| SP2 | hasta 20/21 (histórico) | Goles esperados λ local+visitante | 2.2–2.6 | 2,573 | 29.34% (27.60%–31.05%) | 29.76% | -0.42% | 45.98% | 29.34% | +5.50% | +5.05% |
| SP2 | hasta 20/21 (histórico) | Goles esperados λ local+visitante | >3.0 | 179 | 25.14% (18.86%–31.89%) | 28.28% | -3.14% | 44.69% | 25.14% | +4.00% | -6.70% |
| SP2 | 21/22–25/26 (holdout ya examinado) | Goles esperados λ local+visitante | ≤2.2 | 1,497 | 30.19% (27.91%–32.89%) | 29.84% | +0.35% | 45.02% | 30.19% | +5.29% | +5.21% |
| SP2 | 21/22–25/26 (holdout ya examinado) | Goles esperados λ local+visitante | 2.2–2.6 | 789 | 27.88% (25.21%–30.69%) | 29.13% | -1.24% | 46.51% | 27.88% | +5.36% | +1.52% |
| SP2 | 21/22–25/26 (holdout ya examinado) | Goles esperados λ local+visitante | >3.0 | 1 | 0.00% (—) | 31.85% | -31.85% | 100.00% | 0.00% | +1.76% | +0.00% |
| SP2 | 21/22–25/26 (holdout ya examinado) | Goles esperados λ local+visitante | 2.6–3.0 | 23 | 13.04% (0.00%–26.92%) | 28.84% | -15.79% | 69.57% | 13.04% | +6.08% | -4.35% |
| SP2 | hasta 20/21 (histórico) | Diferencia Elo absoluta (puntos) | <25 | 1,047 | 29.32% (26.83%–32.06%) | 33.47% | -4.15% | 37.34% | 29.32% | +4.17% | -0.48% |
| SP2 | hasta 20/21 (histórico) | Diferencia Elo absoluta (puntos) | 25–50 | 1,215 | 32.51% (29.76%–35.24%) | 31.69% | +0.82% | 41.23% | 32.51% | +4.98% | +5.84% |
| SP2 | hasta 20/21 (histórico) | Diferencia Elo absoluta (puntos) | 50–100 | 2,035 | 29.39% (27.45%–31.21%) | 28.78% | +0.60% | 46.93% | 29.39% | +6.03% | +5.70% |
| SP2 | hasta 20/21 (histórico) | Diferencia Elo absoluta (puntos) | 100–175 | 743 | 23.96% (20.84%–27.20%) | 23.96% | -0.01% | 56.12% | 23.96% | +6.56% | +4.04% |
| SP2 | hasta 20/21 (histórico) | Diferencia Elo absoluta (puntos) | ≥175 | 42 | 16.67% (5.76%–30.24%) | 17.55% | -0.89% | 69.05% | 16.67% | +5.99% | +2.38% |
| SP2 | 21/22–25/26 (holdout ya examinado) | Diferencia Elo absoluta (puntos) | 50–100 | 841 | 30.56% (27.78%–33.67%) | 29.11% | +1.45% | 45.78% | 30.56% | +6.54% | +7.02% |
| SP2 | 21/22–25/26 (holdout ya examinado) | Diferencia Elo absoluta (puntos) | 25–50 | 535 | 28.79% (24.71%–32.42%) | 31.28% | -2.50% | 42.06% | 28.79% | +4.05% | +0.00% |
| SP2 | 21/22–25/26 (holdout ya examinado) | Diferencia Elo absoluta (puntos) | <25 | 521 | 31.86% (27.82%–35.77%) | 32.61% | -0.74% | 39.16% | 31.86% | +2.30% | +0.58% |
| SP2 | 21/22–25/26 (holdout ya examinado) | Diferencia Elo absoluta (puntos) | 100–175 | 389 | 23.39% (19.42%–27.56%) | 24.88% | -1.49% | 58.35% | 23.39% | +8.26% | +5.14% |
| SP2 | 21/22–25/26 (holdout ya examinado) | Diferencia Elo absoluta (puntos) | ≥175 | 24 | 29.17% (13.04%–45.83%) | 19.41% | +9.75% | 70.83% | 29.17% | +8.93% | +29.17% |
| SP2 | hasta 20/21 (histórico) | P(signo 1)-P(signo 2) absoluto | 5–10 pp | 544 | 30.70% (26.96%–34.72%) | 33.34% | -2.64% | 38.42% | 30.70% | +3.76% | +1.84% |
| SP2 | hasta 20/21 (histórico) | P(signo 1)-P(signo 2) absoluto | 20–35 pp | 1,776 | 30.01% (27.76%–32.14%) | 28.77% | +1.24% | 45.72% | 30.01% | +6.54% | +5.74% |
| SP2 | hasta 20/21 (histórico) | P(signo 1)-P(signo 2) absoluto | 10–20 pp | 1,415 | 29.61% (27.40%–31.81%) | 31.74% | -2.13% | 44.38% | 29.61% | +5.19% | +3.75% |
| SP2 | hasta 20/21 (histórico) | P(signo 1)-P(signo 2) absoluto | <5 pp | 475 | 32.21% (28.22%–36.54%) | 33.41% | -1.20% | 32.00% | 32.21% | +1.42% | +0.42% |
| SP2 | hasta 20/21 (histórico) | P(signo 1)-P(signo 2) absoluto | ≥35 pp | 872 | 24.43% (21.95%–27.34%) | 23.66% | +0.77% | 56.42% | 24.43% | +7.03% | +5.28% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(signo 1)-P(signo 2) absoluto | 20–35 pp | 765 | 29.41% (26.21%–32.66%) | 28.88% | +0.53% | 46.41% | 29.41% | +6.78% | +5.23% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(signo 1)-P(signo 2) absoluto | 5–10 pp | 282 | 28.72% (23.68%–34.41%) | 32.74% | -4.02% | 43.26% | 28.72% | +2.81% | -0.35% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(signo 1)-P(signo 2) absoluto | <5 pp | 252 | 28.57% (23.14%–33.75%) | 32.70% | -4.13% | 34.92% | 28.57% | +0.36% | -10.32% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(signo 1)-P(signo 2) absoluto | 10–20 pp | 597 | 31.99% (28.20%–35.59%) | 31.43% | +0.56% | 42.38% | 31.99% | +4.72% | +6.37% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(signo 1)-P(signo 2) absoluto | ≥35 pp | 414 | 25.60% (21.39%–30.03%) | 24.19% | +1.41% | 57.97% | 25.60% | +8.21% | +9.18% |
| SP2 | hasta 20/21 (histórico) | P(signo principal no-X)-P(X) | X modal | 266 | 28.20% (22.26%–33.86%) | 36.15% | -7.96% | 28.20% | 28.20% | +6.26% | -3.38% |
| SP2 | hasta 20/21 (histórico) | P(signo principal no-X)-P(X) | ≥15 pp | 2,547 | 28.54% (26.84%–30.33%) | 26.59% | +1.95% | 48.96% | 28.54% | +5.98% | +6.05% |
| SP2 | hasta 20/21 (histórico) | P(signo principal no-X)-P(X) | 0–3 pp | 351 | 31.62% (26.69%–36.71%) | 34.25% | -2.63% | 37.61% | 31.62% | +4.41% | +0.85% |
| SP2 | hasta 20/21 (histórico) | P(signo principal no-X)-P(X) | 8–15 pp | 1,114 | 29.89% (27.29%–32.35%) | 31.25% | -1.36% | 44.34% | 29.89% | +5.26% | +4.13% |
| SP2 | hasta 20/21 (histórico) | P(signo principal no-X)-P(X) | 5–8 pp | 501 | 27.54% (23.49%–31.56%) | 32.70% | -5.16% | 46.91% | 27.54% | +4.58% | +2.00% |
| SP2 | hasta 20/21 (histórico) | P(signo principal no-X)-P(X) | 3–5 pp | 303 | 33.33% (28.52%–38.51%) | 33.31% | +0.02% | 36.30% | 33.33% | +3.95% | +2.97% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(signo principal no-X)-P(X) | ≥15 pp | 1,137 | 28.50% (26.13%–30.80%) | 26.96% | +1.54% | 50.57% | 28.50% | +7.01% | +7.56% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(signo principal no-X)-P(X) | X modal | 77 | 38.96% (28.00%–50.65%) | 35.16% | +3.80% | 38.96% | 38.96% | +4.09% | +5.19% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(signo principal no-X)-P(X) | 8–15 pp | 535 | 29.35% (25.87%–33.22%) | 31.05% | -1.71% | 42.99% | 29.35% | +4.64% | +1.68% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(signo principal no-X)-P(X) | 0–3 pp | 163 | 33.74% (26.62%–40.70%) | 33.74% | -0.00% | 38.04% | 33.74% | +2.92% | +5.52% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(signo principal no-X)-P(X) | 3–5 pp | 147 | 23.13% (16.08%–30.72%) | 32.80% | -9.67% | 34.69% | 23.13% | +2.33% | -19.05% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(signo principal no-X)-P(X) | 5–8 pp | 251 | 29.88% (24.71%–34.69%) | 32.08% | -2.20% | 43.82% | 29.88% | +2.80% | +3.59% |
| SP2 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | >10 pp | 423 | 25.30% (21.53%–29.17%) | 32.34% | -7.04% | 47.28% | 25.30% | +12.06% | +1.18% |
| SP2 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | 5 a 10 pp | 2,519 | 29.38% (27.57%–31.17%) | 29.54% | -0.16% | 46.53% | 29.38% | +7.18% | +5.60% |
| SP2 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | 3 a 5 pp | 1,011 | 29.67% (26.94%–32.61%) | 29.34% | +0.33% | 45.00% | 29.67% | +4.08% | +4.45% |
| SP2 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | −3 a 0 pp | 302 | 33.11% (27.87%–38.49%) | 29.30% | +3.81% | 38.08% | 33.11% | -1.15% | +4.30% |
| SP2 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | 0 a 3 pp | 732 | 28.96% (26.11%–32.08%) | 29.29% | -0.33% | 43.31% | 28.96% | +1.77% | +2.46% |
| SP2 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | −10 a −5 pp | 26 | 26.92% (11.54%–46.15%) | 25.62% | +1.30% | 34.62% | 26.92% | -6.11% | -11.54% |
| SP2 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | −5 a −3 pp | 67 | 25.37% (16.18%–35.71%) | 28.44% | -3.06% | 37.31% | 25.37% | -3.91% | -11.94% |
| SP2 | hasta 20/21 (histórico) | P(X)-P(segundo entre 1 y 2), decisión de doble | ≤−10 pp | 2 | 100.00% (100.00%–100.00%) | 24.10% | +75.90% | 0.00% | 100.00% | -12.01% | +100.00% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | 5 a 10 pp | 1,277 | 30.46% (28.28%–32.62%) | 28.82% | +1.65% | 48.00% | 30.46% | +7.30% | +8.85% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | 3 a 5 pp | 418 | 28.71% (23.92%–33.33%) | 30.66% | -1.96% | 44.02% | 28.71% | +4.06% | +0.00% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | >10 pp | 96 | 21.88% (13.63%–30.19%) | 28.27% | -6.39% | 53.12% | 21.88% | +10.74% | -3.12% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | 0 a 3 pp | 341 | 27.57% (22.65%–32.67%) | 31.14% | -3.57% | 43.11% | 27.57% | +1.70% | -2.35% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | −3 a 0 pp | 139 | 28.78% (22.39%–35.67%) | 30.71% | -1.93% | 35.25% | 28.78% | -1.22% | -7.19% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | −10 a −5 pp | 9 | 33.33% (0.00%–75.00%) | 28.08% | +5.25% | 44.44% | 33.33% | -5.85% | +11.11% |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X)-P(segundo entre 1 y 2), decisión de doble | −5 a −3 pp | 30 | 26.67% (9.67%–48.15%) | 29.34% | -2.67% | 33.33% | 26.67% | -3.88% | -13.33% |

## Qué doble es mejor para cada partido

Si se busca maximizar la probabilidad de acertar ese partido con dos signos, el doble 1+2 cubre `P(1)+P(2)`. El doble que cubre el signo no empate más probable junto con X cubre `P(X)+max(P(1),P(2))`. La diferencia es exactamente `P(X)-min(P(1),P(2))`: se debe incluir X cuando esa diferencia es positiva. Esto no significa que X deba elegirse como signo único.

| División | Periodo | Condición del modelo | Partidos | Ganancia esperada del doble X (pp) | Ganancia observada (pp, IC95% por semana) |
|---|---|---|---:|---:|---:|
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X) > segundo signo 1/2 | 1,243 | +3.40 | +5.47 (1.67–9.24) |
| SP1 | 21/22–25/26 (holdout ya examinado) | P(X) ≤ segundo signo 1/2 | 657 | -3.12 | +0.00 (-6.33–6.07) |
| SP1 | hasta 20/21 (histórico) | P(X) > segundo signo 1/2 | 2,394 | +2.80 | +2.92 (-0.00–5.69) |
| SP1 | hasta 20/21 (histórico) | P(X) ≤ segundo signo 1/2 | 1,786 | -3.54 | +1.57 (-1.56–4.59) |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X) > segundo signo 1/2 | 2,132 | +5.92 | +4.78 (1.67–8.09) |
| SP2 | 21/22–25/26 (holdout ya examinado) | P(X) ≤ segundo signo 1/2 | 178 | -1.90 | -7.30 (-18.97–3.83) |
| SP2 | hasta 20/21 (histórico) | P(X) > segundo signo 1/2 | 4,685 | +6.10 | +4.46 (2.39–6.56) |
| SP2 | hasta 20/21 (histórico) | P(X) ≤ segundo signo 1/2 | 397 | -2.00 | +1.01 (-6.22–8.63) |

## Cómo usar este diagnóstico

1. Buscar descalibración condicional repetida y con muestra suficiente, no escoger el tramo que por casualidad favorece X.
2. Si la calibración condicional es razonable pero PR-AUC apenas supera la tasa base, el límite es la capacidad de ordenar qué partidos acabarán empatados; un umbral de signo único no crea esa señal.
3. La regla de elegir los dos signos con mayor probabilidad ya escoge automáticamente la mejor cobertura para acierto esperado de ese partido. La alternativa que fuerza X cuando queda cerca del segundo signo puede escoger una pareja con menor masa de probabilidad.
4. Como las temporadas recientes se han consultado antes, cualquier umbral o regla que surja de este análisis debe validarse en jornadas futuras, sin reajustarse tras cada resultado.

Tablas completas: `data\laliga\diagnostico_condicional_x.csv`, `data\laliga\diagnostico_condicional_x_tramos.csv` y `data\laliga\diagnostico_condicional_x_dobles.csv`.
