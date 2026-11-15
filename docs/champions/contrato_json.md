# Contrato de `outputs/simulacion_champions.json`

Contrato propio del simulador de la Champions (no es el de las ligas, `outputs/simulacion_temporada.json`). Lo escribe `python -m champions`
(`src/champions/salida.py`, que lo documenta también en su docstring y lo comprueba con `validar_documento` antes de escribir).
Probabilidades como fracciones 0-1 y números JSON finitos (sin NaN).

| Campo | Tipo | Notas |
|---|---|---|
| `schema_version` | entero | siempre `1` |
| `generado` | texto ISO 8601 | |
| `temporada` | texto | `"2026/27"` |
| `modelo` | texto | Elo europeo propio + Poisson/Dixon-Coles |
| `n_simulaciones`, `semilla`, `huella_entradas` | entero, entero, texto | la huella resume partidos de Wikipedia, Elo y ajuste de p(1X2) |
| `fase_liga` | objeto | `jornadas_jugadas`, `jornadas_totales` (8), `partidos_jugados`, `partidos_pendientes`, `ultimo_resultado` |
| `validacion` | objeto | `estado` (`validado`, `no validado` o `no ejecutada`), `aviso_potencia` (siempre `true`), `texto`, `equipos_temporada` |
| `avisos`, `supuestos` | lista de textos | incluye la incertidumbre de los clubes sin liga y la procedencia de los datos |
| `fuentes` | lista de objetos | `nombre`, `licencia`, `url`; la primera es Wikipedia (CC BY-SA 4.0) |
| `empates_residuales` | objeto | simulaciones con algún empate que los cinco criterios no resuelven (total, entre 8.º y 9.º, entre 24.º y 25.º) |
| `rondas` | lista de textos | claves de ronda |
| `suma_por_ronda` | objeto | suma de las 36 probabilidades por ronda (top8 = 8, octavos = 16, campeon = 1...) |
| `equipos[36]` | lista de objetos | ordenada por puesto medio final |

Cada equipo: `clave`, `equipo` (nombre completo con tildes), `equipo_wikipedia`, `pais`, `bote`, `espanol`, `elo`, `sin_liga`, `incertidumbre` (`mayor` si
no tiene liga en Football-Data), `partidos_europeos`, `puntos_actuales`, `partidos_jugados`, `puesto_actual`, `puntos_esperados`, `puesto_medio`,
`posiciones` (36 valores; `posiciones[0]` = acabar 1.º; suman 1), `p_top8`, `p_playoff`, `p_eliminado_liga`, `p_eliminado_playoff`, `p_octavos`,
`p_cuartos`, `p_semifinales`, `p_final`, `p_campeon`.

Atribución: calendario, resultados y lista de equipos proceden de Wikipedia (CC BY-SA 4.0); la atribución va en `fuentes` y en la hoja Ayuda del Excel.
