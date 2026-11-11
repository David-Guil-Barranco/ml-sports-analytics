# Cuotas 1-X-2 de LaLiga para entrenamiento

## Fuente localizada y descarga

La fuente principal es [Football-Data.co.uk, sección España](https://www.football-data.co.uk/spainm.php), cuya página señalaba actualización el 9 de octubre de 2026. El archivo descargado es `SP1_26-27_football-data.csv`; incluye resultados, cuotas de Bet365 y otras casas, promedio de mercado y columnas de cierre.

Las cuotas añadidas al listado de las jornadas 1–7 son:

- `B365H`, `B365D`, `B365A`: cuotas 1-X-2 de Bet365.
- `AvgH`, `AvgD`, `AvgA`: promedio de cuotas del mercado.
- `B365CH`, `B365CD`, `B365CA`: cuotas Bet365 al cierre.

Los 69 partidos del archivo de jornadas encontraron pareja en la fuente; las cuotas Bet365 están completas y los marcadores coinciden. La jornada 6 tiene nueve partidos disputados porque Levante–Athletic está aplazado.

## Dataset listo para el modelo

`data/laliga/dataset_entrenamiento_1x2.csv` combina los históricos locales 2021/22–2025/26 con las primeras siete jornadas de 2026/27. Contiene 1.969 partidos con cuotas Bet365 1-X-2 disponibles. La etiqueta de resultado es `Target_1X2` (`H=1`, `D=0`, `A=2`).

Para reproducir los archivos enriquecido y consolidado:

```bash
python src/laliga/integrar_cuotas_1x2.py
python src/laliga/preparar_dataset_1x2.py
```

## Nota de evaluación

Las cuotas son útiles como referencia de mercado y como variable de entrada, pero un modelo que recibe las mismas cuotas con las que se compara tiene una comparación circular. Para investigar si aporta ventaja, hay que separar las cuotas de las características del modelo, evaluar probabilidades 1-X-2 en partidos futuros mediante cortes temporales y comparar Brier/log-loss y rendimiento contra cuotas de cierre. Las siete jornadas actuales son demasiado pocas para entrenar y validar por sí solas.
