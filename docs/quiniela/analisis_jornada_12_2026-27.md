# Revisión retrospectiva: Quiniela jornada 12, 2026/27

## Resultado del boleto

Signos de los primeros 14 partidos: `X 2 1 X 1 1 X X 1 1 1 1 2 1`.
Pleno al 15: Real Madrid 1–0 Villarreal. El Rayo–Athletic se suspendió con 0–0 y ese empate se mantuvo como resultado quinielístico.

## Comparación con la cartera simulada

Se compara cada columna simple (0,75 €) del archivo de simulación con los 14 signos reales. No se cuenta el Pleno al 15, ya que la cartera solo modeló los primeros 14 signos.

| Presupuesto | Columnas | Coste | Máximo de aciertos | Distribución de columnas | Cobro en 14 signos | Neto |
|---:|---:|---:|---:|---|---:|---:|
| 10 € | 13 | 9,75 € | 9 | 5 con 9; 8 con 8 | 0 € | −9,75 € |
| 100 € | 133 | 99,75 € | 10 | 16 con 10; 51 con 9; 50 con 8; 16 con 7 | 0 € (10 aciertos no cobró) | −99,75 € |
| 1.000 € | 1.333 | 999,75 € | 11 | 8 con 11; 85 con 10; 274 con 9; 450 con 8; 388 con 7; 128 con 6 | 31,28 € (8 × 3,91 €) | −968,47 € |

El escrutinio publicó 17.500,75 € por 14, 254,13 € por 13, 23,25 € por 12, 3,91 € por 11 y cero por 10. No obtuvimos columnas de 12 o más; solo el sistema de 1.000 € alcanzó la categoría de 11. El Pleno 2–0 que habíamos añadido como referencia tampoco coincidió con el 1–0 final.

## Qué salió mal

- **La predicción de esta jornada no fue una predicción independiente del modelo del proyecto.** Usamos porcentajes de una página externa basados principalmente en cuotas y los pasamos por el selector de dobles/triples. Por tanto, no se debe atribuir este resultado al XGBoost/Elo del proyecto ni considerarlo una prueba limpia de su rendimiento.
- El empate era el resultado real en cuatro partidos muy igualados: Rayo–Athletic (28 % según la entrada), Elche–Celta (29 %), Racing–Valencia (27 %) y Levante–Sevilla (28 %). Los dobles del sistema de 10 € dejaron fuera el empate en Rayo y Elche; con 100 €, también lo dejaron fuera en Racing y Levante; con 1.000 €, triples cubrieron Elche, pero los dobles siguieron dejando fuera el empate en Rayo, Racing y Levante.
- Los porcentajes colocaban el empate entre 27–29 % en esos cuatro partidos, así que cada empate individual era un resultado plausible, aunque no el más probable. Cuatro empates en cuatro partidos no eran el escenario central conjunto y muestran el riesgo de basar los dobles en ordenar probabilidades y elegir los dos primeros signos.
- La tarjeta tuvo partidos con muchos goles, pero la Quiniela puntúa signos, no marcadores exactos en las primeras 14 casillas. El error no es “no prever los goles”; fue no cubrir bastantes empates y que varios signos sencillos también quedaron fuera de combinaciones completas.
- El pleno al 15 fue un marcador de referencia externo, no calculado ni calibrado por el sistema. Acabó 1–0 y se había mencionado 2–0.

## Diagnóstico y próximos cambios

1. No presentar un boleto de una fuente externa como salida del modelo propio. Separar en los informes el pronóstico del modelo, el consenso de cuotas y el boleto optimizado.
2. Para cada partido, enseñar probabilidades y el coste/probabilidad condicional de cada doble o triple. El algoritmo actual maximiza la masa conjunta cubierta con independencia entre partidos; no busca cobertura de sorpresas ni maximiza el premio esperado.
3. Añadir una comparación con una cartera basada directamente en cuotas normalizadas y otra con el top-2 por partido, usando idéntico presupuesto y resultados, antes de cambiar la estrategia.
4. Corregir el tratamiento operativo de partidos suspendidos: esta jornada el primer partido terminó contando como X aunque no se completara; esa regla debe quedar modelada en la fuente oficial.
5. Volver a evaluar en walk-forward con los resultados y premios reales por jornada, incluido el coste por columna de cada temporada, antes de sacar conclusiones de rentabilidad.

Los resultados y premios se cotejaron con el [registro de resultados y escrutinio de la jornada 12](https://www.quinielafutbol.info/resultados/jornada-quiniela-domingo-11-de-octubre-de-2026.html) y el [resultado oficial de SELAE](https://www.loteriasyapuestas.es/es/resultados?drawId=708301004).
