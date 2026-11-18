# Protocolo: Elo de selecciones para la Quiniela (BORRADOR, pendiente de aprobación de David)

Fecha del borrador: 18/11/2026. No se ha calculado ningún resultado con este protocolo; lo único hecho es descargar los datos y comprobar su cobertura.

## Objetivo
En las jornadas de parón, los partidos de selecciones de la Quiniela (y el Pleno al 15) no tienen modelo: hoy usan el % del público de LAE (`fuente_v4 = publico_LAE`). Se quiere una p(1-X-2) propia para esos partidos, con solo resultados históricos y sin cuotas, igual que v1/v2. No toca v1, v2 ni v4.

## Datos
- `martj42/international_results` (`results.csv`), licencia **CC0**. 50.119 partidos, 30/11/1872-17/11/2026, con torneo, sede y campo neutral. Copia en `data/externos/selecciones/results.csv` (no repetir la descarga salvo para actualizar).
- Solo masculino (el conjunto no incluye femenino; las selecciones femeninas quedan fuera, como hoy).
- Nombres: se usan los del conjunto; el casado con los nombres de la Quiniela («España (M)», «Inglaterra (M)») se hace con una tabla de alias revisada a mano.

## Modelo (a fijar antes de ejecutar)
- Elo con ventaja de local (cero si el campo es neutral), K según el tipo de torneo (amistoso < clasificación/Nations League < fase final), factor por diferencia de goles. Reutiliza el código de `src/champions/elo.py` donde sirva.
- Conversión rating -> p(1,X,2): modelo ordinal (probit/logit ordenado) con umbral de empate, ajustado solo con partidos anteriores.
- Hiperparámetros (K por torneo, ventaja local, umbral de empate, regresión a la media entre ventanas) elegidos en la selección; rejilla pequeña declarada de antemano.

## Validación
- Walk-forward: cada partido se predice con datos estrictamente anteriores a su fecha.
- **Selección:** 2010-2019. **Confirmación ciega:** 2021-2026 (sin 2020, por la pandemia), ejecutada **una sola vez**.
- Métrica: log loss (y Brier) con bootstrap por año; el acierto solo se informa.
- Referencias: (a) frecuencias históricas 1-X-2 en selecciones; (b) Elo sin ajustes (K fijo). Si hay histórico válido de % del público para partidos de selecciones de la Quiniela (`historico_selae_estadisticas.csv`, solo `valida == True`), se compara también con él en esa muestra pequeña, sin concluir con ella.
- **Criterio de éxito:** Δ log loss medio < 0 frente a la mejor referencia, IC95 % por año que excluya 0 y mejora en al menos 4 de los 5 años de la confirmación. Si no se cumple, no se usa y se documenta como resultado negativo.

## Integración (solo si cumple el criterio)
- `predecir_jornada`: partidos de selecciones masculinas con `fuente_v4 = elo_selecciones` en vez de `publico_LAE`; el % del público sigue guardándose.
- Registro prospectivo propio y paralelo (como v4), con congelación y huella; no toca las cadenas de v1/v2/v4.
- Dentro del `Pleno al 15` solo si el modelo de goles lo permite sin forzar; si no, queda fuera.

## Riesgos y limitaciones
- Pocos partidos por selección y año; las selecciones pequeñas tienen ratings ruidosos.
- Los amistosos tienen alineaciones cambiantes (el Elo no lo ve); por eso el K de amistosos es menor.
- Los partidos de la Quiniela son una muestra pequeña y sesgada hacia selecciones grandes; la validación general (todas las selecciones) puede sobreestimar la mejora en ese subconjunto. Se informa también el resultado solo para las 60 selecciones con más partidos.
- Un cambio del criterio tras ver la confirmación invalida el protocolo.
