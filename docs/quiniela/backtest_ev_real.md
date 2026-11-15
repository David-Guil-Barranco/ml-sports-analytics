# Backtest de EV con público real

Resultado bruto de impuestos; Especial y Pleno al 15 excluidos. No se modelan traspasos entre categorías vacías.

## ROI por estrategia y presupuesto

| € | Estrategia | Jornadas | ROI mediano | ROI media recortada | ROI total |
|---:|---|---:|---:|---:|---:|
| 6 | S0 | 168 | -96.255% | -89.081% | -83.804% |
| 6 | S1 | 168 | -100.000% | -90.643% | -74.708% |
| 6 | S2 | 168 | -100.000% | -99.144% | -77.317% |
| 6 | S3 | 168 | -100.000% | -97.487% | -90.137% |
| 6 | S4 | 147 | -100.000% | -98.099% | -74.076% |
| 30 | S0 | 168 | -93.700% | -85.869% | -66.064% |
| 30 | S1 | 168 | -100.000% | -84.688% | -68.820% |
| 30 | S2 | 168 | -100.000% | -98.464% | -60.811% |
| 30 | S3 | 168 | -100.000% | -93.338% | -88.117% |
| 30 | S4 | 133 | -100.000% | -97.685% | -53.366% |

## Diferencias pareadas de premio neto por jornada (bootstrap, 10.000)

| Comparación | Media | IC95% |
|---|---:|---:|
| 6_S2_menos_S1 | -0.16 € | [-1.58, 1.41] € |
| 6_S2_menos_S0 | 0.39 € | [-0.67, 1.76] € |
| 30_S2_menos_S1 | 2.40 € | [-7.96, 14.84] € |
| 30_S2_menos_S0 | 1.58 € | [-9.72, 14.03] € |

## Regla S4

| Presupuesto | Jornadas | ROI | IC95% | Temporadas positivas | ROI sin mejor jornada | Cumple |
|---:|---:|---:|---|---:|---:|---|
| 6 | 147 | -0.7407600271794055 | [-0.931434358349269, -0.49139680753941906] | 0 | -0.8105867151408728 | False |
| 30 | 133 | -0.5336595501162666 | [-0.8979547940616962, -0.05784243228229097] | 1 | -0.6792055488008149 | False |

La conclusión solo se considera positiva si se cumplen conjuntamente los criterios del protocolo en ambos presupuestos.

## Calibración del EV por deciles (selección)

| Presupuesto | Decil | Jornadas | EV/€ medio | Retorno real/€ |
|---:|---:|---:|---:|---:|
| 6 | 1 | 22 | 0.752 | 0.000 |
| 6 | 2 | 21 | 1.004 | 0.000 |
| 6 | 3 | 21 | 1.201 | 0.000 |
| 6 | 4 | 21 | 1.350 | 0.209 |
| 6 | 5 | 21 | 1.491 | 0.000 |
| 6 | 6 | 21 | 1.620 | 0.023 |
| 6 | 7 | 21 | 1.779 | 0.147 |
| 6 | 8 | 21 | 2.082 | 0.000 |
| 6 | 9 | 21 | 2.432 | 34.646 |
| 6 | 10 | 22 | 3.593 | 0.543 |
| 30 | 1 | 22 | 0.693 | 0.020 |
| 30 | 2 | 21 | 0.921 | 2.136 |
| 30 | 3 | 21 | 1.085 | 0.125 |
| 30 | 4 | 21 | 1.217 | 0.170 |
| 30 | 5 | 21 | 1.346 | 0.023 |
| 30 | 6 | 21 | 1.457 | 0.099 |
| 30 | 7 | 21 | 1.600 | 0.005 |
| 30 | 8 | 21 | 1.851 | 0.181 |
| 30 | 9 | 21 | 2.134 | 9.460 |
| 30 | 10 | 22 | 3.138 | 1.166 |
