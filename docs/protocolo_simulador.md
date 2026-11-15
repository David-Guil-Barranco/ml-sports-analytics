# Protocolo del simulador de temporadas (APROBADO por David el 15/11/2026 con las respuestas de la sección 8)

Fecha: 15/11/2026. Estado: aprobado; a 15/11/2026 no se ha escrito ni ejecutado código del simulador. Se fija antes de mirar ningún resultado de validación. Una vez aprobado se congela con su huella SHA-256, como el protocolo v4.

## 1. Qué se quiere

Probabilidad de cada equipo de acabar en cada puesto de Primera (20) y Segunda (22) a partir de la clasificación actual y de los partidos pendientes, con 10.000 simulaciones Monte Carlo. Salidas: Excel, gráficos y `outputs/simulacion_temporada.json` con el contrato de `AGENTS.md` (zonas: SP1 título 1-1, Europa 1-7, descenso 18-20; SP2 ascenso 1-2, playoff 3-6, descenso 19-22).

## 2. Datos (todo sale de la BD local)

- Clasificación y resultados jugados: tabla `partidos` (Football-Data). Es la fuente de verdad de lo ya jugado.
- Partidos pendientes: vista `partidos_pendientes` (calendario de openfootball y TheSportsDB, filtrado contra `partidos`).
- Si un partido pendiente tiene cuota Football-Data/`fixtures.csv`, su p es la de v4_M2 (la oficial). Si no, p de v2 (respaldo). La fuente de cada p queda guardada en el JSON del simulador.

## 3. Modelo de cada partido

1. p(1, X, 2) del partido pendiente, como arriba. **No se actualizan durante la simulación**: cada partido pendiente tiene su p fija (no hay efecto «un equipo se hunde o se lanza» dentro de una misma simulación). Es una simplificación a documentar.
2. Goles: para pasar de p(1X2) a un marcador (necesario para la diferencia de goles y los desempates) se busca el par de tasas (λ local, λ visitante) de un Poisson con corrección Dixon-Coles (rho congelado de `rho_dc_v2.json`) que reproduce p(1X2) del partido; se muestrea el marcador de esa distribución.
3. Cada simulación completa los partidos pendientes, suma los puntos y aplica los desempates.

## 4. Desempates (LaLiga)

Empate a puntos: 1.º enfrentamiento directo (puntos y, luego, diferencia de goles entre los empatados), 2.º diferencia de goles general, 3.º goles a favor generales. Para tres o más equipos empatados se aplica la mini-liga entre ellos. Segunda: misma regla. Estos criterios se contrastan con las clasificaciones finales reales 2009/10-2025/26 de la BD (la reproducción debe ser exacta; cualquier temporada donde no coincida se lista, no se oculta). Los desempates por fair play o por criterios posteriores no se modelan: se rompe el empate al azar y se cuenta cuántas veces ocurre.

## 5. Playoff de ascenso de Segunda

Puestos 1-2 ascienden directamente. Puestos 3-6: playoff a eliminatoria única en casa del mejor clasificado (3.º-6.º, 4.º-5.º; final entre los ganadores). Cada partido se simula con la p de v2/mercado ajustada por localía (no hay cuota); el ascendido del playoff se suma a `p_ascenso`. En el JSON el campo `posiciones` sigue siendo la clasificación de liga; el playoff se reporta aparte (`p_ascenso_playoff`) en el Excel, no cambia el contrato. Reglas exactas del playoff vigente: **a verificar con la fuente oficial antes de implementar** (no asumir).

## 6. Validación de la calibración (retrospectiva)

- Temporadas 2012/13-2025/26 (14 por división). Puntos de corte: tras las jornadas 10, 19 y 28 de cada temporada.
- En cada corte: el simulador se ejecuta solo con información anterior al corte (resultados hasta ese día y p de los pendientes calculadas con los parámetros y el Elo existentes en ese momento; ningún dato posterior). Esto exige un generador de p «a una fecha de corte» con v2 (Elo v2 + Poisson/DC de `predecir_v2`) y, cuando haya cuota pre-partido, v4 con parámetros M2 ajustados solo con temporadas anteriores. Sin cuotas con fecha de captura fiable, el backtest se hace **solo con v2** y se declara; v4 se usará en producción con las limitaciones ya documentadas.
- Métricas (en este orden de importancia): (1) Brier de las probabilidades de título, de zona europea, de descenso (SP1) y de ascenso directo/playoff/descenso (SP2) frente a lo ocurrido; (2) log loss de la posición final exacta (RPS por equipo como alternativa); (3) tabla de fiabilidad por tramos de probabilidad con IC por bootstrap por temporada.
- Referencias a batir o igualar (sin entrenar nada con ellas): (a) «Elo sin simulación»: ordenar por puntos actuales + puntos esperados con p constantes (media sin ruido); (b) clasificación actual proyectada linealmente (puntos por partido jugado × partidos totales). El simulador se declara útil si supera a ambas en Brier de forma agregada (IC95 % por temporada del Δ excluye 0 o, como mínimo, no peor en ≥ 10/14 temporadas); si no las supera, se publica igualmente con ese aviso en el JSON.
- **Sin ajustar nada mirando el resultado**: la lista de configuraciones (sección 3, 4, 5) es única. No hay búsqueda de hiperparámetros. Cualquier cambio posterior se documenta como desviación.

## 7. Entregables

`src/simulador/` con `python -m simulador --liga SP1 --sims 10000`; escribe `outputs/simulacion_temporada.json` y un Excel; informe generado (`docs/simulador/validacion_simulador.md`) con todas las cifras salidas de código; tests (desempates con casos conocidos, suma de probabilidades 1 ± 0,02, reproducibilidad con semilla, coherencia con el contrato del dashboard); semilla fija y huella de los datos de entrada guardadas en el JSON.

## 8. Respuestas de David (15/11/2026)

1. Playoff de Segunda: formato confirmado (3.º-6.º, semifinales y final; 3.º y 4.º en casa de la ida/partido según reglas vigentes: se verifica en la fuente oficial y se documenta).
2. Cortes de validación (jornadas 10, 19 y 28): David no los entendía; son tres «fotos» de cada temporada pasada (inicio, mitad y recta final) en las que se simula lo que quedaba y se compara con cómo acabó la liga. Se mantienen por defecto; si pide otros, es un cambio previo a ejecutar.
3. **Modelo de partido: el mejor que haya, el que usa cuotas (v4_M2) más nuestras correcciones.** Matiz realista: las cuotas solo existen para los partidos cercanos (la próxima jornada), no para los de dentro de meses. Por tanto, tanto en producción como en el backtest: p de v4_M2 para los partidos con cuota y p de v2 para el resto. En el backtest, solo se consideran con cuota los partidos de la jornada inmediata siguiente al corte (con las cuotas de Football-Data, con la limitación conocida de que no tienen hora de captura). Sin cuota, v2.
4. **Champions con eliminatorias: sí, también**, como segunda fase del proyecto (simulador de la Champions: fase de liga de 36 equipos, play-offs y eliminatorias). Necesita calendario 2026/27 (fuente pendiente: Wikipedia o football-data.org con clave) y fuerza de los clubes extranjeros (solo hay Champions en la BD; ClubElo dio HTTP 502). Se aborda después de que el simulador de ligas esté validado. No bloquea la primera entrega.
5. Entregable de esta primera versión: **Excel con alguna gráfica y funcionalidades útiles** (sin PNG compartibles de momento) + JSON del dashboard.
