# Guía completa del proyecto

> [!NOTE]
> Este es el documento largo: qué hace cada parte del proyecto, por qué está hecha así, de dónde salen los datos, qué se ha probado y qué ha salido mal. Las fórmulas están en [`MODELOS_MATEMATICOS.md`](../../MODELOS_MATEMATICOS.md) y los comandos paso a paso en [`GUIA_DE_USO.md`](GUIA_DE_USO.md). El estado del día a día está en [`ESTADO.md`](../ESTADO.md).

## Índice

1. [El proyecto en una página](#1-el-proyecto-en-una-página)
2. [Cronología](#2-cronología)
3. [Arquitectura](#3-arquitectura)
4. [Estructura del repositorio](#4-estructura-del-repositorio)
5. [Datos y fuentes](#5-datos-y-fuentes)
6. [Los cuatro modelos de partido, de v1 a v4](#6-los-cuatro-modelos-de-partido-de-v1-a-v4)
7. [La herramienta de jornada](#7-la-herramienta-de-jornada)
8. [Congelación y registro prospectivo](#8-congelación-y-registro-prospectivo)
9. [Simulador de Primera y Segunda](#9-simulador-de-primera-y-segunda)
10. [Simulador de la Champions](#10-simulador-de-la-champions)
11. [Base de datos local](#11-base-de-datos-local)
12. [Excels y dashboard](#12-excels-y-dashboard)
13. [Automatización](#13-automatización)
14. [Resultados](#14-resultados)
15. [Lo que se ha descartado y por qué](#15-lo-que-se-ha-descartado-y-por-qué)
16. [Limitaciones conocidas](#16-limitaciones-conocidas)
17. [Reglas de trabajo](#17-reglas-de-trabajo)
18. [Glosario](#18-glosario)

---

## 1. El proyecto en una página

**Qué es.** Un sistema que estima la probabilidad de 1, X y 2 en los partidos de Primera y Segunda, y la usa para tres cosas: proponer boletos de La Quiniela, simular cómo acabarán las ligas y la Champions, y llevar un registro honesto de cuánto acierta.

**Qué no es.** No es un sistema para ganar dinero. Los backtests con premios reales dan pérdidas en todas las estrategias, y el mercado de apuestas predice mejor que cualquier modelo basado solo en resultados. El proyecto lo mide y lo dice.

**Las tres ideas que lo sostienen:**

1. **Medir antes de creer.** Cada modelo se valida *walk-forward* (prediciendo cada temporada solo con las anteriores) y se compara por log loss con intervalos de confianza por temporada. Los modelos nuevos pasan por un protocolo escrito antes de mirar resultados, con un periodo de confirmación ciega que solo se ejecuta una vez.
2. **Congelar y registrar.** Durante 2026/27 los modelos están congelados con huellas SHA-256 y cada predicción se apunta antes del cierre en un registro con cadena de hashes. Es la única prueba limpia que queda.
3. **Automatizar lo aburrido.** GitHub Actions descarga resultados, cuotas y porcentajes del público cada día, regenera simulaciones y registra predicciones. El ordenador de casa solo sincroniza y abre los Excel.

| Pieza | Para qué sirve | Estado |
|---|---|---|
| **v4 · Mercado calibrado** | Probabilidad oficial cuando hay cuota | En producción, registro propio |
| **v2 · Elo + XGBoost + goles** | Probabilidad sin cuotas; respaldo de v4 | Oficial estadístico, congelado |
| **v1 · Elo clásico** | Referencia histórica | Archivado, sigue en paralelo |
| **Simulador de ligas** | Probabilidad de cada puesto final | En producción, validado |
| **Simulador de Champions** | Probabilidad de cada ronda | En producción, validado con reservas |
| **Elo de selecciones** | Partidos de selecciones en la Quiniela | Validado, sin integrar |
| **Motor de EV** | Valor esperado pari-mutuel | Hecho; sin evidencia de EV positivo |
| **BD SQLite** | Histórico desde los años 90 | Hecha |

---

## 2. Cronología

```mermaid
timeline
    title Del modelo heredado al sistema actual (2026)
    Octubre : Repositorio heredado (XGBoost + Kelly + Gemini, tenis)
            : Primeros intentos de Quiniela, línea de empates
    11-12 nov : Auditoría de v1 sin fugas
              : v2 (Elo v2 + XGBoost + DC) pasa a oficial
              : v3 con 33 configuraciones, resultado negativo
              : Backtest de 62 tarjetas, EV pari-mutuel
    13-14 nov : Congelación de v1/v2 y registro prospectivo
              : v4 mercado calibrado, confirmación ciega 5/5
              : Histórico del % del público (SELAE)
    15 nov : Backtest de EV con q real, negativo
           : BD SQLite desde 1993
           : Simulador de ligas y de la Champions
    18 nov : Elo de selecciones, confirmado
           : Revisión de código y arreglos
    25-28 nov : Actualización diaria en GitHub Actions
              : Instantáneas de predicciones, carpeta EXCELS
              : Pruebas de API-Football
    3 dic : Excel del simulador por jornada
```

El detalle de cada fase está en el historial de [`AGENTS.md`](../../AGENTS.md) y en los informes fechados de [`docs/historico/`](../historico/).

---

## 3. Arquitectura

```mermaid
flowchart TB
    subgraph Fuentes["Fuentes externas"]
        FD["Football-Data<br/>resultados y cuotas"]
        SEL["SELAE<br/>jornada, % público, notas de prensa"]
        WIKI["Wikipedia<br/>Champions 2026/27"]
        OF["openfootball / TheSportsDB<br/>calendario"]
        INT["international_results<br/>selecciones"]
    end

    subgraph Modelos["Modelos (congelados en 2026/27)"]
        V1["v1<br/>Elo clásico"]
        V2["v2<br/>Elo + XGBoost + goles"]
        V4["v4<br/>Mercado calibrado"]
        ELOEU["Elo europeo"]
    end

    subgraph Herramientas
        PJ["predecir_jornada.py"]
        SIM["simulador/"]
        CH["champions/"]
        BD[("futbol.sqlite")]
        REG[("registro<br/>prospectivo")]
    end

    subgraph Salidas
        JSON["outputs/*.json<br/>(dashboard)"]
        XLS["EXCELS/*.xlsx"]
        DOCS["docs/ informes"]
    end

    FD --> V1 & V2 & V4
    FD --> BD
    OF --> BD
    SEL --> PJ
    V1 & V2 & V4 --> PJ
    PJ --> REG
    PJ --> JSON
    BD --> SIM
    V2 & V4 --> SIM
    SIM --> JSON & XLS
    WIKI --> CH
    FD --> ELOEU --> CH
    CH --> JSON & XLS
    INT -.-> SELMOD["Elo selecciones<br/>(sin integrar)"]
```

**Flujo de un día normal.** GitHub Actions ejecuta `actualizar_todo.py` (resultados, BD, simulaciones) y `predecir_jornada.py` (jornada abierta, cuotas, % del público, registro prospectivo), y hace commit de los datos que cambian. Al encender el PC, `sincronizar_github.ps1` baja esos datos y las salidas, copia los Excel a `EXCELS/` y actualiza el Excel de seguimiento.

---

## 4. Estructura del repositorio

```
proyecto_verano_laliga/
├── README.md / README.en.md     portada en español y en inglés
├── MODELOS_MATEMATICOS.md       fórmulas, referencias y fuentes de datos
├── AGENTS.md                    contexto para agentes (Claude Code, Codex…); CLAUDE.md solo lo incluye
├── CITATION.cff                 cómo citar el proyecto
├── LEEME_COMANDOS.txt           chuleta de comandos por WSL
├── requirements.txt
├── .github/workflows/
│   └── actualizar_diario.yml    actualización diaria en GitHub Actions
├── src/
│   ├── laliga/                  modelos de partido
│   │   ├── modelo_base.py       v1 Elo clásico: nombres, Elo, forma, softmax, semanas de Quiniela
│   │   ├── evaluar_*.py         evaluaciones walk-forward (v1, Poisson/DC, calibración, xG)
│   │   ├── v2/                  v2 Elo + XGBoost + goles: Elo v2, evaluación, predicción, comparativas
│   │   ├── v3/                  v3 Variables extra: arnés de candidatos (descartado)
│   │   └── v4/                  v4 Mercado calibrado: candidatos y evaluación
│   ├── quiniela/                herramienta de jornada, cartera, EV, registro, congelación, backtests, Excel de seguimiento
│   ├── simulador/               Monte Carlo de Primera y Segunda + Excel
│   ├── champions/               Elo europeo, torneo, Wikipedia, Excel
│   ├── selecciones/             Elo de selecciones
│   ├── bd/                      carga de la BD SQLite (ligas, Champions, calendario)
│   ├── docs/                    generador de las figuras de la documentación
│   ├── wsl/                     lanzadores para WSL
│   ├── actualizar_todo.py       actualización completa
│   └── *.ps1                    sincronización con GitHub y tareas programadas de Windows
├── data/
│   ├── laliga/                  CSV de Football-Data SP1/SP2 y salidas walk-forward (v2/, v3/, v4/)
│   ├── quiniela/                tarjetas, premios, % del público, cuotas capturadas
│   ├── prospectivo_2026_27/     congelaciones y registros prospectivos (cadena de hashes)
│   ├── simulador/               validación, jornadas e instantáneas semanales
│   ├── champions/               Elo europeo, validación, instantáneas por jornada
│   ├── selecciones/             selección y confirmación
│   ├── externos/                descargas cacheadas (no repetir)
│   └── bd/                      futbol.sqlite (ignorada por git)
├── docs/
│   ├── README.md                índice de la documentación
│   ├── ESTADO.md                dónde está el proyecto hoy
│   ├── guias/                   guía completa, guía de uso y guía de los Excel
│   ├── protocolo_*.md           protocolos aprobados antes de cada experimento (su ruta forma parte de la huella)
│   ├── laliga/ quiniela/ simulador/ champions/ selecciones/ bd/   informes generados por scripts
│   ├── historico/               planes e informes fechados, ya no se actualizan
│   └── img/                     figuras (src/docs/generar_figuras.py) y capturas de los Excel (img/excel/)
├── tests/                       pytest (≈190 tests) y fixtures
├── outputs/                     JSON, CSV, logs (ignorada por git)
└── EXCELS/                      Excel para abrir a mano (ignorada por git)
```

---

## 5. Datos y fuentes

| Fuente | Qué aporta | Cobertura | Licencia / condiciones | Dónde |
|---|---|---|---|---|
| [Football-Data.co.uk](https://www.football-data.co.uk) | Resultados, estadísticas y cuotas de SP1/SP2; `fixtures.csv` con cuotas de la próxima jornada | Primera 1993/94–, Segunda 1996/97–; modelos desde 2008/09 | Uso libre con cita | `data/laliga/`, `data/quiniela/cuotas/` |
| SELAE (API y PDF) | Jornada abierta, % del público, notas de prensa con recaudación | % del público fiable desde 2013/14 (con reglas de validez) | Datos públicos | `data/quiniela/publico/` |
| [QuinielaProData](https://github.com/QuinielaProData/quinielapro-data) | Combinaciones históricas de tarjetas | Varias temporadas | Repositorio público | `data/quiniela/` |
| ApuestaQuiniela | Premios por categoría 2024/25–2025/26 | 62 jornadas | Terceros; contrastado con SELAE (24 de 27 coinciden) | `data/quiniela/` |
| footballcsv / openfootball | Champions 1992/93–2025/26, calendario de Primera | Completa | CC0 | `data/externos/` |
| TheSportsDB | Calendario de Segunda | 2026/27 | Comunitario, solo uso personal | `data/externos/` |
| Wikipedia (en) | Champions 2026/27 | Temporada en curso | CC BY-SA 4.0 | `data/externos/champions_2026_27/` |
| [martj42/international_results](https://github.com/martj42/international_results) | Partidos de selecciones | 1872–hoy | CC0 | `data/externos/selecciones/` |
| Understat | xG de Primera | 2014/15–2019/20 | Solo experimento | `data/laliga/` |

Las citas formales de cada fuente (APA 7, con fecha de consulta y licencia) están en [`MODELOS_MATEMATICOS.md` §16](../../MODELOS_MATEMATICOS.md#16-fuentes-de-datos).

**Precauciones con los datos:**

- Los nombres de equipos no coinciden entre fuentes. Hay tablas de alias (`modelo_base.ALIASES`, `bd/equipos.py`, `simulador/nombres_equipos.json`, `champions/alias_clubes.json`).
- El % del público de SELAE a veces devuelve la foto de *otra* temporada. Solo se usan filas con `valida == True` (suma 100 ± 1, foto a ≤ 2 días del sorteo, sin discrepancias con el TXT oficial).
- Las cuotas históricas de Football-Data no tienen hora de captura. Las de 2026/27 sí (`cuotas_capturadas.csv`).

<p align="center"><img src="../img/reparto_resultados.png" width="760" alt="Reparto de resultados 1, X y 2 por temporada"></p>

En la última década ganan los locales en torno al 45 % de los partidos, empatan alrededor del 28 % y ganan los visitantes el 27 % restante. El empate casi nunca es el signo más probable de un partido concreto, aunque sea uno de cada cuatro resultados.

---

## 6. Los cuatro modelos de partido, de v1 a v4

Todos responden a la misma pregunta: la probabilidad de 1, X y 2 de un partido de Primera o Segunda. El código, el JSON del dashboard y los registros los llaman por su número (`v1`, `v2`, `v4`) y ese código no cambia; aquí se añade un nombre que dice qué es cada uno.

| Código | Nombre | Qué usa | Log loss | Frente al mercado | Estado |
|---|---|---|---:|---:|---|
| v1 | **Elo clásico** | Resultados: Elo + forma reciente | 1,0245 | +0,025 | Archivado (sigue en paralelo) |
| v2 | **Elo + XGBoost + goles** | Resultados: tres modelos combinados | 1,0173 | +0,018 | Oficial cuando no hay cuota |
| v3 | **Variables extra** | v2 + descanso, tiros, ataque-defensa… | ≈ v2 | ≈ +0,018 | Descartado: no existe |
| v4 | **Mercado calibrado** | Cuotas de las casas, corregidas | — | **−0,0022** | Oficial cuando hay cuota |
| — | *Mercado bruto* | Cuota media sin margen | 0,9992 | 0 | Referencia |

<sub>Walk-forward 2009/10–2025/26, 14.293 partidos; v3 y v4 se miden en el periodo ciego 2021/22–2025/26. Log loss: cuanto más bajo, mejor; «frente al mercado» negativo = mejor que el mercado.</sub>

La historia es una cadena de preguntas: cada modelo se retiró porque el siguiente lo superó con el criterio fijado de antemano (log loss con intervalos por temporada), no porque acertara menos signos.

### 6.1 v1, Elo clásico (archivado)

**Qué es.** El modelo con el que empezó el proyecto. Cada equipo tiene un Elo ($`K = 20`$, ventaja local 55, vuelta a 1500 con vida media de un año) y unas medias de goles y puntos recientes (vida media de 35 días); una regresión softmax convierte todo eso en 1-X-2. Se auditó a fondo para descartar fugas temporales.

**Por qué se archivó.** v2 lo mejora en las 17 temporadas evaluadas (Δ log loss −0,0070, IC95 % [−0,0087; −0,0055]). No se borra: está congelado y se sigue calculando en paralelo en el registro prospectivo, como vara de medir estable.

<p align="center"><img src="../img/elo_actual_primera.png" width="560" alt="Ranking Elo de Primera"></p>

### 6.2 v2, Elo + XGBoost + goles (oficial sin cuotas)

**Qué es.** Tres modelos que miran los mismos resultados de forma distinta y cuyas probabilidades se combinan por media geométrica:

- **Elo mejorado + softmax**: el Elo cuenta el margen de goles ($`K = 16`$) y cada equipo tiene su propia ventaja de local.
- **XGBoost**: árboles de decisión poco profundos sobre las mismas variables, que captan relaciones no lineales.
- **Goles (Poisson + Dixon-Coles)**: estima cuántos goles marcará cada equipo y de ahí saca la probabilidad de cada marcador y de 1-X-2.

**Por qué no es el oficial cuando hay cuota.** Queda 0,018 por detrás del mercado, y en una mezcla con el mercado su peso óptimo es 0: no aporta nada que las cuotas no sepan. Sigue siendo imprescindible para los partidos sin cuota capturada y para simular la temporada.

### 6.3 v3, Variables extra (descartado)

**Qué fue.** El intento de mejorar v2 añadiéndole información: descanso y calendario, ratings de ataque y defensa, tiros a puerta como aproximación del xG, Poisson bivariado, otra calibración por división y *stacking*. 33 configuraciones en total.

**Por qué se descartó.** Ninguna cumplió el criterio fijado antes de ejecutar (mejora media con un IC95 % que excluya el 0 y en al menos 4 de 5 temporadas ciegas). La mejor, el *stacking*, mejoró 0,002 con un intervalo que incluía el 0. Por eso **no existe v3** y se salta de v2 a v4. El arnés queda en `src/laliga/v3/` y su veredicto en `data/laliga/v3/resumen_v3.md`.

### 6.4 v4, Mercado calibrado (oficial con cuotas)

**Qué es.** Si el mercado gana a cualquier modelo de resultados, se parte de él: la cuota media de las casas de apuestas, sin su margen, y una corrección de tres parámetros (un factor que estira o encoge las probabilidades y un pequeño ajuste para la X y el 2) que arregla los sesgos conocidos del mercado, como el del favorito y el tapado.

**Por qué es el oficial.** Gana al mercado bruto en las 5 temporadas ciegas (Δ −0,0022, IC95 % [−0,0029; −0,0016]). Se usa siempre que hay cuota capturada; si no, v2 (`fuente_v4 = v2_respaldo`). Los partidos fuera de Primera y Segunda (femenino, selecciones, otras ligas) usan el % del público de LAE o la frecuencia histórica.

### 6.5 Cómo se elige qué probabilidad usar

```mermaid
flowchart TD
    A{"¿Partido de Primera<br/>o Segunda?"} -->|no| B{"¿Hay % del<br/>público LAE?"}
    B -->|sí| B1["publico_LAE"]
    B -->|no| B2["frecuencia_historica"]
    A -->|sí| C{"¿Hay cuota en<br/>fixtures.csv?"}
    C -->|sí| C1["v4_mercado<br/>(oficial)"]
    C -->|no| C2["v2_respaldo"]
```

---

## 7. La herramienta de jornada

`src/quiniela/predecir_jornada.py` es el punto de entrada operativo. Tarda 20–40 segundos.

1. **Baja la jornada abierta** de la API de SELAE (con `curl_cffi`, porque el antibots da 403 a `urllib`) y el porcentaje del público por signo.
2. **Resuelve los equipos** contra el catálogo del histórico y marca qué partidos están en el modelo.
3. **Calcula v1 y v2** con el estado congelado el viernes 00:00 de esa semana.
4. **Baja `fixtures.csv`** de Football-Data, guarda una copia con hora de captura y calcula v4 donde haya cuota.
5. **Construye las propuestas:** la de máxima P(13+) con el modelo oficial, la del modelo archivado y la de máximo EV pari-mutuel (con `fiable: false` si no hay bote o apuestas verificables).
6. **Pleno al 15** con las tasas de goles del modelo.
7. **Escribe** `outputs/jornada_actual.json` y `.csv` (contrato `schema_version 2`, descrito campo a campo en [`AGENTS.md`](../../AGENTS.md#predecir_jornada-comando-y-formato-de-salida)).
8. **Registra** v1, v2 y v4 en los registros prospectivos si es antes del cierre y las huellas coinciden.

Lo que **no** hace: recomendar apostar. Todas las propuestas llevan la advertencia de que el ROI histórico es negativo.

---

## 8. Congelación y registro prospectivo

El problema de cualquier backtest es que el investigador ha visto los datos. La única prueba limpia es predecir el futuro y apuntarlo antes.

```mermaid
sequenceDiagram
    participant GH as GitHub Actions
    participant PJ as predecir_jornada
    participant CG as congelacion.json
    participant RG as registro_prospectivo.csv
    GH->>PJ: ejecuta antes del cierre
    PJ->>CG: ¿huella de v1/v2 = congelada?
    CG-->>PJ: sí
    PJ->>RG: ¿ya hay fila de esta jornada con esta huella?
    RG-->>PJ: no
    PJ->>RG: añade fila con hash = SHA256(hash anterior | valores)
    Note over RG: solo se añaden filas, cambiar una rompe la cadena
```

- **Congelación v1/v2** (`data/prospectivo_2026_27/congelacion_modelos.json`): huella v1 `4b96a1f13544d14d`, v2 `90aafa432799ea31`. Incluye código, parámetros y datos de entrenamiento 2008/09–2025/26.
- **Congelación v4** (`congelacion_v4.json`): huella `29d404ed3e586888` (recongelada el 18/11/2026 con motivo registrado para que una segunda ejecución añada los partidos que antes no tenían cuota).
- **Registros:** `registro_prospectivo.csv` (v1 y v2) y `registro_v4_mercado.csv` (v4 con la cuota y su hora de captura).
- **Quién escribe:** solo GitHub Actions. En local se usa `--no-registrar` y se hace `git pull` antes; dos escritores romperían la cadena.
- **Cambiar un modelo congelado** exige `congelacion.py crear --forzar --motivo "..."`, queda en el historial y se evalúa aparte. Un test (`test_congelacion_real_intacta`) falla si alguien toca los archivos.

Evaluar: `python src/quiniela/registro_prospectivo.py evaluar` y `python src/quiniela/mercado_v4.py evaluar`.

---

## 9. Simulador de Primera y Segunda

Simula 10.000 veces lo que queda de temporada. Cada partido pendiente se juega con su probabilidad (v4 si hay cuota, v2 si no), convertida en marcadores con Poisson + Dixon-Coles para poder aplicar los desempates de LaLiga (enfrentamiento directo, diferencia de goles, goles a favor). En Segunda se simula también el playoff de ascenso a ida y vuelta.

<p align="center"><img src="../img/simulador_posiciones_primera.png" width="820" alt="Probabilidad de cada puesto final en Primera"></p>

**Salidas:**

- `outputs/simulacion_temporada.json`: contrato fijo con el dashboard (zonas, una probabilidad por puesto, puntos esperados).
- `EXCELS/simulacion_temporada.xlsx`: clasificación, matriz de posiciones, zonas con gráficas, partidos clave, calendario, ficha por equipo con evolución, y una lista desplegable para ver el estado tras cualquier jornada cerrada. La hoja «Cambios» enseña quién sube y baja más en cada zona de una jornada a otra.
- `data/simulador/predicciones_2026_27/`: instantánea semanal para evaluar al final de la temporada.

**Validación** (84 cortes, 14 temporadas): Brier 0,0676 frente a 0,10 de las referencias, mejor en las 14 temporadas. Los desempates reproducen 32 de 34 clasificaciones finales reales (las dos que fallan difieren en los datos de partidos, no en la regla).

<p align="center"><img src="../img/simulador_validacion.png" width="760" alt="Validación del simulador por temporada"></p>

---

## 10. Simulador de la Champions

Mismo enfoque, con un **Elo europeo propio**: cada club tiene un Elo dentro de su liga y cada liga un desplazamiento que solo se mueve con los partidos europeos. Así se compara a un equipo noruego con uno inglés aunque casi nunca jueguen entre sí. Usa resultados de 10 ligas de Football-Data y la Champions desde 2008/09.

<p align="center"><img src="../img/champions_rondas.png" width="720" alt="Probabilidad de llegar a cada ronda de la Champions"></p>

- Fase de liga de 36 equipos, play-off, octavos (cuadro reconstruido de 2024/25 y 2025/26), cuartos, semifinales y final en campo neutral.
- Validación 2024/25–2025/26: Brier del top 8 0,1167 frente a 0,1759 del Elo sin simular. **Para el campeón no supera al reparto uniforme** (solo hay 2 campeones en la validación) y es algo sobreconfiado en probabilidades altas.
- Una corrección del Elo (regresión a la media, K, margen) se probó con protocolo y confirmación ciega: ningún candidato cumplió, se mantiene la versión 1.
- Instantáneas por jornada en `data/champions/predicciones_2026_27/`; la evaluación está prevista tras la jornada 8 (27/01/2027).

---

## 11. Base de datos local

`data/bd/futbol.sqlite` (ignorada por git; se recrea con los scripts).

| Tabla / vista | Contenido |
|---|---|
| `competiciones`, `equipos`, `alias_equipo` | Catálogo con clave de Football-Data y alias |
| `partidos` | Primera 1993/94– (12.823) y Segunda 1996/97– (13.918) |
| `cuotas`, `estadisticas_partido` | Cuotas y estadísticas de Football-Data |
| `champions_partidos`, `champions_clubes`, `champions_alias_club` | Champions 1992/93–2025/26 (goles a los 90') |
| `champions_partidos_espanoles` | Vista de los partidos de clubes españoles |
| `calendario`, `partidos_pendientes` | Calendario 2026/27 y lo que falta por jugar |
| `incidencias_carga`, `champions_incidencias` | Lo que no se pudo cargar y por qué |

Orden de recreación: `src/bd/cargar.py` (borra todo), luego `src/bd/champions/cargar_champions.py` y `src/bd/calendario/cargar_calendario.py`. Las consultas de clasificación por jornada o fecha y la exportación a Excel están en `src/bd/consultas.py`.

---

## 12. Excels y dashboard

Tres libros de Excel, todos en `EXCELS/` y todos generados por el código: no hay que rellenar nada a mano salvo los pronósticos propios de la Quiniela. Se explican hoja por hoja, con capturas, en la **[guía de los Excel](EXCELS.md)**.

| Archivo | Lo genera | Para qué sirve |
|---|---|---|
| `simulacion_temporada.xlsx` | `src/simulador` (cada día en GitHub) | Cómo puede acabar Primera y Segunda: zonas, puestos, partidos clave, ficha de cada equipo y cambios jornada a jornada |
| `simulacion_champions.xlsx` | `src/champions` | Probabilidad de cada club de llegar a cada ronda, clubes españoles y reglas del cuadro |
| `Quiniela_seguimiento.xlsx` | `src/quiniela/seguimiento_excel.py` | Pronóstico de la jornada, reducción de 16 apuestas, historial de aciertos y balance con premios oficiales |

<p align="center"><img src="../img/excel/excel_sim_resumen.png" width="820" alt="Hoja Resumen del Excel del simulador"></p>

El **dashboard** (proyecto aparte en `Desktop\dashboard`) lee en modo solo lectura `outputs/jornada_actual.json` y `outputs/simulacion_temporada.json`. Los contratos de ambos JSON están en [`AGENTS.md`](../../AGENTS.md); cambiarlos exige acordarlo y tocar los dos proyectos.

---

## 13. Automatización

```mermaid
flowchart LR
    subgraph Nube["GitHub Actions · 10:10 y 16:17 UTC"]
        A1["actualizar_todo.py"] --> A2["instantáneas<br/>Champions y ligas"] --> A3["predecir_jornada.py"] --> A4["commit de datos<br/>+ artifact outputs/"]
    end
    subgraph PC["PC de casa"]
        B1["sincronizar_github.ps1<br/>al iniciar sesión y 13:00"] --> B2["git merge --ff-only"]
        B2 --> B3["copia outputs/ y EXCELS/"]
        B3 --> B4["seguimiento_excel (WSL)"]
    end
    A4 --> B1
```

- **GitHub Actions** (`.github/workflows/actualizar_diario.yml`): dos ejecuciones diarias (la segunda es de respaldo; repetir es inocuo). Hace commit de los CSV de 2026/27, los registros prospectivos, las cuotas capturadas y el % del público. `outputs/` y `EXCELS/` se suben como *artifact* (7 días).
- **Sincronización local** (`src/sincronizar_github.ps1`): avance rápido de `main`, copia de las salidas y actualización del Excel de seguimiento.
- **WSL** (`src/wsl/*.sh`): Windows 11 bloquea a veces la `.venv` (Smart App Control, error `0x800711C7`). Los lanzadores de WSL usan un entorno Linux (`~/venv_quiniela`) y no tienen el problema.
- **Diferencia de plataforma:** v1 sale idéntico en Linux y Windows; v2 difiere hasta 0,003 por partido (XGBoost). Las filas R0001–R0002 del registro son de Windows y las siguientes de Linux.

---

## 14. Resultados

### 14.1 Predicción de partidos

<p align="center"><img src="../img/logloss_modelos.png" width="720" alt="Log loss de cada predictor"></p>

<p align="center"><img src="../img/brecha_mercado_temporadas.png" width="760" alt="Log loss por temporada de v1, v2 y el mercado"></p>

| Predictor (2009/10–2025/26) | Partidos | Acierto | Log loss |
|---|---:|---:|---:|
| Mercado (cuota media sin margen) | 14.293 | 50,5 % | **0,9992** |
| v2 | 14.293 | 49,1 % | 1,0173 |
| v1 | 14.293 | 48,5 % | 1,0245 |
| Frecuencia histórica | 14.314 | 46,1 % | 1,0632 |

v4 en el periodo ciego 2021/22–2025/26 baja el log loss del mercado en 0,0022 (5/5 temporadas).

### 14.2 La Quiniela

<p align="center"><img src="../img/quiniela_roi.png" width="720" alt="ROI del backtest de tarjetas con premios reales"></p>

- 62 tarjetas oficiales con premios reales (2024/25–2025/26): ROI entre −38 % y −87 % según modelo (v1 o v2), estrategia y presupuesto (10 o 100 €). Ninguna combinación gana. El rendimiento es comparable al de carteras aleatorias del mismo coste.
- El juego devuelve el 55 % de lo recaudado: sin ventaja sobre el público, la pérdida esperada ronda el 45 %.
- Backtest de EV con el % real del público (protocolo fijado antes, confirmación ciega 2021/22–2025/26): jugar solo cuando el EV estimado supera 1 dio ROI de −74 % (6 €/jornada) y −53 % (30 €). `hay_evidencia_ev_positivo: False`.

### 14.3 Simuladores y selecciones

- Ligas: cumple el criterio (14/14 temporadas).
- Champions: publicable para el top 8; no fiable para el campeón.
- Selecciones: log loss 0,8597 frente a 0,8702 del Elo simple (6/6 años). Entre las 60 selecciones que más aparecen en la Quiniela la ventaja baja a 0,002.

---

## 15. Lo que se ha descartado y por qué

| Línea | Por qué se abandonó |
|---|---|
| Detector de empates y dobles con X | Partía de un diagnóstico erróneo: que la X casi nunca sea el signo modal es lo normal (el mercado la elige en el 0,34 % de los partidos con un 27 % de empates reales) |
| Backtest de 353 tarjetas con Elo aprendido de las tarjetas | Ignoraba tres cuartas partes de los partidos de liga y mezclaba competiciones |
| Tarjetas sintéticas de liga | Superadas por el backtest de tarjetas oficiales |
| xG de Understat | No mejora de forma estable y solo cubre Primera 2014/15–2019/20 |
| v3, Variables extra (33 configuraciones) | Ninguna cumple el criterio; seguir probando sería sobreajustar al periodo ciego |
| v1, Elo clásico, como oficial | v2 lo mejora en 17/17 temporadas; se mantiene archivado en paralelo |
| v2 como oficial cuando hay cuota | El mercado lo supera en 0,018 y su peso óptimo en una mezcla es 0 |
| Código heredado (tenis, app de Streamlit + Gemini, value bets con Kelly) | Fuera del flujo y sin reevaluar; retirado de GitHub el 04/12/2026 (sigue en el historial de git) |
| Tarea semanal de Windows | La sustituye la actualización diaria de GitHub Actions; sus scripts se retiraron el 04/12/2026 |
| Buscar EV positivo contra el público | Backtest con q real negativo; cerrado salvo datos nuevos |
| Corrección del Elo europeo | Ningún candidato cumplió en la confirmación ciega |
| Cuotas de femenino y selecciones | No hay fuente gratuita sin clave; decisión de no usar API de pago por ahora |

Lo retirado sigue en el historial de git (commit `chore: snapshot del código e informes antes de la limpieza`).

---

## 16. Limitaciones conocidas

> [!WARNING]
> Leer antes de sacar conclusiones de cualquier número del proyecto.

- **El mercado gana.** Ningún modelo basado solo en resultados ha cerrado la distancia con las cuotas. v4 la recorta usando las propias cuotas.
- **Cuotas históricas sin hora.** El mercado histórico puede estar mejor informado (cierre) que lo disponible al sellar el boleto.
- **Independencia entre partidos** en P(13+) y en el EV. El público no elige de forma independiente: el EV sale sobreestimado.
- **Premios de terceros** para 2024/25–2025/26; los de SELAE solo cubren el 66–72 % de las jornadas.
- **Optimismo declarado en el simulador:** parámetros de Elo, XGBoost y $`\rho`$ fijados con todo el histórico, incluidos los años que se validan.
- **Champions:** solo 72 equipos-temporada y 2 campeones en la validación; equipos sin liga en Football-Data con más incertidumbre.
- **Smart App Control** bloquea a veces la `.venv` de Windows; por eso existen WSL y GitHub Actions.
- **Partidos fuera del modelo** (femenino, selecciones) se cubren con el % del público, no con un modelo.

---

## 17. Reglas de trabajo

- v1, v2 y v4 **no se tocan** durante 2026/27. Cualquier mejora es una versión nueva con su protocolo.
- Las decisiones se toman por **log loss o Brier con bootstrap por temporada**, nunca por acierto.
- Cada protocolo se escribe y se aprueba **antes** de mirar resultados. La confirmación ciega se ejecuta una vez.
- Los informes de `docs/laliga`, `docs/quiniela`, `docs/simulador`, `docs/champions`, `docs/selecciones` y `docs/bd` los **generan sus scripts**: no se editan a mano. Las figuras de `docs/img` las genera `src/docs/generar_figuras.py`.
- Constantes de v1 solo en `modelo_base.py`; de v2 solo en `src/laliga/v2/`.
- No se toca `.env` (secretos). Los commits salen a nombre de David, sin atribuciones a agentes.
- [`AGENTS.md`](../../AGENTS.md) se mantiene al día al trabajar en el proyecto.

---

## 18. Glosario

| Término | Significado |
|---|---|
| **1-X-2** | Gana el local, empate, gana el visitante |
| **SP1 / SP2** | Códigos de Football-Data para Primera y Segunda |
| **Walk-forward** | Validación en la que cada periodo se predice solo con datos anteriores |
| **Log loss** | Sorpresa media ante el resultado; menor es mejor; 1,0986 = no saber nada |
| **Brier** | Error cuadrático de las probabilidades; menor es mejor |
| **IC95 %** | Intervalo de confianza del 95 %; si excluye el 0, la diferencia no parece ruido |
| **Elo** | Rating que sube al ganar y baja al perder, en proporción a lo inesperado del resultado |
| **HFA** | *Home field advantage*, ventaja de jugar en casa (en puntos Elo) |
| **Dixon-Coles** | Corrección de los marcadores bajos sobre dos Poisson independientes |
| **Overround / margen** | Lo que las cuotas suman por encima del 100 %: el beneficio de la casa |
| **Pari-mutuel** | Sistema de premios en que el fondo se reparte entre los acertantes |
| **Columna** | Una combinación de 14 signos (0,75 €) |
| **Doble / triple** | Cubrir 2 o 3 signos de un partido (multiplica el número de columnas) |
| **Pleno al 15** | Partido 15: se acierta el número de goles de cada equipo (0, 1, 2, M) |
| **Bote** | Fondo acumulado de la Categoría Especial |
| **LAE / SELAE** | Loterías y Apuestas del Estado |
| **% del público (q)** | Proporción de apuestas que marcan cada signo |
| **EV** | Valor esperado; `ev_por_euro` = 1 es equilibrio |
| **Registro prospectivo** | Predicciones apuntadas antes del partido, sin posibilidad de retoque |
| **Huella** | Resumen SHA-256 que cambia si cambia un solo byte de lo que se congela |
| **Confirmación ciega** | Prueba final sobre un periodo reservado, ejecutada una sola vez |
| **Monte Carlo** | Simular muchas veces el futuro y contar frecuencias |
