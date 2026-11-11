# Simulación con el modelo propio: Quiniela jornada 12 de 2026/27

## Resultado resumido

Esta simulación usa el modelo Elo + regresión logística multinomial ya implementado en `src/quiniela/backtest_14_signos.py`, no los porcentajes de una página externa. Se ajustó con 15,470 signos de las temporadas anteriores a 2026/27 y se alimentó con los resultados de La Quiniela disponibles antes del 10 de octubre de 2026. Las probabilidades de cada partido alimentan la programación dinámica existente, que elige simples, dobles y triples y completa columnas sencillas hasta el presupuesto.

La combinación real fue `X 2 1 X 1 1 X X 1 1 1 1 2 1`. Ninguna cartera alcanzó 12; el marcador del Pleno al 15 fue 1-0, pero el modelo de 14 signos no genera ni evalúa el Pleno.

| Nº | Partido | P(1) | P(X) | P(2) | Signo más probable | Real |
|---:|---|---:|---:|---:|:---:|:---:|
| 1 | Rayo Vallecano–Athletic Club | 44.0% | 27.6% | 28.4% | **1** | X |
| 2 | Alavés–Atlético de Madrid | 31.5% | 26.0% | 42.5% | **2** | 2 |
| 3 | Barcelona–Getafe | 75.3% | 14.5% | 10.2% | **1** | 1 |
| 4 | Elche–Celta | 41.6% | 27.5% | 31.0% | **1** | X |
| 5 | Real Sociedad–Deportivo | 53.2% | 24.5% | 22.3% | **1** | 1 |
| 6 | Betis–Osasuna | 57.4% | 22.8% | 19.9% | **1** | 1 |
| 7 | Racing Santander–Valencia | 43.2% | 27.6% | 29.2% | **1** | X |
| 8 | Levante–Sevilla | 41.6% | 27.5% | 30.9% | **1** | X |
| 9 | Eldense–Córdoba | 42.1% | 27.5% | 30.4% | **1** | 1 |
| 10 | FC Andorra–Castellón | 46.0% | 27.2% | 26.8% | **1** | 1 |
| 11 | Almería–Leganés | 46.3% | 27.1% | 26.6% | **1** | 1 |
| 12 | Mallorca–Las Palmas | 53.3% | 24.4% | 22.3% | **1** | 1 |
| 13 | Burgos–Granada | 51.3% | 25.2% | 23.5% | **1** | 2 |
| 14 | Real Oviedo–Eibar | 42.9% | 27.6% | 29.5% | **1** | 1 |

## Sistemas y evaluación real

| Presupuesto | Columnas | Coste | Dobles | Triples | Cobertura estimada de 14 | Máximo real | Columnas con el máximo | Distribución de aciertos (aciertos: columnas) |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 10 € | 13 | 9.75 € | 2 | 1 | 0.027% | 10 | 2 | 10: 2; 9: 6; 8: 5 |
| 100 € | 133 | 99.75 € | 7 | 0 | 0.154% | 10 | 3 | 10: 3; 9: 16; 8: 50; 7: 48; 6: 16 |
| 1000 € | 1333 | 999.75 € | 4 | 4 | 0.887% | 11 | 5 | 11: 5; 10: 49; 9: 173; 8: 366; 7: 420; 6: 256; 5: 64 |

Marcas múltiples que habría dispuesto el modelo:
- **10 €:** 2:21; 4:12; 8:12X.
- **100 €:** 1:12; 2:21; 4:12; 7:12; 8:12; 9:12; 14:12.
- **1000 €:** 1:12X; 2:21; 4:12; 7:12X; 8:12; 9:12X; 10:1X; 14:12X.

El escrutinio pagó 3,91 € por 11 aciertos, 23,25 € por 12, 254,13 € por 13 y 17.500,75 € por 14; 10 aciertos no tuvieron premio. Ninguna cartera logró 13 o 14. Con 1.000 €, hubo 0 columnas de 12 y 5 de 11: cobro bruto de 19.55 €. Por tanto, los saldos fueron −9,75 €, −99,75 € y −980.20 € respectivamente.

## Lectura y límites

- **Advertencia de alcance:** esta reconstrucción heredada se entrenó con tarjetas históricas cuya competición es `UNKNOWN`; no es el modelo limitado a Primera/Segunda y sus recomendaciones no deben interpretarse como boleto español validado. La evaluación SP1/SP2 más reciente está en `evaluacion_modelo_sp1_sp2.md`; no hay tarjetas completas verificadas para recalcular aquí una cartera española.
- Ahora sí son probabilidades del modelo propio. A diferencia de la simulación anterior, no se usan cuotas ni pronósticos de terceros como entrada.
- El modelo existente fue entrenado y validado en tarjetas históricas, pero es deliberadamente sencillo: solo diferencia Elo local/visitante y su valor absoluto. No tiene forma, alineaciones, lesiones, clima, competición, cuotas ni goles esperados; todos los clubes/categorías comparten los parámetros de la regresión.
- Para actualizar ratings se usaron los resultados disponibles antes de la tarjeta: la jornada quinielística 1 (incluye varios equipos de Segunda) y los partidos de Primera ya disputados que hay en `data/laliga/SP1_26-27_football-data.csv`, excluyendo los ya actualizados por la jornada quinielística 1 para no duplicarlos. El repositorio no contiene resultados locales de Segunda 2026/27 jornadas 2–7; esos ratings se quedan con la información histórica más la jornada 1.
- La cobertura de 14 supone independencia entre partidos y es la probabilidad estimada por los signos que cubre el sistema. No es probabilidad de rentabilidad ni garantía de premio.
- Es una reconstrucción retrospectiva de una jornada ya disputada; no debe tratarse como una recomendación jugable. El resultado fue malo también con este modelo, y una jornada no valida ni invalida su rendimiento a largo plazo.

Archivos generados:
- Probabilidades: `data/quiniela/simulacion_jornada_12_modelo_propio_probabilidades.csv`
- Configuración por presupuesto: `data/quiniela/simulacion_jornada_12_modelo_propio_presupuestos.csv`
- Signos cubiertos en cada múltiple: `data/quiniela/simulacion_jornada_12_modelo_propio_marcas.csv`
- Todas las columnas y aciertos: `data/quiniela/simulacion_jornada_12_modelo_propio_columnas.csv`
