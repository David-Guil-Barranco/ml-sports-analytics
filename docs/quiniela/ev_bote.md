# Sensibilidad del EV (modelo de reparto pari-mutuel)

Jornada 21 (26-27), modelo v2, % de LAE de esa jornada, presupuesto 6 € (8 columnas). Salida del modelo bajo sus supuestos, **no un backtest** (ver `docs/quiniela/ev_pari_mutuel.md`). El partido 15 de esta jornada no está en el modelo: se usa un Pleno al 15 HIPOTÉTICO (goles Poisson 1,5-1,1) con público igual al modelo, es decir sin ventaja en el Pleno.

EV/€ = valor esperado de los premios dividido por el coste. 1,00 = equilibrio; 0,55 sería el retorno medio de la Quiniela.

| Apuestas | Bote Especial | Máx. prob. EV/€ | Máx. EV EV/€ | Máx. EV: aporte categorías 10-14 | Máx. EV: aporte Especial |
|---:|---:|---:|---:|---:|---:|
| 3 M | 0 M€ | 0.20 | 0.80 | 0.78 | 0.02 |
| 3 M | 2 M€ | 0.30 | 1.15 | 0.66 | 0.50 |
| 3 M | 5 M€ | 0.45 | 2.01 | 0.49 | 1.52 |
| 3 M | 8 M€ | 0.60 | 2.90 | 0.49 | 2.40 |
| 4 M | 0 M€ | 0.20 | 0.86 | 0.83 | 0.03 |
| 4 M | 2 M€ | 0.27 | 1.16 | 0.75 | 0.41 |
| 4 M | 5 M€ | 0.39 | 1.84 | 0.54 | 1.30 |
| 4 M | 8 M€ | 0.50 | 2.55 | 0.49 | 2.06 |
| 5 M | 0 M€ | 0.20 | 0.90 | 0.87 | 0.03 |
| 5 M | 2 M€ | 0.26 | 1.18 | 0.82 | 0.36 |
| 5 M | 5 M€ | 0.35 | 1.70 | 0.77 | 0.93 |
| 5 M | 8 M€ | 0.44 | 2.38 | 0.59 | 1.79 |

Lectura: estas cifras son el EV que calcula el modelo para columnas ELEGIDAS por tener p/q alto, y están sobreestimadas. En el backtest de 62 tarjetas (`docs/quiniela/backtest_ev.md`) el modelo predecía para las carteras de máximo EV un retorno de 1,13 (10 €), 0,97 (100 €) y 0,64 (1000 €) por euro, y el retorno real fue 0,28, 0,34 y 0,19 (con la ventaja de elegir entre miles de columnas sobre un p ruidoso: 'maldición del ganador'; y público estimado, no real). La parte de la Categoría Especial crece con el bote, pero exige acertar los 14 signos y el Pleno al 15 (probabilidad ~1e-6 por columna): es varianza enorme y sensible a que el público no sea independiente. Conclusión: no hay evidencia de EV positivo; si lo hubiera sería solo con botes grandes, y con una ventaja de p sobre q que hoy no se ha podido validar.
