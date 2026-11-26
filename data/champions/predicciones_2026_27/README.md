# Predicciones guardadas de la Champions 2026/27

Para comprobarlas al terminar la fase de liga (jornada 8: 27/01/2027).

- `jornada_N.json`: nuestras predicciones con los datos disponibles tras la jornada N. Lo escribe la tarea diaria de
  GitHub (`python -m champions.instantaneas`) y no se sobrescribe nunca. La de la jornada 5 se creó a mano el
  26/11/2026.
- `externas/jornada_4_retrospectiva.csv`: tabla de terceros (captura «Matchday 4», fuente desconocida, transcrita a
  mano) junto a nuestro modelo. **Nuestra parte es retrospectiva**: se calculó el 26/11/2026, ya jugada la jornada 5,
  con el corte al 24/11. La columna `top16` es acabar entre los 16 primeros (interpretación nuestra).
- `externas/jornada_5_top10.csv`: segunda captura, solo 10 equipos y sin cabeceras ni fuente. Que sea de la jornada 5
  y el significado de las columnas son inferencias.

## Qué se medirá (fijado el 26/11/2026, antes de la jornada 6)

1. **Partidos:** log loss y Brier 1X2 de los partidos de la jornada N+1 con la instantánea de la jornada N (5→6, 6→7,
   7→8), frente a las frecuencias 1/X/2 de la fase principal de la Champions en temporadas anteriores. Si se consiguen
   cuotas, también frente al mercado.
2. **Clasificación final:** Brier de top 8, top 16 (en la liga) y top 24 de cada instantánea, y error absoluto medio de
   puntos y diferencia de goles esperados. Referencia: reparto uniforme (8/36, 16/36, 24/36).
3. **Tabla por puntos** (`por_puntos` de cada instantánea, 1.000.000 de fases de liga): Brier de P(top 24 | puntos) y
   P(top 8 | puntos) de cada equipo, evaluada en los puntos con los que acabe de verdad, y probabilidad dada a los
   puntos reales del 24.º y del 8.º.
4. **Frente a terceros:** las mismas medidas en los equipos y columnas que tenga cada tabla externa. La comparación de la
   jornada 4 se presenta aparte por ser retrospectiva por nuestra parte.

Es una sola edición y 36 equipos muy dependientes entre sí: las diferencias pequeñas no permitirán concluir nada.
