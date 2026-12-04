# Modelos matemáticos

> [!NOTE]
> Este documento explica **las matemáticas** de cada modelo del proyecto, con las mismas constantes que usa el código. Cada sección indica el archivo donde vive la fórmula. Para el *qué* y el *para qué* de cada pieza, ver [`GUIA_COMPLETA.md`](GUIA_COMPLETA.md); para ejecutar cosas, [`GUIA_DE_USO.md`](GUIA_DE_USO.md).

Las fórmulas se escriben en LaTeX y GitHub las muestra renderizadas. Los números usan coma decimal en el texto y punto dentro de las fórmulas.

## Índice

1. [El problema y la notación](#1-el-problema-y-la-notación)
2. [Cómo se mide un modelo](#2-cómo-se-mide-un-modelo)
3. [El mercado como referencia](#3-el-mercado-como-referencia)
4. [v1: Elo + forma + regresión softmax](#4-v1-elo--forma--regresión-softmax)
5. [Poisson y Dixon-Coles: modelo de goles](#5-poisson-y-dixon-coles-modelo-de-goles)
6. [v2: Elo v2 + XGBoost + Dixon-Coles en ensamble](#6-v2-elo-v2--xgboost--dixon-coles-en-ensamble)
7. [v4: el mercado calibrado](#7-v4-el-mercado-calibrado)
8. [La Quiniela: de probabilidades a boletos](#8-la-quiniela-de-probabilidades-a-boletos)
9. [Valor esperado pari-mutuel](#9-valor-esperado-pari-mutuel)
10. [Simulador de temporadas (Monte Carlo)](#10-simulador-de-temporadas-monte-carlo)
11. [Champions: Elo europeo con anclas entre ligas](#11-champions-elo-europeo-con-anclas-entre-ligas)
12. [Elo de selecciones y logit ordenado](#12-elo-de-selecciones-y-logit-ordenado)
13. [Integridad: huellas y cadena de hashes](#13-integridad-huellas-y-cadena-de-hashes)
14. [Resumen de constantes](#14-resumen-de-constantes)
15. [Referencias](#15-referencias)

---

## 1. El problema y la notación

Para cada partido entre un local $H$ y un visitante $A$ se quiere un vector de probabilidades

```math
\mathbf{p} = (p_1,\ p_X,\ p_2), \qquad p_1 + p_X + p_2 = 1,
```

donde $1$ = gana el local, $X$ = empate y $2$ = gana el visitante. El resultado observado es $y \in \{1, X, 2\}$, que en el código se codifica como $0, 1, 2$ (`CLASS = {"H": 0, "D": 1, "A": 2}`).

| Símbolo | Significado |
|---|---|
| $R_T$ | rating Elo del equipo $T$ antes del partido |
| $d$ | diferencia de Elo efectiva: $R_H + \text{HFA} - R_A$ |
| $g_H, g_A$ | goles del local y del visitante |
| $\lambda_H, \lambda_A$ | tasas de goles esperadas (Poisson) |
| $\sigma(z)$ | función logística $1/(1+e^{-z})$ |
| $\operatorname{softmax}(\mathbf z)_k$ | $e^{z_k} / \sum_j e^{z_j}$ |
| $s$ | índice de temporada (0 = 2008/09) |

**Regla de oro (sin fuga temporal).** Toda predicción usa solo información anterior al partido. Los partidos con la misma fecha y hora se predicen *todos* antes de actualizar ningún estado, y en la Quiniela el estado se congela el viernes 00:00 de la semana (`add_week_card_dates` en `src/laliga/modelo_base.py`).

---

## 2. Cómo se mide un modelo

### 2.1 Log loss (métrica principal)

```math
\mathrm{LL} = -\frac{1}{N}\sum_{i=1}^{N} \log p_{i,\,y_i}
```

Es la sorpresa media ante lo que pasó. Un modelo que diera siempre $(1/3, 1/3, 1/3)$ tendría $\log 3 \approx 1{,}0986$. Penaliza muchísimo dar probabilidad casi nula a lo que acaba ocurriendo, que es justo lo que importa al cubrir signos en una quiniela. **Todas las decisiones del proyecto se toman por log loss**, no por acierto.

### 2.2 Brier multiclase

```math
\mathrm{BS} = \frac{1}{N}\sum_{i=1}^{N}\sum_{k\in\{1,X,2\}} \left(p_{i,k} - \mathbb{1}[y_i = k]\right)^2 \in [0, 2]
```

Se usa como métrica secundaria y, en el simulador, para eventos binarios (acabar en una zona), donde se reduce a $(p - y)^2$.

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

Cada temporada se predice con modelos ajustados **solo** con temporadas anteriores. Los estados dinámicos (Elo, forma) sí avanzan partido a partido dentro de la temporada.

### 2.5 Bootstrap por temporada

Para comparar dos modelos $M$ y $B$ se calcula la diferencia de log loss por temporada, $\Delta_s = \mathrm{LL}_s(M) - \mathrm{LL}_s(B)$, y su media ponderada por el número de partidos $n_s$:

```math
\bar\Delta = \frac{\sum_s n_s\,\Delta_s}{\sum_s n_s}.
```

El intervalo de confianza del 95 % sale de remuestrear **temporadas** con reemplazo 5.000 veces y tomar los percentiles 2,5 y 97,5 (`boot_diff` en `src/laliga/v2/evaluar_v2.py`). Remuestrear temporadas y no partidos respeta que los partidos de una misma temporada no son independientes (mismos equipos, mismo nivel de la liga).

### 2.6 Protocolo de selección y confirmación ciega

Los modelos nuevos (v3, v4, Elo europeo, selecciones) siguen un protocolo escrito **antes** de mirar resultados:

1. **Selección** en un periodo antiguo (p. ej. 2009/10–2020/21): se prueban candidatos y se elige uno.
2. **Confirmación ciega** en un periodo reservado (p. ej. 2021/22–2025/26), ejecutada **una sola vez** (un archivo `.lock` lo impide repetir).
3. Criterio fijado de antemano: $\bar\Delta < 0$, IC95 % que excluye el 0 y mejora en al menos 4 de 5 temporadas.

Así se evita ajustar el modelo mirando el periodo con el que luego se presume.

---

## 3. El mercado como referencia

Las casas publican cuotas decimales $o_1, o_X, o_2$. Sus inversas suman más de 1 (el margen de la casa, *overround*). El proyecto quita el margen de forma proporcional:

```math
\pi_k = \frac{1/o_k}{\sum_{j} 1/o_j}, \qquad k \in \{1, X, 2\}.
```

Con la cuota media de Football-Data (`Avg`), este $\boldsymbol\pi$ es la vara de medir: log loss 0,9992 en 2009/10–2025/26, por debajo de cualquier modelo basado solo en resultados (`probs_mercado` en `src/quiniela/mercado_v4.py`).

> [!IMPORTANT]
> En v1 y v2 las cuotas **nunca** son variables del modelo: solo sirven para evaluar. v4 es el único modelo que parte del mercado, y lo hace de forma declarada (sección 7).

---

## 4. v1: Elo + forma + regresión softmax

**Archivo:** `src/laliga/modelo_base.py` (congelado). Estado: archivado, se sigue calculando en paralelo.

### 4.1 Elo

Puntuación esperada del local, con ventaja de campo $\text{HFA} = 55$:

```math
E_H = \frac{1}{1 + 10^{-(R_H + 55 - R_A)/400}}.
```

Tras el partido, con $S_H = 1$ (gana), $0{,}5$ (empata) o $0$ (pierde) y $K = 20$:

```math
R_H \leftarrow R_H + K\,(S_H - E_H), \qquad R_A \leftarrow R_A - K\,(S_H - E_H).
```

Todos empiezan en 1500. Con el paso del tiempo el rating vuelve hacia 1500 con una vida media de 365 días:

```math
R(t + \Delta t) = 1500 + \big(R(t) - 1500\big)\cdot 0.5^{\Delta t / 365}.
```

<p align="center"><img src="img/elo_a_probabilidades.png" width="720" alt="Probabilidades 1-X-2 de v1 frente a la diferencia de Elo, con las frecuencias reales"></p>

### 4.2 Forma y goles con olvido exponencial

Para cada equipo se guardan sumas con decaimiento de vida media 35 días: goles a favor $G^{+}$, en contra $G^{-}$, puntos $P$ y número efectivo de partidos $n$. Cada suma se multiplica por $0{,}5^{\Delta t/35}$ antes de añadir el partido nuevo. Las medias se contraen hacia un *prior* de $n_0 = 5$ partidos ficticios con $\bar g = 1{,}35$ goles y 1 punto:

```math
\widehat{G}^{+} = \frac{G^{+} + n_0\,\bar g}{n + n_0}, \qquad
\widehat{P} = \frac{P + n_0}{n + n_0}.
```

Así un equipo con dos partidos no parece un campeón por haber ganado 4-0.

### 4.3 Variables

| Variable | Fórmula |
|---|---|
| `elo_signed` | $d/400$ |
| `elo_abs` | $\lvert d\rvert/400$ (permite que el empate dependa de lo igualado que esté el partido) |
| `goal_edge` | $\tfrac12\big[(\widehat G^{+}_H - \widehat G^{+}_A) + (\widehat G^{-}_A - \widehat G^{-}_H)\big]$ |
| `form_edge` | $\widehat P_H - \widehat P_A$ |
| `home_attack`, `away_attack` | $\widehat G^{+} - 1{,}35$ |
| `home_defence`, `away_defence` | $\widehat G^{-} - 1{,}35$ |
| `experience` | $\log(1 + \min(n_H, n_A))/3$ |
| división | indicadoras de Primera y Segunda |

### 4.4 Regresión logística multinomial (softmax)

Con las variables estandarizadas $\mathbf x$ (más un término independiente):

```math
p_k = \frac{\exp(\mathbf w_k^\top \mathbf x)}{\sum_{j\in\{1,X,2\}} \exp(\mathbf w_j^\top \mathbf x)}.
```

Se minimiza la entropía cruzada con penalización L2 $\lambda = 0{,}015$ (sin penalizar el término independiente), por descenso de gradiente de 700 pasos con tasa $\eta_t = 0{,}12/(1 + t/250)$ (`fit_softmax`):

```math
\mathcal L(\mathbf W) = -\frac1N\sum_i \log p_{i,y_i} + \frac{\lambda}{2}\sum_k \lVert \mathbf w_k \rVert^2 .
```

---

## 5. Poisson y Dixon-Coles: modelo de goles

**Archivo:** `src/laliga/evaluar_poisson_walk_forward.py` (congelado; lo usa v2).

### 5.1 Regresión de Poisson con ataque y defensa

Cada partido aporta dos observaciones (goles del local, goles del visitante). Para el equipo que ataca $a$ contra el que defiende $b$:

```math
\log \lambda = \beta_0 + \alpha_a + \delta_b + \gamma\,\frac{s}{10} + \eta\,\mathbb 1[\text{local}],
\qquad g \sim \operatorname{Poisson}(\lambda).
```

$\alpha_a$ es la fuerza de ataque, $\delta_b$ la debilidad defensiva, $\gamma$ una tendencia de goles por temporada y $\eta$ la ventaja de jugar en casa. Se ajusta por máxima verosimilitud con penalización ridge sobre ataques y defensas (L-BFGS):

```math
\min_{\boldsymbol\beta}\; \frac1N\sum_i \big(\lambda_i - g_i \log\lambda_i\big) + \frac{\alpha}{2}\sum_{T}\big(\alpha_T^2 + \delta_T^2\big),
```

con $\alpha \in \{10^{-6}, \dots, 10^{-2}\}$ elegido por log loss 1-X-2 en la temporada anterior a la que se predice. Se ajusta por separado para Primera y Segunda.

### 5.2 Corrección de Dixon-Coles

Dos Poisson independientes subestiman los marcadores bajos igualados. Dixon y Coles (1997) multiplican la probabilidad conjunta por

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

La rejilla se corta en 0–10 goles y se renormaliza. $\rho$ se estima por máxima verosimilitud con las predicciones fuera de muestra de temporadas anteriores, dentro de unos límites que mantienen $\tau > 0$. Valores congelados para 2026/27 (`data/laliga/v2/rho_dc_v2.json`): **$\rho_{\text{SP1}} = -0{,}0267$**, **$\rho_{\text{SP2}} = -0{,}0431$**.

### 5.3 De marcadores a 1-X-2

```math
p_1 = \sum_{i > j} P(i,j), \qquad p_X = \sum_{i} P(i,i), \qquad p_2 = \sum_{i < j} P(i,j).
```

<p align="center"><img src="img/dixon_coles_rejilla.png" width="560" alt="Rejilla de probabilidades de marcador con Poisson y Dixon-Coles"></p>

---

## 6. v2: Elo v2 + XGBoost + Dixon-Coles en ensamble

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

Tres cambios respecto a v1 (parámetros elegidos con una rejilla $K \in \{12,16,20,28\}$, $\lambda \in \{0; 0{,}1; 0{,}2; 0{,}35\}$ usando **solo** 2009/10–2015/16):

**Margen de goles.** La actualización se multiplica por un factor que crece con la diferencia de goles, con $K = 16$:

```math
\Delta R = K \cdot \big(\ln(\lvert g_H - g_A\rvert + 1) + 1\big)\cdot (S_H - E_H).
```

**Cambio de temporada por división.** En lugar de decaer hacia 1500, al empezar temporada el rating se acerca a la media $m$ de su división en la temporada anterior: $R \leftarrow m + (1 - \lambda)(R - m)$. La rejilla eligió $\lambda = 0$ (sin regresión). Un equipo que cambia de división conserva la mitad de su distancia a la media de origen: $R \leftarrow m_{\text{destino}} + 0{,}5\,(R - m_{\text{origen}})$. Un equipo nuevo entra 60 puntos por debajo de la media de su división.

**Ventaja de local propia de cada equipo.** Se acumula el residuo $S_H - E_H$ de los partidos en casa y se contrae hacia 0 con 30 partidos ficticios:

```math
\texttt{hfa\_edge} = \frac{1}{400}\cdot 695 \cdot \frac{\sum_{\text{en casa}} (S_H - E_H)}{n_{\text{casa}} + 30}.
```

El 695 convierte residuos de puntuación esperada en puntos Elo: la pendiente de la curva logística en $E = 0{,}5$ es $\tfrac{\ln 10}{400}\cdot\tfrac14$ por punto Elo, y su inversa es $\approx 695$. La variable entra en el modelo y él decide su peso.

### 6.2 Los tres componentes

| Componente | Entradas | Detalle |
|---|---|---|
| **A. Softmax** | `elo2_signed`, `elo2_abs`, `hfa_edge` + variables de forma de v1 + división | La misma función de ajuste que v1 |
| **B. XGBoost** | Las mismas | 150 árboles, profundidad 2, $\eta = 0{,}03$, `subsample` 0,8, `colsample_bytree` 0,8, `min_child_weight` 20, $\lambda_{L2} = 5$ |
| **C. Poisson/DC** | Resultados | Sección 5, por división |

XGBoost es poco profundo y muy regularizado a propósito: con unas 14.000 filas y un problema muy ruidoso, árboles profundos sobreajustarían.

### 6.3 Ensamble por media geométrica

```math
p_k^{\text{v2}} = \frac{\left(p_k^{A}\, p_k^{B}\, p_k^{C}\right)^{1/3}}{\sum_{j}\left(p_j^{A}\, p_j^{B}\, p_j^{C}\right)^{1/3}}.
```

Es el *logarithmic opinion pool*: la media aritmética de los logaritmos. Castiga los desacuerdos (si un componente da probabilidad muy baja a un signo, el ensamble también), lo que suele dar mejor log loss que la media aritmética cuando los componentes están bien calibrados.

### 6.4 Resultado

<p align="center"><img src="img/v2_vs_v1_temporadas.png" width="760" alt="Diferencia de log loss entre v2 y v1 por temporada"></p>

$\bar\Delta = -0{,}0070$, IC95 % $[-0{,}0087;\ -0{,}0055]$, mejora en 17 de 17 temporadas. Pero frente al mercado v2 sigue $+0{,}018$ peor y el peso óptimo de v2 en una mezcla con el mercado es 0.

<p align="center"><img src="img/calibracion_v2.png" width="520" alt="Diagrama de calibración de v2"></p>

---

## 7. v4: el mercado calibrado

**Archivos:** `src/laliga/v4/candidatos_v4.py`, `src/quiniela/mercado_v4.py`. Estado: **probabilidad oficial** de la Quiniela cuando hay cuota.

Si el mercado gana a cualquier modelo de resultados, la pregunta útil es si se puede **corregir** al mercado. El protocolo probó cuatro candidatos cerrados:

| Candidato | Idea |
|---|---|
| M0 | el mercado tal cual, $\mathbf p = \boldsymbol\pi$ |
| M1 | mezcla en logits con v2: $\operatorname{softmax}(\boldsymbol\ell + \beta(\boldsymbol\ell^{v2} - \boldsymbol\ell))$, $\beta \in [0,1]$ |
| **M2** | **temperatura común + sesgo por signo** |
| M3 | regresión con mercado, v2, Elo y descanso |

Con $\ell_k = \log \pi_k - \tfrac13\sum_j \log\pi_j$ (logits centrados), M2 es:

```math
\mathbf p = \operatorname{softmax}\!\big(a\,\boldsymbol\ell + (0,\ b_X,\ b_2)\big),
```

ajustado minimizando log loss con una penalización suave hacia la identidad:

```math
\min_{a,\,b_X,\,b_2}\ \mathrm{LL} + 0.01\left[(a-1)^2 + b_X^2 + b_2^2\right].
```

Parámetros de producción (2008/09–2025/26, 14.293 partidos, `data/laliga/v4/params_m2_produccion.json`):

| | Valor | Lectura |
|---|---:|---|
| $a$ | 1,1125 | $a > 1$: el mercado medio es algo **tímido**; conviene estirar sus probabilidades (favoritos un poco más favoritos) |
| $b_X$ | +0,0172 | el empate, prácticamente bien valorado |
| $b_2$ | −0,0581 | la victoria visitante está algo **sobrevalorada** por el mercado |

<p align="center"><img src="img/v4_confirmacion.png" width="640" alt="Mejora de v4 sobre el mercado en la confirmación ciega"></p>

Confirmación ciega 2021/22–2025/26: $\bar\Delta = -0{,}0022$, IC95 % $[-0{,}0029;\ -0{,}0016]$, 5/5 temporadas. La ganancia es pequeña pero muy estable. El acierto no mejora (50,24 % frente a 50,45 %).

> [!WARNING]
> Football-Data no da la hora de captura de las cuotas históricas. Si fueran de cierre, el mercado histórico estaría mejor informado que lo disponible al sellar el boleto. Por eso v4 tiene su propio registro prospectivo con hora de captura.

---

## 8. La Quiniela: de probabilidades a boletos

**Archivos:** `src/quiniela/cartera.py`, `src/quiniela/predecir_jornada.py`.

### 8.1 Probabilidad de aciertos de una columna

Suponiendo independencia entre partidos, si la columna elige el signo $c_i$ en el partido $i$, el número de aciertos es una suma de Bernoulli con probabilidades $q_i = p_{i,c_i}$ (distribución de Poisson-binomial). Se calcula exactamente con programación dinámica:

```math
D_0(0) = 1, \qquad D_i(k) = D_{i-1}(k)\,(1 - q_i) + D_{i-1}(k-1)\,q_i, \qquad P(\text{aciertos} = k) = D_{14}(k).
```

### 8.2 Sistema que maximiza P(13+)

Un boleto múltiple elige para cada partido 1, 2 o 3 signos (simple, doble, triple). Cuesta $2^{\#\text{dobles}}\,3^{\#\text{triples}}$ columnas a 0,75 €. Si $Q_i$ es la masa de probabilidad cubierta en el partido $i$, hay 13 o más aciertos si y solo si falla como mucho un partido:

```math
P(13+) = \prod_{i=1}^{14} Q_i \left(1 + \sum_{i=1}^{14} \frac{1 - Q_i}{Q_i}\right).
```

`choose_system_13plus` toma el mayor número de dobles y triples que cabe en el presupuesto y los reparte con una búsqueda en haz (48 estados por paso) que maximiza esa expresión. La propuesta del JSON (`propuesta`) es ese sistema; no usa el % del público.

### 8.3 Pleno al 15

Se predicen los goles de cada equipo en las categorías $\{0, 1, 2, M\}$ ($M$ = 3 o más) con dos Poisson independientes de tasas $\lambda_H, \lambda_A$ del modelo de goles:

```math
P(G = g) = \frac{\lambda^g e^{-\lambda}}{g!}\ \ (g = 0,1,2), \qquad P(G = M) = 1 - \sum_{g=0}^{2} P(G = g).
```

---

## 9. Valor esperado pari-mutuel

**Archivo:** `src/quiniela/ev_quiniela.py`. Conclusión: **no hay evidencia de EV positivo** (ver [backtest con q real](quiniela/backtest_ev_real.md)).

En La Quiniela no se juega contra la casa sino contra los demás: el 55 % de la recaudación se reparte entre los acertantes. Acertar un resultado que acierta mucha gente paga poco.

### 9.1 Reparto (Normas SELAE desde 2017/18)

| Categoría | Aciertos | % de la recaudación |
|---|---|---:|
| Especial | 14 + Pleno al 15 | 7,5 % (+ bote) |
| 1.ª | 14 | 16 % |
| 2.ª | 13 | 7,5 % |
| 3.ª | 12 | 7,5 % |
| 4.ª | 11 | 7,5 % |
| 5.ª | 10 | 9 % |

Con $T$ apuestas, la recaudación es $0{,}75\,T$ y el fondo de la categoría $k$ es $S_k = \text{share}_k \cdot 0{,}75\,T$.

### 9.2 Cuántos acertantes habrá

Sea $q_{i,s}$ el porcentaje del público (LAE) que marca el signo $s$ en el partido $i$. Para un resultado completo $r = (r_1,\dots,r_{14})$, la probabilidad de que una apuesta del público acierte exactamente $k$ es otra Poisson-binomial, ahora con probabilidades $h_i = q_{i, r_i}$. El número de **otros** acertantes de la categoría $k$ se modela como

```math
X_k(r) \sim \operatorname{Poisson}\big(\lambda_k(r)\big), \qquad \lambda_k(r) = T \cdot P_{\text{público}}(k \text{ aciertos} \mid r).
```

### 9.3 Valor esperado

Si $m$ columnas propias aciertan $k$, cada una cobra $S_k/(m + X_k)$. Hace falta

```math
\mathbb E\!\left[\frac{1}{m + X}\right],\quad X \sim \operatorname{Poisson}(\lambda); \qquad \text{para } m = 1:\ \ \mathbb E\!\left[\frac{1}{1+X}\right] = \frac{1 - e^{-\lambda}}{\lambda}.
```

Para $m > 1$ se calcula exacto con $\lambda$ pequeño y con un desarrollo de Taylor con $\lambda$ grande (`g`). El valor esperado de un conjunto de columnas $\mathcal C$:

```math
\mathrm{EV}(\mathcal C) = \sum_{r \in \{1,X,2\}^{14}} p(r) \sum_{k=10}^{14} m_k(r)\, S_k\, \mathbb E\!\left[\frac{1}{m_k(r) + X_k(r)}\right] \;+\; \text{término de la Especial},
```

con $p(r) = \prod_i p_{i,r_i}$ (probabilidades del modelo) y $m_k(r)$ el número de columnas propias con $k$ aciertos. La suma recorre los $3^{14} = 4.782.969$ resultados posibles (con numba si está instalado). Para una columna solo importan los resultados a distancia de Hamming $\le 4$ (10 o más aciertos), lo que acelera mucho el cálculo. El indicador del JSON es $\mathrm{EV}/\text{coste}$ (`ev_por_euro`; 1,00 = equilibrio).

> [!CAUTION]
> El modelo supone que el público elige cada signo de forma independiente. En la realidad las elecciones están correladas (muchos boletos son "la quiniela de los favoritos"), los acertantes son más dispersos que una Poisson y **el EV sale sobreestimado**. Un `ev_por_euro > 1` no es una oportunidad: el backtest con porcentajes reales dio ROI de −74 % jugando solo cuando EV > 1.

---

## 10. Simulador de temporadas (Monte Carlo)

**Archivos:** `src/simulador/` (`goles.py`, `liga.py`, `desempates.py`, `probabilidades.py`). Protocolo: [`protocolo_simulador.md`](protocolo_simulador.md).

### 10.1 Probabilidad de cada partido pendiente

v4 (M2) si hay cuota capturada; si no, v2. Las dos dan $\mathbf p = (p_1, p_X, p_2)$, pero para simular una liga hacen falta **marcadores** (los desempates usan goles).

### 10.2 Problema inverso: de $\mathbf p$ a $(\lambda_H, \lambda_A)$

Se buscan las tasas cuya rejilla Dixon-Coles (con el $\rho$ congelado de la división) reproduce exactamente $p_1$ y $p_2$ ($p_X$ sale solo). Es un sistema de 2 ecuaciones con 2 incógnitas que se resuelve con Newton amortiguado en escala logarítmica, $u = (\log\lambda_H, \log\lambda_A)$:

```math
\mathbf r(u) = \begin{pmatrix} p_1^{\text{DC}}(u) - p_1 \\ p_2^{\text{DC}}(u) - p_2 \end{pmatrix}, \qquad
u \leftarrow u - \operatorname{clip}\!\big(J^{-1}\mathbf r,\ \pm 0.5\big),
```

con jacobiano $J$ por diferencias finitas, $\lambda \in [0{,}05;\ 6]$ y tolerancia $10^{-10}$ (`calibrar_lambdas`). El error máximo se guarda en la validación (del orden de $10^{-11}$).

### 10.3 Simulación

Para cada una de las $N = 10.000$ simulaciones (semilla fija `20261115`) se sortean los marcadores de todos los pendientes por inversión de la función de distribución de la rejilla, se suman a los resultados reales y se ordena la clasificación con los desempates de LaLiga:

1. puntos;
2. entre empatados: puntos y diferencia de goles en los partidos entre ellos (*mini-liga*);
3. diferencia de goles general;
4. goles a favor;
5. lo que siga empatado, al azar (y se cuenta cuántas veces pasa).

El playoff de ascenso de Segunda (3.º–6.º, 4.º–5.º y final) se juega a ida y vuelta; si hay empate, prórroga con $\lambda/3$ y, si persiste, pasa el mejor clasificado.

### 10.4 Salidas

```math
P(\text{puesto } j) = \frac{1}{N}\sum_{n=1}^{N}\mathbb 1[\text{puesto}^{(n)} = j], \qquad
P(\text{zona } [a,b]) = \sum_{j=a}^{b} P(\text{puesto } j).
```

<p align="center"><img src="img/simulador_posiciones_primera.png" width="820" alt="Matriz de probabilidades de puesto final en Primera"></p>

### 10.5 Validación

84 cortes (jornadas 10, 19 y 28 de 2012/13–2025/26, las dos divisiones). Brier medio de las zonas 0,0676 frente a 0,1045 y 0,1075 de dos referencias deterministas; mejora en 14/14 temporadas.

<p align="center"><img src="img/simulador_validacion.png" width="760" alt="Brier del simulador frente a las referencias por temporada"></p>

---

## 11. Champions: Elo europeo con anclas entre ligas

**Archivos:** `src/champions/elo.py`, `modelo_partido.py`, `torneo.py`. Protocolo: [`protocolo_champions.md`](protocolo_champions.md).

### 11.1 Elo interno + desplazamiento de liga

El problema de un Elo europeo es que los clubes casi solo juegan contra rivales de su liga. Cada club tiene un Elo **interno** (relativo a su liga) y cada liga un **desplazamiento**:

```math
R^{\text{efectivo}}_T = R^{\text{interno}}_T + D_{\text{liga}(T)}.
```

La actualización es la del Elo v2 ($K = 16$, margen de goles, ventaja local 55, 0 en campo neutral), con $\Delta = K\,M\,(S - E)$:

- **Partido de liga:** solo cambian los Elo internos ($\pm\Delta$); el desplazamiento se cancela.
- **Partido europeo entre ligas distintas:** los internos cambian $\pm\Delta$ y además las ligas se mueven una fracción $\kappa$ (*ancla*):

```math
D_{\text{liga}(H)} \leftarrow D_{\text{liga}(H)} + \kappa\,\Delta, \qquad D_{\text{liga}(A)} \leftarrow D_{\text{liga}(A)} - \kappa\,\Delta.
```

$\kappa$ es el **único** parámetro ajustado: $\kappa = 0{,}4$ (selección 2009/10–2022/23). Los clubes de ligas sin datos forman la pseudo-liga «OTRA», que parte 60 puntos por debajo.

### 11.2 Del Elo a 1-X-2

Logit multinomial con el empate como referencia y $d = (R_H - R_A)/400$:

```math
\log\frac{p_1}{p_X} = a_1 + b_1 d, \qquad \log\frac{p_2}{p_X} = a_2 + b_2 d,
```

ajustado solo con partidos de Champions de temporadas anteriores (ridge $10^{-3}$ sobre las pendientes). En campo neutral (la final) se simetriza: $\mathbf p_{\text{neutral}}(d) = \tfrac12[\mathbf p(d) + \overleftarrow{\mathbf p}(-d)]$, donde $\overleftarrow{\cdot}$ intercambia 1 y 2. Las tasas de goles se obtienen como en 10.2.

### 11.3 El torneo

Fase de liga de 36 equipos (8 jornadas), play-off 9.º–24.º, octavos, cuartos, semifinales y final. Eliminatorias a doble partido con prórroga ($\lambda/3$) y penaltis con $P = 0{,}52$ para el club de más Elo.

<p align="center"><img src="img/champions_rondas.png" width="720" alt="Probabilidad de cada favorito de llegar a cada ronda de la Champions"></p>

---

## 12. Elo de selecciones y logit ordenado

**Archivo:** `src/selecciones/elo_sel.py`. Estado: cumple el criterio, **sin integrar** todavía en la Quiniela.

$K$ depende del torneo (Mundial 60; finales continentales 50; clasificatorias y Nations League 40; amistosos 20; resto 30) y se multiplica por un factor de margen:

```math
M(\Delta g) = \begin{cases} 1 & \Delta g \le 1 \\ 1.5 & \Delta g = 2 \\ (11 + \Delta g)/8 & \Delta g \ge 3 \end{cases}
```

Ventaja de local 100 (0 en campo neutral). Las probabilidades salen de un **logit ordenado simétrico**, con $z = \beta\,d/400$:

```math
p_1 = \sigma(z - c), \qquad p_2 = \sigma(-z - c), \qquad p_X = 1 - p_1 - p_2,
```

con $\beta \approx 2{,}11$ y $c \approx 0{,}64$ por máxima verosimilitud. El umbral $c$ fija el tamaño de la franja de empate.

<p align="center"><img src="img/selecciones_logloss.png" width="620" alt="Log loss del Elo de selecciones frente a las referencias"></p>

---

## 13. Integridad: huellas y cadena de hashes

Para que la evaluación de 2026/27 sea creíble, los modelos están **congelados** y cada predicción se registra **antes** del partido.

- **Huella de congelación:** SHA-256 de cada archivo del que dependen las probabilidades (con saltos de línea normalizados), de los parámetros y de los datos de entrenamiento. Si alguien cambia un archivo, la huella no coincide y el registro se niega a escribir.
- **Cadena de hashes:** cada fila del registro prospectivo guarda

```math
h_i = \operatorname{SHA256}\big(h_{i-1} \,\Vert\, \texttt{"|"} \,\Vert\, \text{valores}_i\big),
```

de modo que modificar o borrar una fila antigua rompe todas las siguientes (`registro_prospectivo.py verificar`).

---

## 14. Resumen de constantes

| Modelo | Constante | Valor | Dónde |
|---|---|---:|---|
| v1 | $K$, HFA | 20, 55 | `modelo_base.py` |
| v1 | vida media Elo / forma | 365 / 35 días | `modelo_base.py` |
| v1 | prior de goles, $n_0$ | 1,35, 5 | `modelo_base.py` |
| v1 | L2 softmax, pasos | 0,015, 700 | `modelo_base.py` |
| v2 | $K$, $\lambda$, margen | 16, 0, sí | `params_elo_v2.json` |
| v2 | cruce de división, nuevo | 0,5, −60 | `elo_v2.py` |
| v2 | prior HFA por equipo | 30 partidos | `elo_v2.py` |
| DC | $\rho$ SP1 / SP2 | −0,0267 / −0,0431 | `rho_dc_v2.json` |
| v4 | $a$, $b_X$, $b_2$ | 1,1125, 0,0172, −0,0581 | `params_m2_produccion.json` |
| Simulador | simulaciones, semilla | 10.000, 20261115 | `simulador/config.py` |
| Champions | $K$, HFA, ancla | 16, 55, 0,4 | `champions/config.py` |
| Selecciones | HFA, $\beta$, $c$ | 100, 2,11, 0,64 | `confirmacion.json` |
| Quiniela | precio, premios | 0,75 €, 55 % | `reglas_premios.py` |

---

## 15. Referencias

- Elo, A. (1978). *The Rating of Chessplayers, Past and Present*. Arco.
- Maher, M. J. (1982). Modelling association football scores. *Statistica Neerlandica*, 36(3), 109–118.
- Dixon, M. J. y Coles, S. G. (1997). Modelling association football scores and inefficiencies in the football betting market. *Journal of the Royal Statistical Society C*, 46(2), 265–280.
- Hvattum, L. M. y Arntzen, H. (2010). Using ELO ratings for match result prediction in association football. *International Journal of Forecasting*, 26(3), 460–470.
- Chen, T. y Guestrin, C. (2016). XGBoost: A scalable tree boosting system. *KDD '16*.
- Gneiting, T. y Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. *JASA*, 102(477), 359–378.
- Genest, C. y Zidek, J. V. (1986). Combining probability distributions: a critique and an annotated bibliography. *Statistical Science*, 1(1), 114–135 (*logarithmic opinion pool*).
- Efron, B. y Tibshirani, R. (1993). *An Introduction to the Bootstrap*. Chapman & Hall.
