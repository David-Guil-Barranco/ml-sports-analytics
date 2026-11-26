# Predicciones guardadas de Primera y Segunda 2026/27

Una copia semanal (`AAAA-Snn.json`, semana ISO) de la simulación de las ligas, para comprobarla al terminar la
temporada. La escribe la tarea diaria de GitHub (`python -m simulador.instantaneas`) en la primera ejecución de martes
en adelante y no se sobrescribe nunca. La de la semana 48 se creó a mano el 26/11/2026.

Cada archivo contiene `simulacion` (probabilidad de cada puesto y puntos esperados por equipo) y `meta` (modelo usado
en los partidos pendientes y último resultado). No guarda la probabilidad partido a partido.

## Qué se medirá (fijado el 26/11/2026)

- Brier de las zonas (Primera: título, Europa, descenso; Segunda: ascenso, playoff, descenso) de cada copia frente a
  la clasificación final, y error absoluto medio de los puntos esperados. Referencia: reparto uniforme por zona.
- Se presenta por semana, para ver cómo mejora con la temporada avanzada. Las copias de una misma temporada no son
  independientes: con una sola temporada no permiten concluir gran cosa.
