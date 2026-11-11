# Evaluación preliminar de la quiniela simulada: 17–19 de octubre de 2026

## Alcance y correspondencia del boleto

La simulación guardada en `docs/laliga/quiniela_jornada_2026-10-17.md` incluía 15 partidos de Primera y Segunda. Para puntuarla como una quiniela hipotética, sigo la interpretación indicada por David: 14 signos ordinarios —los ocho encuentros de Primera salvo Getafe–Rayo más los seis encuentros de Segunda— y Getafe–Rayo como Pleno al 15. Los cuatro partidos femeninos de la tarjeta oficial se consideran sustituidos por los encuentros de Segunda de nuestra lista.

La simulación original, sin embargo, trató los 15 encuentros como signos 1-X-2. Por eso sus columnas no codifican una predicción exacta de goles para el Pleno al 15. La tabla de aciertos de abajo elimina la posición de Getafe–Rayo y evalúa únicamente los otros 14 signos. El modelo de marcador daba 1-0 como marcador modal para Getafe–Rayo, pero esa salida no estaba integrada en las columnas múltiples.

## Resultados de los 14 signos ordinarios

| # | Partido | Real |
|---:|---|:---:|
| 1 | Espanyol–Atlético | 2 |
| 2 | Villarreal–Elche | X |
| 3 | Betis–Barcelona | 2 |
| 4 | Valencia–Athletic Club | X |
| 5 | Osasuna–Racing Santander | 1 |
| 6 | Celta–Alavés | 1 |
| 7 | Málaga–Real Sociedad | 2 |
| 8 | Real Madrid–Sevilla | 1 |
| 9 | Eibar–Mallorca | X |
| 10 | Sporting–Albacete | 1 |
| 11 | Las Palmas–Castellón | 2 |
| 12 | Ceuta–Real Oviedo | 2 |
| 13 | Granada–Cádiz | 1 |
| 14 | Valladolid–Eldense | 2 |

Combinación real: **2-X-2-X-1-1-2-1-X-1-2-2-1-2**.

## Pronóstico simple de cada modelo

| Modelo | Signos más probables acertados |
|---|---:|
| Elo + forma/goles | 7/14 |
| Poisson independiente | 9/14 |
| Dixon–Coles | 9/14 |
| Detector de empates | 7/14 |

Poisson y Dixon–Coles dieron los mismos signos modales en estos 14 partidos. Es un resultado de una única jornada; no demuestra que esos modelos sean mejores en general.

## Resultado de las columnas por presupuesto

La siguiente tabla cuenta aciertos en los 14 signos ordinarios para cada una de las columnas guardadas. No cuenta Getafe–Rayo como signo ordinario ni evalúa todavía el Pleno al 15.

| Modelo | Presupuesto | Columnas | Máximo de aciertos (columnas) | Columnas con 10+ |
|---|---:|---:|---:|---:|
| Elo + forma/goles | 10 € | 13 | 8 (2) | 0 |
| Elo + forma/goles | 100 € | 133 | 10 (8) | 8 |
| Elo + forma/goles | 1.000 € | 1.333 | 11 (6) | 60 |
| Poisson independiente | 10 € | 13 | 10 (1) | 1 |
| Poisson independiente | 100 € | 133 | 11 (2) | 14 |
| Poisson independiente | 1.000 € | 1.333 | 11 (2) | 24 |
| Dixon–Coles | 10 € | 13 | 10 (1) | 1 |
| Dixon–Coles | 100 € | 133 | 11 (2) | 14 |
| Dixon–Coles | 1.000 € | 1.333 | 11 (2) | 26 |
| Detector de empates | 10 € | 13 | 8 (2) | 0 |
| Detector de empates | 100 € | 133 | 9 (8) | 0 |
| Detector de empates | 1.000 € | 1.333 | 11 (6) | 60 |

Ninguna columna de ningún sistema llegó a 12, 13 o 14 aciertos en esos 14 signos. Los importes de presupuesto corresponden al coste previsto por el simulador (0,75 € por columna; 9,75 €, 99,75 € y 999,75 € efectivamente modelados).

## Pleno al 15 y premios

Getafe–Rayo Vallecano es el Pleno al 15 de la Jornada 14 oficial y está programado para el lunes 19 a las 21:00. A la hora de esta evaluación todavía no se había disputado, así que no se puede cerrar el resultado ni el escrutinio oficial. El marcador modal disponible para ese encuentro era 1-0, pero las columnas de la simulación no asignaban goles exactos al Pleno.

Aunque se reemplacen hipotéticamente los partidos femeninos por nuestros partidos de Segunda, el reparto de premios oficial publicado para la tarjeta real no sería el reparto exacto de esa tarjeta contrafactual. Los premios de las categorías dependen de la recaudación y del número de acertantes; al cambiar los partidos y sus resultados, cambiaría el número de ganadores. Cuando termine el Pleno se podrá usar el escrutinio real como referencia, no como retorno exacto de la tarjeta hipotética.

## Análisis de los signos fallados

El 7/14 corresponde a Elo + forma/goles y al detector de empates. Poisson y Dixon–Coles acertaron 9/14. En esta muestra hubo cinco victorias locales, seis visitantes y tres empates: un pronóstico ingenuo de “siempre visitante” habría acertado 6/14. Por tanto, 7/14 apenas supera ese baseline de esta jornada; 9/14 es mejor, pero 14 partidos siguen siendo muy pocos para demostrar superioridad.

Los cuatro errores compartidos por los cuatro modelos fueron:

| Partido y resultado | Qué daban los modelos | Lectura |
|---|---|---|
| Villarreal–Elche, 0-0 | Todos escogían 1; P(X) entre 20,6% y 22,1% | Empate poco probable pero no remoto. El 0-0 convirtió el 59–64% local asignado por todos en un fallo. |
| Valencia–Athletic, 0-0 | Todos escogían 1; P(X) entre 26,6% y 30,0% | El empate tenía una probabilidad apreciable y terminó siendo resultado real. |
| Eibar–Mallorca, 1-1 | Todos escogían 1; P(X) entre 24,7% y 29,6% | Caso equilibrado: Poisson/DC daban aproximadamente 45% al local y 29–30% al empate. |
| Valladolid–Eldense, 2-3 | Todos escogían 1; P(2) entre 18,2% y 27,0% | El error más severo: Poisson/DC daban 58% al local y solo 18–19% al visitante. |

Otros partidos explican la diferencia entre modelos:

- **Osasuna–Racing, 2-0:** Elo y el detector elegían al visitante por un margen mínimo (36,9% vs. 36,2% para Elo); Poisson/DC elegían al local con cerca del 48% y acertaron. No fue un fallo de mucha confianza para Elo.
- **Málaga–Real Sociedad, 2-5:** Elo/detector escogían Málaga (43–45% local), pero Poisson/DC veían un partido casi igualado y daban una ligera ventaja visitante (36%). Poisson/DC acertaron; es un desacuerdo serio entre especificaciones del modelo.
- **Las Palmas–Castellón, 0-3:** Elo/detector escogían Castellón por poco (35%) y acertaron. Poisson/DC estimaban cerca de 48% local y 26% visitante, y fallaron con claridad.
- **Ceuta–Oviedo, 1-2:** Elo/detector escogían Ceuta (42%); Poisson/DC escogían Oviedo (39%) y acertaron. Ceuta era un equipo con muy pocos datos de Segunda disponibles para esta temporada, así que esa estimación era especialmente incierta.

En los tres empates fallados por todos, la probabilidad media de X de los modelos estaba aproximadamente entre 25% y 26%, frente a tres empates en los 14 encuentros (21,4%). En esta jornada no se ve una subestimación global del empate; el problema fue ordenar los partidos concretos y escoger el signo principal. Cubrir X en partidos con distribución cerrada habría ayudado, aunque aumenta el coste y no elimina los fallos visitantes.

La cartera de 1.000 € tampoco cubrió todo lo incierto. Por ejemplo, las propuestas de Poisson/DC cubrían con doble/triple algunos empates (Valencia, Eibar) y los visitantes de Málaga y Ceuta, pero dejaban fuera el empate de Villarreal, la victoria visitante de Castellón y la de Eldense. Eso muestra que el selector puede priorizar unas incertidumbres y dejar otras fuera; no que las probabilidades de una quiniela permitan asegurar 13 aciertos.

### Diagnóstico

1. **El 7/14 no es el resultado de todos los modelos.** Poisson y Dixon–Coles hicieron 9/14, mientras Elo y detector hicieron 7/14.
2. **Hubo cuatro fallos comunes**, tres empates y un visitante. Los otros fallos dependen de qué modelo se usó.
3. **El problema más serio es la confianza mal ordenada en algunos partidos**, sobre todo Valladolid–Eldense y Las Palmas–Castellón para Poisson/DC. No se corrige aumentando X de forma indiscriminada.
4. **Esta fue una prueba pequeña, no concluyente**, y la estructura múltiple original seguía tratando Getafe–Rayo como signo 1-X-2. Aún no es un backtest válido del boleto oficial 14 + Pleno al 15 ni de su retorno.

## Fuentes y corte temporal

- [Resultados oficiales de LaLiga EA Sports, jornada 9](https://www.laliga.com/laliga-easports/resultados/2026-27/jornada-9).
- [Resultados de Segunda, jornada 10](https://as.com/resultados/futbol/segunda/jornada/).
- [Resultados de La Quiniela en SELAE](https://www.loteriasyapuestas.es/es/resultados?drawId=708701002), donde Getafe–Rayo figuraba todavía pendiente.

Corte de esta evaluación: 19 de octubre de 2026, antes del Getafe–Rayo de las 21:00 (hora peninsular). La entrada oficial de premios se debe actualizar tras el partido.
