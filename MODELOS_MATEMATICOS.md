# Modelos matemáticos

> [!NOTE]
> Este documento explica **las matemáticas** de cada modelo del proyecto, con las mismas constantes que usa el código. Cada sección indica el archivo donde vive la fórmula. Para el *qué* y el *para qué* de cada pieza, ver [`GUIA_COMPLETA.md`](docs/guias/GUIA_COMPLETA.md); para ejecutar cosas, [`GUIA_DE_USO.md`](docs/guias/GUIA_DE_USO.md).

**Los cuatro modelos de partido.** El código y los archivos de datos los llaman por su número; la documentación añade un nombre que dice qué son.

| Código | Nombre | Qué es | Estado |
|---|---|---|---|
| v1 | **Elo clásico** | Elo + forma reciente + regresión softmax | Archivado: v2 lo mejora en 17/17 temporadas |
| v2 | **Elo + XGBoost + goles** | Tres modelos de solo resultados combinados | Oficial cuando no hay cuota |
| v3 | **Variables extra** | 33 intentos de mejorar v2 | Descartado: ninguno cumplió el criterio |
| v4 | **Mercado calibrado** | Cuota sin margen + corrección de sus sesgos | Oficial cuando hay cuota |

Las fórmulas se escriben en LaTeX y GitHub las muestra renderizadas. Los números usan coma decimal en el texto y punto dentro de las fórmulas. Las citas siguen el estilo APA (7.ª edición): (autor, año) en el texto y la referencia completa, con DOI cuando existe, en la [sección 15](#15-referencias). Las fuentes de datos se citan en la [sección 16](#16-fuentes-de-datos).

## Índice

1. [El problema y la notación](#1-el-problema-y-la-notación)
2. [Cómo se mide un modelo](#2-cómo-se-mide-un-modelo)
3. [El mercado como referencia](#3-el-mercado-como-referencia)
4. [v1, Elo clásico (archivado)](#4-v1-elo-clásico-archivado)
5. [Poisson y Dixon-Coles: modelo de goles](#5-poisson-y-dixon-coles-modelo-de-goles)
6. [v2, Elo + XGBoost + goles (oficial sin cuotas)](#6-v2-elo--xgboost--goles-oficial-sin-cuotas)
7. [v4, Mercado calibrado (oficial con cuotas)](#7-v4-mercado-calibrado-oficial-con-cuotas)
8. [La Quiniela: de probabilidades a boletos](#8-la-quiniela-de-probabilidades-a-boletos)
9. [Valor esperado pari-mutuel](#9-valor-esperado-pari-mutuel)
10. [Simulador de temporadas (Monte Carlo)](#10-simulador-de-temporadas-monte-carlo)
11. [Champions: Elo europeo con anclas entre ligas](#11-champions-elo-europeo-con-anclas-entre-ligas)
12. [Elo de selecciones y logit ordenado](#12-elo-de-selecciones-y-logit-ordenado)
13. [Integridad: huellas y cadena de hashes](#13-integridad-huellas-y-cadena-de-hashes)
14. [Resumen de constantes](#14-resumen-de-constantes)
15. [Referencias](#15-referencias)
16. [Fuentes de datos](#16-fuentes-de-datos)

---

## 1. El problema y la notación

Para cada partido entre un local $`H`$ y un visitante $`A`$ se quiere un vector de probabilidades

```math
\mathbf{p} = (p_1,\ p_X,\ p_2), \qquad p_1 + p_X + p_2 = 1,
```

donde $`1`$ = gana el local, $`X`$ = empate y $`2`$ = gana el visitante. El resultado observado es $`y \in \{1, X, 2\}`$, que en el código se codifica como $`0, 1, 2`$ (`CLASS = {"H": 0, "D": 1, "A": 2}`).

| Símbolo | Significado |
|---|---|
| $`R_T`$ | rating Elo del equipo $`T`$ antes del partido |
| $`d`$ | diferencia de Elo efectiva: $`R_H + \text{HFA} - R_A`$ |
| $`g_H, g_A`$ | goles del local y del visitante |
| $`\lambda_H, \lambda_A`$ | tasas de goles esperadas (Poisson) |
| $`\sigma(z)`$ | función logística $`1/(1+e^{-z})`$ |
| $`\mathrm{softmax}(\mathbf z)_k`$ | $`e^{z_k} / \sum_j e^{z_j}`$ |
| $`s`$ | índice de temporada (0 = 2008/09) |

**Regla de oro (sin fuga temporal).** Toda predicción usa solo información anterior al partido. Los partidos con la misma fecha y hora se predicen *todos* antes de actualizar ningún estado, y en la Quiniela el estado se congela el viernes 00:00 de la semana (`add_week_card_dates` en `src/laliga/modelo_base.py`).

---

## 2. Cómo se mide un modelo

### 2.1 Log loss (métrica principal)

```math
\mathrm{LL} = -\frac{1}{N}\sum_{i=1}^{N} \log p_{i,\,y_i}
```

Es la sorpresa media ante lo que pasó (*logarithmic score*; Good, 1952). Un modelo que diera siempre $`(1/3, 1/3, 1/3)`$ tendría $`\log 3 \approx 1{,}0986`$. Penaliza muchísimo dar probabilidad casi nula a lo que acaba ocurriendo, que es justo lo que importa al cubrir signos en una quiniela. Es una regla de puntuación *estrictamente propia*: su valor esperado solo se minimiza declarando las probabilidades que de verdad se creen, de modo que no se puede mejorar exagerando o suavizando (Gneiting y Raftery, 2007). **Todas las decisiones del proyecto se toman por log loss**, no por acierto.

### 2.2 Brier multiclase

```math
\mathrm{BS} = \frac{1}{N}\sum_{i=1}^{N}\sum_{k\in\{1,X,2\}} \left(p_{i,k} - \mathbb{1}[y_i = k]\right)^2 \in [0, 2]
```

Propuesta por Brier (1950). También es estrictamente propia. Se usa como métrica secundaria y, en el simulador, para eventos binarios (acabar en una zona), donde se reduce a $`(p - y)^2`$.

**¿Y el RPS?** En la literatura de fútbol se ha defendido el *Ranked Probability Score*, que trata 1-X-2 como una escala ordenada y premia quedarse "cerca" (Constantinou y Fenton, 2012). Wheatcroft (2021) mostró con simulaciones que el log loss (llamado allí *ignorance score*) distingue mejor entre predictores buenos y malos, y que la sensibilidad a la distancia no es una ventaja. El proyecto sigue a Wheatcroft: log loss como métrica principal.

### 2.3 Acierto

Proporción de partidos en que el signo de mayor probabilidad coincide con el resultado. Se informa, pero **no decide**: con un 27 % de empates que casi nunca son el signo más probable, el acierto es una métrica gruesa e inestable.

### 2.4 Validación walk-forward

```mermaid
flowchart LR
    A["2008/09<br/>solo calentamiento"] --> B["ajusto con ≤ 2008/09<br/>predigo 2009/10"]
    B --> C["ajusto con ≤ 2009/10<br/>predigo 2010/11"]
    C --> D["…"]
    D --> E["ajusto con ≤ 2024/25<br/>predigo 2025/26"]
```

Cada temporada se predice con modelos ajustados **solo** con temporadas anteriores: es una evaluación fuera de muestra con *origen móvil* (Tashman, 2000). Los estados dinámicos (Elo, forma) sí avanzan partido a partido dentro de la temporada.

### 2.5 Bootstrap por temporada

Para comparar dos modelos $`M`$ y $`B`$ se calcula la diferencia de log loss por temporada, $`\Delta_s = \mathrm{LL}_s(M) - \mathrm{LL}_s(B)`$, y su media ponderada por el número de partidos $`n_s`$:

```math
\bar\Delta = \frac{\sum_s n_s\,\Delta_s}{\sum_s n_s}.
```

El intervalo de confianza del 95 % sale de remuestrear **temporadas** con reemplazo 5.000 veces y tomar los percentiles 2,5 y 97,5 (`boot_diff` en `src/laliga/v2/evaluar_v2.py`). Es un bootstrap por bloques (Efron, 1979; Efron y Tibshirani, 1993). Remuestrear temporadas y no partidos respeta que los partidos de una misma temporada no son independientes (mismos equipos, mismo nivel de la liga).

### 2.6 Protocolo de selección y confirmación ciega

Los modelos nuevos (v3, v4, Elo europeo, selecciones) siguen un protocolo escrito **antes** de mirar resultados:

1. **Selección** en un periodo antiguo (p. ej. 2009/10–2020/21): se prueban candidatos y se elige uno.
2. **Confirmación ciega** en un periodo reservado (p. ej. 2021/22–2025/26), ejecutada **una sola vez** (un archivo `.lock` lo impide repetir).
3. Criterio fijado de antemano: $`\bar\Delta < 0`$, IC95 % que excluye el 0 y mejora en al menos 4 de 5 temporadas.

Así se evita ajustar el modelo mirando el periodo con el que luego se presume. Es la lógica del prerregistro: separar la generación de hipótesis de su contraste (Nosek et al., 2018).

---

## 3. El mercado como referencia

Las casas publican cuotas decimales $`o_1, o_X, o_2`$. Sus inversas suman más de 1 (el margen de la casa, *overround*). El proyecto quita el margen de forma proporcional:

```math
\pi_k = \frac{1/o_k}{\sum_{j} 1/o_j}, \qquad k \in \{1, X, 2\}.
```

Es la *normalización básica*. Štrumbelj (2014) encontró que el método de Shin da probabilidades algo más precisas; el proyecto usa la normalización básica por sencillez y porque v4 corrige después los sesgos de forma empírica (sección 7). Las cuotas son buenos predictores: superan a modelos estadísticos (Forrest et al., 2005) y a las apuestas del público de La Quiniela (García et al., 2016), aunque no todos los mercados son igual de eficientes (Angelini y De Angelis, 2019).

Con la cuota media de Football-Data (`Avg`), este $`\boldsymbol\pi`$ es la vara de medir: log loss 0,9992 en 2009/10–2025/26, por debajo de cualquier modelo basado solo en resultados (`probs_mercado` en `src/quiniela/mercado_v4.py`).

> [!IMPORTANT]
> En v1 y v2 las cuotas **nunca** son variables del modelo: solo sirven para evaluar. v4 es el único modelo que parte del mercado, y lo hace de forma declarada (sección 7).

---

## 4. v1, Elo clásico (archivado)

Elo + forma reciente + regresión softmax.

**Archivo:** `src/laliga/modelo_base.py` (congelado). Estado: archivado, se sigue calculando en paralelo.

### 4.1 Elo

El sistema de Elo (1978) nació para el ajedrez. En fútbol, sus ratings resumen bien los resultados pasados y son buenas variables para predecir (Hvattum y Arntzen, 2010); en comparativas de rankings de selecciones, una versión de Elo fue la que mejor predijo (Lasek et al., 2013).

Puntuación esperada del local, con ventaja de campo $`\text{HFA} = 55`$:

```math
E_H = \frac{1}{1 + 10^{-(R_H + 55 - R_A)/400}}.
```

Tras el partido, con $`S_H = 1`$ (gana), $`0{,}5`$ (empata) o $`0`$ (pierde) y $`K = 20`$:

```math
R_H \leftarrow R_H + K\,(S_H - E_H), \qquad R_A \leftarrow R_A - K\,(S_H - E_H).
```

Todos empiezan en 1500. Con el paso del tiempo el rating vuelve hacia 1500 con una vida media de 365 días:

```math
R(t + \Delta t) = 1500 + \big(R(t) - 1500\big)\cdot 0.5^{\Delta t / 365}.
```

<p align="center"><img src="docs/img/elo_a_probabilidades.png" width="720" alt="Probabilidades 1-X-2 de v1 frente a la diferencia de Elo, con las frecuencias reales"></p>

### 4.2 Forma y goles con olvido exponencial

Para cada equipo se guardan sumas con decaimiento de vida media 35 días: goles a favor $`G^{+}`$, en contra $`G^{-}`$, puntos $`P`$ y número efectivo de partidos $`n`$. Cada suma se multiplica por $`0{,}5^{\Delta t/35}`$ antes de añadir el partido nuevo. Las medias se contraen hacia un *prior* de $`n_0 = 5`$ partidos ficticios con $`\bar g = 1{,}35`$ goles y 1 punto:

```math
\widehat{G}^{+} = \frac{G^{+} + n_0\,\bar g}{n + n_0}, \qquad
\widehat{P} = \frac{P + n_0}{n + n_0}.
```

Así un equipo con dos partidos no parece un campeón por haber ganado 4-0.

### 4.3 Variables

| Variable | Fórmula |
|---|---|
| `elo_signed` | $`d/400`$ |
| `elo_abs` | $`\lvert d\rvert/400`$ (permite que el empate dependa de lo igualado que esté el partido) |
| `goal_edge` | $`\tfrac12\big[(\widehat G^{+}_H - \widehat G^{+}_A) + (\widehat G^{-}_A - \widehat G^{-}_H)\big]`$ |
| `form_edge` | $`\widehat P_H - \widehat P_A`$ |
| `home_attack`, `away_attack` | $`\widehat G^{+} - 1{,}35`$ |
| `home_defence`, `away_defence` | $`\widehat G^{-} - 1{,}35`$ |
| `experience` | $`\log(1 + \min(n_H, n_A))/3`$ |
| división | indicadoras de Primera y Segunda |

### 4.4 Regresión logística multinomial (softmax)

Con las variables estandarizadas $`\mathbf x`$ (más un término independiente):

```math
p_k = \frac{\exp(\mathbf w_k^\top \mathbf x)}{\sum_{j\in\{1,X,2\}} \exp(\mathbf w_j^\top \mathbf x)}.
```

Se minimiza la entropía cruzada con penalización L2 (*ridge*; Hoerl y Kennard, 1970) $`\lambda = 0{,}015`$ (sin penalizar el término independiente), por descenso de gradiente de 700 pasos con tasa $`\eta_t = 0{,}12/(1 + t/250)`$ (`fit_softmax`):

```math
\mathcal L(\mathbf W) = -\frac1N\sum_i \log p_{i,y_i} + \frac{\lambda}{2}\sum_k \lVert \mathbf w_k \rVert^2 .
```

---

## 5. Poisson y Dixon-Coles: modelo de goles

**Archivo:** `src/laliga/evaluar_poisson_walk_forward.py` (congelado; lo usa v2).

### 5.1 Regresión de Poisson con ataque y defensa

Modelar los goles de cada equipo como Poisson con parámetros de ataque y defensa viene de Maher (1982). Goddard (2005) comparó modelos de goles y de resultados y encontró diferencias pequeñas, con ventaja para los híbridos: justo lo que hace v2 al combinar ambos.

Cada partido aporta dos observaciones (goles del local, goles del visitante). Para el equipo que ataca $`a`$ contra el que defiende $`b`$:

```math
\log \lambda = \beta_0 + \alpha_a + \delta_b + \gamma\,\frac{s}{10} + \eta\,\mathbb 1[\text{local}],
\qquad g \sim \mathrm{Poisson}(\lambda).
```

$`\alpha_a`$ es la fuerza de ataque, $`\delta_b`$ la debilidad defensiva, $`\gamma`$ una tendencia de goles por temporada y $`\eta`$ la ventaja de jugar en casa. Se ajusta por máxima verosimilitud con penalización ridge sobre ataques y defensas (optimizador L-BFGS; Liu y Nocedal, 1989):

```math
\min_{\boldsymbol\beta}\; \frac1N\sum_i \big(\lambda_i - g_i \log\lambda_i\big) + \frac{\alpha}{2}\sum_{T}\big(\alpha_T^2 + \delta_T^2\big),
```

con $`\alpha \in \{10^{-6}, \dots, 10^{-2}\}`$ elegido por log loss 1-X-2 en la temporada anterior a la que se predice. Se ajusta por separado para Primera y Segunda.

### 5.2 Corrección de Dixon-Coles

Dos Poisson independientes subestiman los marcadores bajos igualados. Una alternativa es el Poisson bivariado (Karlis y Ntzoufras, 2003), que el proyecto probó en v3 sin éxito. Dixon y Coles (1997) multiplican la probabilidad conjunta por

```math
\tau(i, j) =
\begin{cases}
1 - \lambda_H \lambda_A \rho & (0,0)\\
1 + \lambda_H \rho & (0,1)\\
1 + \lambda_A \rho & (1,0)\\
1 - \rho & (1,1)\\
1 & \text{en otro caso}
\end{cases}
\qquad
P(i, j) \propto \tau(i,j)\,\frac{\lambda_H^{i} e^{-\lambda_H}}{i!}\,\frac{\lambda_A^{j} e^{-\lambda_A}}{j!}.
```

La rejilla se corta en 0–10 goles y se renormaliza. $`\rho`$ se estima por máxima verosimilitud con las predicciones fuera de muestra de temporadas anteriores, dentro de unos límites que mantienen $`\tau > 0`$. Valores congelados para 2026/27 (`data/laliga/v2/rho_dc_v2.json`): **$`\rho_{\text{SP1}} = -0{,}0267`$**, **$`\rho_{\text{SP2}} = -0{,}0431`$**.

### 5.3 De marcadores a 1-X-2

```math
p_1 = \sum_{i > j} P(i,j), \qquad p_X = \sum_{i} P(i,i), \qquad p_2 = \sum_{i < j} P(i,j).
```

<p align="center"><img src="docs/img/dixon_coles_rejilla.png" width="560" alt="Rejilla de probabilidades de marcador con Poisson y Dixon-Coles"></p>

---

## 6. v2, Elo + XGBoost + goles (oficial sin cuotas)

Tres modelos distintos (un Elo mejorado con softmax, un XGBoost y un modelo de goles Poisson/Dixon-Coles) que se combinan en una sola probabilidad.

**Archivos:** `src/laliga/v2/elo_v2.py`, `evaluar_v2.py`, `predecir_v2.py` (congelados). Estado: **modelo estadístico oficial** y respaldo de v4.

```mermaid
flowchart LR
    R[("Resultados<br/>2008/09 → hoy")] --> E2["Elo v2<br/>margen de goles<br/>ventaja local por equipo"]
    R --> F["Forma y goles<br/>(como v1)"]
    R --> P["Poisson +<br/>Dixon-Coles"]
    E2 --> S["Softmax"]
    F --> S
    E2 --> X["XGBoost"]
    F --> X
    S --> L(("media<br/>geométrica"))
    X --> L
    P --> L
    L --> O["p(1, X, 2) de v2"]
```

### 6.1 Elo v2

Tres cambios respecto a v1 (parámetros elegidos con una rejilla $`K \in \{12,16,20,28\}`$, $`\lambda \in \{0; 0{,}1; 0{,}2; 0{,}35\}`$ usando **solo** 2009/10–2015/16):

**Margen de goles.** La actualización se multiplica por un factor que crece con la diferencia de goles, con $`K = 16`$:

```math
\Delta R = K \cdot \big(\ln(\lvert g_H - g_A\rvert + 1) + 1\big)\cdot (S_H - E_H).
```

**Cambio de temporada por división.** En lugar de decaer hacia 1500, al empezar temporada el rating se acerca a la media $`m`$ de su división en la temporada anterior: $`R \leftarrow m + (1 - \lambda)(R - m)`$. La rejilla eligió $`\lambda = 0`$ (sin regresión). Un equipo que cambia de división conserva la mitad de su distancia a la media de origen: $`R \leftarrow m_{\text{destino}} + 0{,}5\,(R - m_{\text{origen}})`$. Un equipo nuevo entra 60 puntos por debajo de la media de su división.

**Ventaja de local propia de cada equipo.** Se acumula el residuo $`S_H - E_H`$ de los partidos en casa y se contrae hacia 0 con 30 partidos ficticios:

```math
\mathtt{hfa\_edge} = \frac{1}{400}\cdot 695 \cdot \frac{\sum_{\text{en casa}} (S_H - E_H)}{n_{\text{casa}} + 30}.
```

El 695 convierte residuos de puntuación esperada en puntos Elo: la pendiente de la curva logística en $`E = 0{,}5`$ es $`\tfrac{\ln 10}{400}\cdot\tfrac14`$ por punto Elo, y su inversa es $`\approx 695`$. La variable entra en el modelo y él decide su peso.

### 6.2 Los tres componentes

| Componente | Entradas | Detalle |
|---|---|---|
| **A. Softmax** | `elo2_signed`, `elo2_abs`, `hfa_edge` + variables de forma de v1 + división | La misma función de ajuste que v1 |
| **B. XGBoost** | Las mismas | 150 árboles, profundidad 2, $`\eta = 0{,}03`$, `subsample` 0,8, `colsample_bytree` 0,8, `min_child_weight` 20, $`\lambda_{L2} = 5`$ |
| **C. Poisson/DC** | Resultados | Sección 5, por división |

XGBoost (Chen y Guestrin, 2016) es un *gradient boosting* de árboles; con variables construidas a mano ganó el *2017 Soccer Prediction Challenge* (Hubáček et al., 2019). Aquí es poco profundo y muy regularizado a propósito: con unas 14.000 filas y un problema muy ruidoso, árboles profundos sobreajustarían.

### 6.3 Cómo se combinan: media geométrica

```math
p_k^{\text{v2}} = \frac{\left(p_k^{A}\, p_k^{B}\, p_k^{C}\right)^{1/3}}{\sum_{j}\left(p_j^{A}\, p_j^{B}\, p_j^{C}\right)^{1/3}}.
```

Es el *logarithmic opinion pool*: la media aritmética de los logaritmos. Castiga los desacuerdos (si un componente da probabilidad muy baja a un signo, la combinación también), lo que suele dar mejor log loss que la media aritmética cuando los componentes están bien calibrados (Genest y Zidek, 1986).

### 6.4 Resultado

<p align="center"><img src="docs/img/v2_vs_v1_temporadas.png" width="760" alt="Diferencia de log loss entre v2 y v1 por temporada"></p>

$`\bar\Delta = -0{,}0070`$, IC95 % $`[-0{,}0087;\ -0{,}0055]`$, mejora en 17 de 17 temporadas. Pero frente al mercado v2 sigue $`+0{,}018`$ peor y el peso óptimo de v2 en una mezcla con el mercado es 0.

<p align="center"><img src="docs/img/calibracion_v2.png" width="520" alt="Diagrama de calibración de v2"></p>

### 6.5 ¿Y v3? Variables extra (descartado)

El número v3 se reservó para el siguiente paso de v2 y se quedó sin usar: 33 configuraciones (descanso y calendario, ratings de ataque y defensa, tiros a puerta como aproximación del xG, Poisson bivariado, Dixon-Coles con otra rejilla, calibración por división y *stacking*) se evaluaron con el protocolo de la [sección 2.6](#26-protocolo-de-selección-y-confirmación-ciega). Ninguna cumplió el criterio; la mejor, el *stacking*, dio $`ar\Delta = -0{,}0020`$ con un IC95 % que incluye el 0. Por eso no hay fórmulas de v3 y se pasa de v2 a v4.

---

## 7. v4, Mercado calibrado (oficial con cuotas)

**Archivos:** `src/laliga/v4/candidatos_v4.py`, `src/quiniela/mercado_v4.py`. Estado: **probabilidad oficial** de la Quiniela cuando hay cuota.

Si el mercado gana a cualquier modelo de resultados, la pregunta útil es si se puede **corregir** al mercado. El protocolo probó cuatro candidatos cerrados:

| Candidato | Idea |
|---|---|
| M0 | el mercado tal cual, $`\mathbf p = \boldsymbol\pi`$ |
| M1 | mezcla en logits con v2: $`\mathrm{softmax}(\boldsymbol\ell + \beta(\boldsymbol\ell^{v2} - \boldsymbol\ell))`$, $`\beta \in [0,1]`$ |
| **M2** | **temperatura común + sesgo por signo** |
| M3 | regresión con mercado, v2, Elo y descanso |

Con $`\ell_k = \log \pi_k - \tfrac13\sum_j \log\pi_j`$ (logits centrados), M2 es:

```math
\mathbf p = \mathrm{softmax}\!\big(a\,\boldsymbol\ell + (0,\ b_X,\ b_2)\big),
```

ajustado minimizando log loss con una penalización suave hacia la identidad:

```math
\min_{a,\,b_X,\,b_2}\ \mathrm{LL} + 0.01\left[(a-1)^2 + b_X^2 + b_2^2\right].
```

Parámetros de producción (2008/09–2025/26, 14.293 partidos, `data/laliga/v4/params_m2_produccion.json`):

| | Valor | Lectura |
|---|---:|---|
| $`a`$ | 1,1125 | $`a > 1`$: el mercado medio es algo **tímido**; conviene estirar sus probabilidades (favoritos un poco más favoritos) |
| $`b_X`$ | +0,0172 | el empate, prácticamente bien valorado |
| $`b_2`$ | −0,0581 | la victoria visitante está algo **sobrevalorada** por el mercado |

<p align="center"><img src="docs/img/v4_confirmacion.png" width="640" alt="Mejora de v4 sobre el mercado en la confirmación ciega"></p>

M2 es, en esencia, un *temperature scaling* (Guo et al., 2017) con un sesgo por clase. El sesgo negativo de la victoria visitante encaja con el sesgo favorito-*longshot*: los resultados menos probables suelen estar sobrevalorados en las apuestas (Snowberg y Wolfers, 2010).

Confirmación ciega 2021/22–2025/26: $`\bar\Delta = -0{,}0022`$, IC95 % $`[-0{,}0029;\ -0{,}0016]`$, 5/5 temporadas. La ganancia es pequeña pero muy estable. El acierto no mejora (50,24 % frente a 50,45 %).

> [!WARNING]
> Football-Data no da la hora de captura de las cuotas históricas. Si fueran de cierre, el mercado histórico estaría mejor informado que lo disponible al sellar el boleto. Por eso v4 tiene su propio registro prospectivo con hora de captura.

---

## 8. La Quiniela: de probabilidades a boletos

**Archivos:** `src/quiniela/cartera.py`, `src/quiniela/predecir_jornada.py`.

### 8.1 Probabilidad de aciertos de una columna

Suponiendo independencia entre partidos, si la columna elige el signo $`c_i`$ en el partido $`i`$, el número de aciertos es una suma de Bernoulli con probabilidades $`q_i = p_{i,c_i}`$ (distribución de Poisson-binomial). Se calcula exactamente con programación dinámica (Hong, 2013):

```math
D_0(0) = 1, \qquad D_i(k) = D_{i-1}(k)\,(1 - q_i) + D_{i-1}(k-1)\,q_i, \qquad P(\text{aciertos} = k) = D_{14}(k).
```

### 8.2 Sistema que maximiza P(13+)

Un boleto múltiple elige para cada partido 1, 2 o 3 signos (simple, doble, triple). Cuesta $`2^{d}\,3^{t}`$ columnas ($`d`$ = número de dobles, $`t`$ = número de triples) a 0,75 €. Si $`Q_i`$ es la masa de probabilidad cubierta en el partido $`i`$, hay 13 o más aciertos si y solo si falla como mucho un partido:

```math
P(13+) = \prod_{i=1}^{14} Q_i \left(1 + \sum_{i=1}^{14} \frac{1 - Q_i}{Q_i}\right).
```

`choose_system_13plus` toma el mayor número de dobles y triples que cabe en el presupuesto y los reparte con una búsqueda en haz (48 estados por paso) que maximiza esa expresión. La propuesta del JSON (`propuesta`) es ese sistema; no usa el % del público.

### 8.3 Pleno al 15

Se predicen los goles de cada equipo en las categorías $`\{0, 1, 2, M\}`$ ($`M`$ = 3 o más) con dos Poisson independientes de tasas $`\lambda_H, \lambda_A`$ del modelo de goles:

```math
P(G = g) = \frac{\lambda^g e^{-\lambda}}{g!}\ \ (g = 0,1,2), \qquad P(G = M) = 1 - \sum_{g=0}^{2} P(G = g).
```

---

## 9. Valor esperado pari-mutuel

**Archivo:** `src/quiniela/ev_quiniela.py`. Conclusión: **no hay evidencia de EV positivo** (ver [backtest con q real](docs/quiniela/backtest_ev_real.md)).

La Quiniela es un juego **pari-mutuel** (apuestas mutuas; Ziemba, 2023): no se juega contra la casa sino contra los demás: el 55 % de la recaudación se reparte entre los acertantes. Acertar un resultado que acierta mucha gente paga poco.

### 9.1 Reparto (normas de SELAE desde 2017/18)

| Categoría | Aciertos | % de la recaudación |
|---|---|---:|
| Especial | 14 + Pleno al 15 | 7,5 % (+ bote) |
| 1.ª | 14 | 16 % |
| 2.ª | 13 | 7,5 % |
| 3.ª | 12 | 7,5 % |
| 4.ª | 11 | 7,5 % |
| 5.ª | 10 | 9 % |

Fuente: SELAE (2017), normas 5.ª a 8.ª. Con $`T`$ apuestas, la recaudación es $`0{,}75\,T`$ y el fondo de la categoría $`k`$ es $`S_k = \text{share}_k \cdot 0{,}75\,T`$.

### 9.2 Cuántos acertantes habrá

Sea $`q_{i,s}`$ el porcentaje del público (LAE) que marca el signo $`s`$ en el partido $`i`$. Para un resultado completo $`r = (r_1,\dots,r_{14})`$, la probabilidad de que una apuesta del público acierte exactamente $`k`$ es otra Poisson-binomial, ahora con probabilidades $`h_i = q_{i, r_i}`$. El número de **otros** acertantes de la categoría $`k`$ se modela como

```math
X_k(r) \sim \mathrm{Poisson}\big(\lambda_k(r)\big), \qquad \lambda_k(r) = T \cdot P_{\text{público}}(k \text{ aciertos} \mid r).
```

### 9.3 Valor esperado

Si $`m`$ columnas propias aciertan $`k`$, cada una cobra $`S_k/(m + X_k)`$. Hace falta

```math
\mathbb E\!\left[\frac{1}{m + X}\right],\quad X \sim \mathrm{Poisson}(\lambda); \qquad \text{para } m = 1:\ \ \mathbb E\!\left[\frac{1}{1+X}\right] = \frac{1 - e^{-\lambda}}{\lambda}.
```

Para $`m > 1`$ se calcula exacto con $`\lambda`$ pequeño y con un desarrollo de Taylor con $`\lambda`$ grande (`g`). El valor esperado de un conjunto de columnas $`\mathcal C`$:

```math
\mathrm{EV}(\mathcal C) = \sum_{r \in \{1,X,2\}^{14}} p(r) \sum_{k=10}^{14} m_k(r)\, S_k\, \mathbb E\!\left[\frac{1}{m_k(r) + X_k(r)}\right] \;+\; \text{término de la Especial},
```

con $`p(r) = \prod_i p_{i,r_i}`$ (probabilidades del modelo) y $`m_k(r)`$ el número de columnas propias con $`k`$ aciertos. La suma recorre los $`3^{14} = 4.782.969`$ resultados posibles (con numba si está instalado). Para una columna solo importan los resultados a distancia de Hamming $`\le 4`$ (10 o más aciertos), lo que acelera mucho el cálculo. El indicador del JSON es $`\mathrm{EV}/\text{coste}`$ (`ev_por_euro`; 1,00 = equilibrio).

> [!CAUTION]
> El modelo supone que el público elige cada signo de forma independiente. En la realidad el público tiene sesgos sistemáticos (Clotfelter y Cook, 1993, lo documentan en loterías) y sus elecciones están correladas (muchos boletos son "la quiniela de los favoritos"), los acertantes son más dispersos que una Poisson y **el EV sale sobreestimado**. Un `ev_por_euro > 1` no es una oportunidad: el backtest con porcentajes reales dio ROI de −74 % jugando solo cuando EV > 1.

---

## 10. Simulador de temporadas (Monte Carlo)

**Archivos:** `src/simulador/` (`goles.py`, `liga.py`, `desempates.py`, `probabilidades.py`). Protocolo: [`protocolo_simulador.md`](docs/protocolo_simulador.md).

### 10.1 Probabilidad de cada partido pendiente

v4 (M2) si hay cuota capturada; si no, v2. Las dos dan $`\mathbf p = (p_1, p_X, p_2)`$, pero para simular una liga hacen falta **marcadores** (los desempates usan goles).

### 10.2 Problema inverso: de $`\mathbf p`$ a $`(\lambda_H, \lambda_A)`$

Se buscan las tasas cuya rejilla Dixon-Coles (con el $`\rho`$ congelado de la división) reproduce exactamente $`p_1`$ y $`p_2`$ ($`p_X`$ sale solo). Es un sistema de 2 ecuaciones con 2 incógnitas que se resuelve con Newton amortiguado en escala logarítmica, $`u = (\log\lambda_H, \log\lambda_A)`$:

```math
\mathbf r(u) = \begin{pmatrix} p_1^{\text{DC}}(u) - p_1 \\ p_2^{\text{DC}}(u) - p_2 \end{pmatrix}, \qquad
u \leftarrow u - \mathrm{clip}\!\big(J^{-1}\mathbf r,\ \pm 0.5\big),
```

con jacobiano $`J`$ por diferencias finitas, $`\lambda \in [0{,}05;\ 6]`$ y tolerancia $`10^{-10}`$ (`calibrar_lambdas`). El error máximo se guarda en la validación (del orden de $`10^{-11}`$).

### 10.3 Simulación

Es un método de Monte Carlo (Metropolis y Ulam, 1949). Para cada una de las $`N = 10.000`$ simulaciones (semilla fija `20261115`) se sortean los marcadores de todos los pendientes por inversión de la función de distribución de la rejilla, se suman a los resultados reales y se ordena la clasificación con los desempates de LaLiga:

1. puntos;
2. entre empatados: puntos y diferencia de goles en los partidos entre ellos (*mini-liga*);
3. diferencia de goles general;
4. goles a favor;
5. lo que siga empatado, al azar (y se cuenta cuántas veces pasa).

El playoff de ascenso de Segunda (3.º–6.º, 4.º–5.º y final) se juega a ida y vuelta; si hay empate, prórroga con $`\lambda/3`$ y, si persiste, pasa el mejor clasificado.

### 10.4 Salidas

```math
P(\text{puesto } j) = \frac{1}{N}\sum_{n=1}^{N}\mathbb 1[\text{puesto}^{(n)} = j], \qquad
P(\text{zona } [a,b]) = \sum_{j=a}^{b} P(\text{puesto } j).
```

<p align="center"><img src="docs/img/simulador_posiciones_primera.png" width="820" alt="Matriz de probabilidades de puesto final en Primera"></p>

### 10.5 Validación

84 cortes (jornadas 10, 19 y 28 de 2012/13–2025/26, las dos divisiones). Brier medio de las zonas 0,0676 frente a 0,1045 y 0,1075 de dos referencias deterministas; mejora en 14/14 temporadas.

<p align="center"><img src="docs/img/simulador_validacion.png" width="760" alt="Brier del simulador frente a las referencias por temporada"></p>

---

## 11. Champions: Elo europeo con anclas entre ligas

**Archivos:** `src/champions/elo.py`, `modelo_partido.py`, `torneo.py`. Protocolo: [`protocolo_champions.md`](docs/protocolo_champions.md).

### 11.1 Elo interno + desplazamiento de liga

El problema de un Elo europeo es que los clubes casi solo juegan contra rivales de su liga. Cada club tiene un Elo **interno** (relativo a su liga) y cada liga un **desplazamiento**:

```math
R^{\text{efectivo}}_T = R^{\text{interno}}_T + D_{\text{liga}(T)}.
```

La actualización es la del Elo v2 ($`K = 16`$, margen de goles, ventaja local 55, 0 en campo neutral), con $`\Delta = K\,M\,(S - E)`$:

- **Partido de liga:** solo cambian los Elo internos ($`\pm\Delta`$); el desplazamiento se cancela.
- **Partido europeo entre ligas distintas:** los internos cambian $`\pm\Delta`$ y además las ligas se mueven una fracción $`\kappa`$ (*ancla*):

```math
D_{\text{liga}(H)} \leftarrow D_{\text{liga}(H)} + \kappa\,\Delta, \qquad D_{\text{liga}(A)} \leftarrow D_{\text{liga}(A)} - \kappa\,\Delta.
```

$`\kappa`$ es el **único** parámetro ajustado: $`\kappa = 0{,}4`$ (selección 2009/10–2022/23). Los clubes de ligas sin datos forman la pseudo-liga «OTRA», que parte 60 puntos por debajo.

### 11.2 Del Elo a 1-X-2

Logit multinomial con el empate como referencia y $`d = (R_H - R_A)/400`$:

```math
\log\frac{p_1}{p_X} = a_1 + b_1 d, \qquad \log\frac{p_2}{p_X} = a_2 + b_2 d,
```

ajustado solo con partidos de Champions de temporadas anteriores (ridge $`10^{-3}`$ sobre las pendientes). En campo neutral (la final) se simetriza: $`\mathbf p_{\text{neutral}}(d) = \tfrac12[\mathbf p(d) + \tilde{\mathbf p}(-d)]`$, donde $`\tilde{\mathbf p}`$ es $`\mathbf p`$ con los signos 1 y 2 intercambiados. Las tasas de goles se obtienen como en 10.2.

### 11.3 El torneo

Fase de liga de 36 equipos (8 jornadas), play-off 9.º–24.º, octavos, cuartos, semifinales y final. Eliminatorias a doble partido con prórroga ($`\lambda/3`$) y penaltis con $`P = 0{,}52`$ para el club de más Elo.

<p align="center"><img src="docs/img/champions_rondas.png" width="720" alt="Probabilidad de cada favorito de llegar a cada ronda de la Champions"></p>

---

## 12. Elo de selecciones y logit ordenado

**Archivo:** `src/selecciones/elo_sel.py`. Estado: cumple el criterio, **sin integrar** todavía en la Quiniela.

Las constantes son las de las *World Football Elo Ratings* (eloratings.net, s. f.; Wikipedia, s. f.-b). $`K`$ depende del torneo (Mundial 60; finales continentales 50; clasificatorias y Nations League 40; amistosos 20; resto 30) y se multiplica por un factor de margen:

```math
M(\Delta g) = \begin{cases} 1 & \Delta g \le 1 \\ 1.5 & \Delta g = 2 \\ (11 + \Delta g)/8 & \Delta g \ge 3 \end{cases}
```

Ventaja de local 100 (0 en campo neutral). Las probabilidades salen de un **logit ordenado simétrico** (McCullagh, 1980; Koning, 2000 lo aplicó al fútbol con un probit ordenado), con $`z = \beta\,d/400`$:

```math
p_1 = \sigma(z - c), \qquad p_2 = \sigma(-z - c), \qquad p_X = 1 - p_1 - p_2,
```

con $`\beta \approx 2{,}11`$ y $`c \approx 0{,}64`$ por máxima verosimilitud. El umbral $`c`$ fija el tamaño de la franja de empate.

<p align="center"><img src="docs/img/selecciones_logloss.png" width="620" alt="Log loss del Elo de selecciones frente a las referencias"></p>

---

## 13. Integridad: huellas y cadena de hashes

Para que la evaluación de 2026/27 sea creíble, los modelos están **congelados** y cada predicción se registra **antes** del partido.

- **Huella de congelación:** SHA-256 (NIST, 2015) de cada archivo del que dependen las probabilidades (con saltos de línea normalizados), de los parámetros y de los datos de entrenamiento. Si alguien cambia un archivo, la huella no coincide y el registro se niega a escribir.
- **Cadena de hashes:** cada fila del registro prospectivo guarda

```math
h_i = \mathrm{SHA256}\big(h_{i-1} \,\Vert\, \mathtt{"|"} \,\Vert\, \text{valores}_i\big),
```

de modo que modificar o borrar una fila antigua rompe todas las siguientes. Es la idea de sellado de tiempo encadenado de Haber y Stornetta (1991) (`registro_prospectivo.py verificar`).

---

## 14. Resumen de constantes

| Modelo | Constante | Valor | Dónde |
|---|---|---:|---|
| v1 | $`K`$, HFA | 20, 55 | `modelo_base.py` |
| v1 | vida media Elo / forma | 365 / 35 días | `modelo_base.py` |
| v1 | prior de goles, $`n_0`$ | 1,35, 5 | `modelo_base.py` |
| v1 | L2 softmax, pasos | 0,015, 700 | `modelo_base.py` |
| v2 | $`K`$, $`\lambda`$, margen | 16, 0, sí | `params_elo_v2.json` |
| v2 | cruce de división, nuevo | 0,5, −60 | `elo_v2.py` |
| v2 | prior HFA por equipo | 30 partidos | `elo_v2.py` |
| DC | $`\rho`$ SP1 / SP2 | −0,0267 / −0,0431 | `rho_dc_v2.json` |
| v4 | $`a`$, $`b_X`$, $`b_2`$ | 1,1125, 0,0172, −0,0581 | `params_m2_produccion.json` |
| Simulador | simulaciones, semilla | 10.000, 20261115 | `simulador/config.py` |
| Champions | $`K`$, HFA, ancla | 16, 55, 0,4 | `champions/config.py` |
| Selecciones | HFA, $`\beta`$, $`c`$ | 100, 2,11, 0,64 | `confirmacion.json` |
| Quiniela | precio, premios | 0,75 €, 55 % | `reglas_premios.py` |

---

## 15. Referencias

Estilo APA, 7.ª edición. Agrupadas por tema; dentro de cada grupo, por orden alfabético. Los 28 DOI se han comprobado contra el sistema de resolución de doi.org (4 de diciembre de 2026). Cuando una obra no tiene DOI se da su URL estable.

### Evaluación de predicciones

- Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. *Monthly Weather Review*, *78*(1), 1–3. [https://doi.org/10.1175/1520-0493(1950)078&lt;0001:VOFEIT&gt;2.0.CO;2](https://doi.org/10.1175/1520-0493%281950%29078%3C0001%3AVOFEIT%3E2.0.CO%3B2)
- Constantinou, A. C. y Fenton, N. E. (2012). Solving the problem of inadequate scoring rules for assessing probabilistic football forecast models. *Journal of Quantitative Analysis in Sports*, *8*(1). https://doi.org/10.1515/1559-0410.1418
- Efron, B. (1979). Bootstrap methods: Another look at the jackknife. *The Annals of Statistics*, *7*(1), 1–26. https://doi.org/10.1214/aos/1176344552
- Efron, B. y Tibshirani, R. J. (1993). *An introduction to the bootstrap*. Chapman & Hall.
- Gneiting, T. y Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *Journal of the American Statistical Association*, *102*(477), 359–378. https://doi.org/10.1198/016214506000001437
- Good, I. J. (1952). Rational decisions. *Journal of the Royal Statistical Society: Series B (Methodological)*, *14*(1), 107–114. https://doi.org/10.1111/j.2517-6161.1952.tb00104.x
- Guo, C., Pleiss, G., Sun, Y. y Weinberger, K. Q. (2017). On calibration of modern neural networks. En *Proceedings of the 34th International Conference on Machine Learning* (Vol. 70, pp. 1321–1330). PMLR. https://proceedings.mlr.press/v70/guo17a.html
- Nosek, B. A., Ebersole, C. R., DeHaven, A. C. y Mellor, D. T. (2018). The preregistration revolution. *Proceedings of the National Academy of Sciences*, *115*(11), 2600–2606. https://doi.org/10.1073/pnas.1708274114
- Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: An analysis and review. *International Journal of Forecasting*, *16*(4), 437–450. https://doi.org/10.1016/S0169-2070(00)00065-0
- Wheatcroft, E. (2021). Evaluating probabilistic forecasts of football matches: The case against the ranked probability score. *Journal of Quantitative Analysis in Sports*, *17*(4), 273–287. https://doi.org/10.1515/jqas-2019-0089

### Ratings y modelos de partido

- Chen, T. y Guestrin, C. (2016). XGBoost: A scalable tree boosting system. En *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining* (pp. 785–794). ACM. https://doi.org/10.1145/2939672.2939785
- Dixon, M. J. y Coles, S. G. (1997). Modelling association football scores and inefficiencies in the football betting market. *Journal of the Royal Statistical Society: Series C (Applied Statistics)*, *46*(2), 265–280. https://doi.org/10.1111/1467-9876.00065
- Elo, A. E. (1978). *The rating of chessplayers, past and present*. Arco.
- Genest, C. y Zidek, J. V. (1986). Combining probability distributions: A critique and an annotated bibliography. *Statistical Science*, *1*(1), 114–135. https://doi.org/10.1214/ss/1177013825
- Goddard, J. (2005). Regression models for forecasting goals and match results in association football. *International Journal of Forecasting*, *21*(2), 331–340. https://doi.org/10.1016/j.ijforecast.2004.08.002
- Hoerl, A. E. y Kennard, R. W. (1970). Ridge regression: Biased estimation for nonorthogonal problems. *Technometrics*, *12*(1), 55–67. https://doi.org/10.1080/00401706.1970.10488634
- Hubáček, O., Šourek, G. y Železný, F. (2019). Learning to predict soccer results from relational data with gradient boosted trees. *Machine Learning*, *108*(1), 29–47. https://doi.org/10.1007/s10994-018-5704-6
- Hvattum, L. M. y Arntzen, H. (2010). Using ELO ratings for match result prediction in association football. *International Journal of Forecasting*, *26*(3), 460–470. https://doi.org/10.1016/j.ijforecast.2009.10.002
- Karlis, D. y Ntzoufras, I. (2003). Analysis of sports data by using bivariate Poisson models. *Journal of the Royal Statistical Society: Series D (The Statistician)*, *52*(3), 381–393. https://www.jstor.org/stable/4128211
- Koning, R. H. (2000). Balance in competition in Dutch soccer. *Journal of the Royal Statistical Society: Series D (The Statistician)*, *49*(3), 419–431.
- Lasek, J., Szlávik, Z. y Bhulai, S. (2013). The predictive power of ranking systems in association football. *International Journal of Applied Pattern Recognition*, *1*(1), 27–46.
- Liu, D. C. y Nocedal, J. (1989). On the limited memory BFGS method for large scale optimization. *Mathematical Programming*, *45*, 503–528. https://doi.org/10.1007/BF01589116
- Maher, M. J. (1982). Modelling association football scores. *Statistica Neerlandica*, *36*(3), 109–118. https://doi.org/10.1111/j.1467-9574.1982.tb00782.x
- McCullagh, P. (1980). Regression models for ordinal data. *Journal of the Royal Statistical Society: Series B (Methodological)*, *42*(2), 109–142. https://doi.org/10.1111/j.2517-6161.1980.tb01109.x

### Mercados de apuestas y La Quiniela

- Angelini, G. y De Angelis, L. (2019). Efficiency of online football betting markets. *International Journal of Forecasting*, *35*(2), 712–721. https://doi.org/10.1016/j.ijforecast.2018.07.008
- Clotfelter, C. T. y Cook, P. J. (1993). The "gambler's fallacy" in lottery play. *Management Science*, *39*(12), 1521–1525. https://doi.org/10.1287/mnsc.39.12.1521
- Forrest, D., Goddard, J. y Simmons, R. (2005). Odds-setters as forecasters: The case of English football. *International Journal of Forecasting*, *21*(3), 551–564. https://doi.org/10.1016/j.ijforecast.2005.03.003
- García, J., Pérez, L. y Rodríguez, P. (2016). *Forecasting football match results: Are the many smarter than the few?* (MPRA Paper n.º 69687). University Library of Munich. https://mpra.ub.uni-muenchen.de/69687/ (publicado después como capítulo 5 de P. Rodríguez, B. R. Humphreys y R. Simmons (Eds.), *The economics of sports betting*, Edward Elgar).
- Snowberg, E. y Wolfers, J. (2010). Explaining the favorite–long shot bias: Is it risk-love or misperceptions? *Journal of Political Economy*, *118*(4), 723–746. https://doi.org/10.1086/655844
- Štrumbelj, E. (2014). On determining probability forecasts from betting odds. *International Journal of Forecasting*, *30*(4), 934–943. https://doi.org/10.1016/j.ijforecast.2014.02.008
- Ziemba, W. T. (2023). Pari-mutuel betting markets: Racetracks and lotteries revisited. *Annual Review of Financial Economics*, *15*, 641–662. https://doi.org/10.1146/annurev-financial-053122-021925

### Cálculo, simulación e integridad

- Haber, S. y Stornetta, W. S. (1991). How to time-stamp a digital document. *Journal of Cryptology*, *3*(2), 99–111. https://doi.org/10.1007/BF00196791
- Hong, Y. (2013). On computing the distribution function for the Poisson binomial distribution. *Computational Statistics & Data Analysis*, *59*, 41–51. https://doi.org/10.1016/j.csda.2012.10.006
- Metropolis, N. y Ulam, S. (1949). The Monte Carlo method. *Journal of the American Statistical Association*, *44*(247), 335–341. https://doi.org/10.1080/01621459.1949.10483310
- National Institute of Standards and Technology. (2015). *Secure Hash Standard (SHS)* (FIPS PUB 180-4). U.S. Department of Commerce. https://doi.org/10.6028/NIST.FIPS.180-4

---

## 16. Fuentes de datos

Formato APA 7 para conjuntos de datos y páginas web. Las obras con licencia Creative Commons se atribuyen además con título, autor, fuente y licencia, como piden sus condiciones. Fecha de consulta de las fuentes que cambian: la indicada en cada archivo de `data/` (las descargas diarias se registran con su hora en `data/quiniela/cuotas/`).

### Fútbol de clubes

- Football-Data. (s. f.). *Spain football results and betting odds data* [Conjunto de datos]. Recuperado el 4 de diciembre de 2026 de https://www.football-data.co.uk/spainm.php — resultados, estadísticas y cuotas de Primera (desde 1993/94) y Segunda (desde 1996/97); también `fixtures.csv` (cuotas de la jornada siguiente) y las ligas europeas de https://www.football-data.co.uk/data.php. Uso libre citando la fuente.
- footballcsv. (s. f.). *europe-champions-league* [Conjunto de datos]. GitHub. https://github.com/footballcsv/europe-champions-league — Champions 1992/93–2010/11. Dominio público (CC0 1.0).
- openfootball. (s. f.-a). *champions-league* [Conjunto de datos]. GitHub. https://github.com/openfootball/champions-league — Champions desde 2011/12. Dominio público (CC0 1.0).
- openfootball. (s. f.-b). *espana* [Conjunto de datos]. GitHub. https://github.com/openfootball/espana — calendario de Primera 2026/27. Dominio público (CC0 1.0).
- TheSportsDB. (s. f.). *TheSportsDB API v1* [Interfaz de programación]. Recuperado el 15 de noviembre de 2026 de https://www.thesportsdb.com — calendario de Segunda 2026/27. Datos aportados por la comunidad; uso personal.
- Wikipedia. (s. f.-a). *2026–27 UEFA Champions League league phase*. Recuperado el 4 de diciembre de 2026 de https://en.wikipedia.org/wiki/2026%E2%80%9327_UEFA_Champions_League_league_phase — calendario y resultados de la Champions 2026/27. Texto bajo licencia CC BY-SA 4.0; los datos derivados se usan con la misma licencia y citando la página.
- LaLiga. (2025). *¿Quiénes juegan el play-off de ascenso?* https://www.laliga.com — formato del playoff de Segunda (3.º–6.º, ida y vuelta).
- Understat. (s. f.). *La Liga xG statistics* [Conjunto de datos]. Recuperado el 12 de noviembre de 2026 de https://understat.com/league/La_liga — xG de Primera 2014/15–2019/20, vía la copia de xcervenkam (s. f.), *DP* [Conjunto de datos], GitHub, https://github.com/xcervenkam/DP. Solo se usó en un experimento.

### Selecciones

- Jürisoo, M. (2026). *International football results from 1872* [Conjunto de datos]. GitHub. https://github.com/martj42/international_results — 50.119 partidos hasta el 17/11/2026. Dominio público (CC0 1.0).
- eloratings.net. (s. f.). *World Football Elo Ratings: About the ratings*. Recuperado el 4 de diciembre de 2026 de https://www.eloratings.net/about — constantes $`K`$, margen y ventaja local del Elo de selecciones.
- Wikipedia. (s. f.-b). *World Football Elo Ratings*. Recuperado el 4 de diciembre de 2026 de https://en.wikipedia.org/wiki/World_Football_Elo_Ratings — descripción secundaria del mismo método (CC BY-SA 4.0).

### La Quiniela

- Sociedad Estatal Loterías y Apuestas del Estado. (2017). *Normas que regulan los concursos de pronósticos de la apuesta deportiva en su modalidad de La Quiniela*. Ministerio de Hacienda. https://www.hacienda.gob.es/DocLeyes/REPOSITORIO%20NORMATIVA/58018anexo.pdf — reparto de premios (normas 5.ª a 8.ª).
- Sociedad Estatal Loterías y Apuestas del Estado. (s. f.). *La Quiniela: próximos sorteos, estadísticas de pronósticos y notas de prensa* [Servicio web y documentos]. Recuperado el 4 de diciembre de 2026 de https://www.loteriasyapuestas.es/es/la-quiniela — jornada abierta, % del público por signo (desde 2013/14, con reglas de validez) y recaudación.
- QuinielaProData. (2026). *quinielapro-data* [Conjunto de datos]. GitHub. Recuperado el 10 de octubre de 2026 de https://github.com/QuinielaProData/quinielapro-data — combinaciones históricas de las tarjetas.
- ApuestaQuiniela. (s. f.). *Resultados y premios de La Quiniela*. Recuperado en noviembre de 2026 de https://www.apuestaquiniela.es/quiniela — premios de 62 jornadas de 2024/25 y 2025/26 (fuente de terceros; 24 de 27 sorteos comparables coinciden con SELAE).

### En pruebas (no se usan en los resultados)

- API-Sports. (s. f.). *API-Football v3* [Interfaz de programación]. https://www.api-football.com — estadísticas de equipo y jugador; condiciones de almacenamiento pendientes de revisar.
