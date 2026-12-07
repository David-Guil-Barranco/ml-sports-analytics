# Guía de uso

> [!TIP]
> Recetas para hacer cosas concretas. Si buscas *por qué* funciona así, está en [`GUIA_COMPLETA.md`](GUIA_COMPLETA.md); las fórmulas, en [`MODELOS_MATEMATICOS.md`](../../MODELOS_MATEMATICOS.md).

Todos los comandos se lanzan **desde la raíz del repositorio**.

## Índice

- [Instalar](#instalar)
- [La rutina de cada semana](#la-rutina-de-cada-semana)
- [Predecir una jornada de Quiniela](#predecir-una-jornada-de-quiniela)
- [Actualizar resultados, base de datos y simuladores](#actualizar-resultados-base-de-datos-y-simuladores)
- [Simular la liga o la Champions a mano](#simular-la-liga-o-la-champions-a-mano)
- [Evaluar el registro prospectivo](#evaluar-el-registro-prospectivo)
- [Reproducir las evaluaciones históricas](#reproducir-las-evaluaciones-históricas)
- [Regenerar las figuras de la documentación](#regenerar-las-figuras-de-la-documentación)
- [Pasar los tests](#pasar-los-tests)
- [GitHub Actions](#github-actions)
- [Problemas frecuentes](#problemas-frecuentes)

---

## Instalar

### Windows (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### WSL / Linux (recomendado si Windows bloquea la `.venv`)

```bash
python3 -m venv ~/venv_quiniela
~/venv_quiniela/bin/pip install -r requirements.txt
```

Si falta el módulo `venv`: `sudo apt-get install -y python3-venv`. Python 3.12 en Windows y en GitHub Actions; 3.14 en la WSL actual.

> [!NOTE]
> `numba` es opcional (acelera el cálculo del EV). Las figuras de la documentación necesitan además `matplotlib`, que no está en `requirements.txt` (ver [Regenerar las figuras](#regenerar-las-figuras-de-la-documentación)).

---

## La rutina de cada semana

Con la automatización en marcha, casi no hay que hacer nada:

| Cuándo | Qué pasa | Quién |
|---|---|---|
| Cada día 11:10 y 17:17 (hora de invierno) | Resultados, BD, simulaciones, jornada de Quiniela, registro prospectivo | GitHub Actions |
| Al iniciar sesión y a las 13:00 | Baja datos y salidas, copia los Excel, actualiza el seguimiento | `sincronizar_github.ps1` |
| Martes y viernes 18:00 | Excel de seguimiento de la Quiniela | Tarea programada (Windows y WSL) |

Lo que sí conviene hacer a mano:

1. **Mirar** `outputs/ultima_sincronizacion.txt` y `outputs/ultima_actualizacion.txt`: si traen avisos (datos antiguos, fallos de descarga).
2. **Abrir** los Excel de `EXCELS/` (qué hay en cada hoja: [guía de los Excel](EXCELS.md)).
3. **Si una tarea falla con `0x800711C7`**, no es un error del código: ver [Problemas frecuentes](#problemas-frecuentes).

---

## Predecir una jornada de Quiniela

> [!IMPORTANT]
> El registro prospectivo lo escribe GitHub. En local: primero `git pull` y siempre `--no-registrar`, o la cadena de hashes tendría dos escritores.

```powershell
git pull
.venv\Scripts\python.exe src\quiniela\predecir_jornada.py --no-registrar --presupuesto 6
```

Por WSL (desde PowerShell, en cualquier carpeta):

```powershell
wsl -d Ubuntu -- bash /mnt/c/Users/David/Desktop/proyecto_verano_laliga/src/wsl/predecir_jornada.sh --no-registrar
```

| Opción | Para qué |
|---|---|
| `--presupuesto 6` | Euros por jornada (0,75 € por columna) |
| `--descargar-resultados` | Baja antes los resultados de 2026/27 de Football-Data |
| `--apuestas N`, `--bote E` | Apuestas estimadas y bote para el EV (si no salen de la nota de prensa) |
| `--sin-ev` | Omite el EV (ahorra ~15 s) |
| `--sin-red --proximos P --fecha F --estadisticas E` | Sin red, con JSON guardados (ejemplos en `tests/fixtures/quiniela/`) |
| `--registrar` / `--no-registrar` | Fuerza o desactiva el registro prospectivo |

Salida: `outputs/jornada_actual.json` y `outputs/jornada_actual.csv`. El campo `propuesta` es el sistema de máxima P(13+) con el modelo oficial; `propuesta_ev` el de máximo EV (que está **sobreestimado**: no es una oportunidad).

---

## Actualizar resultados, base de datos y simuladores

```powershell
.venv\Scripts\python.exe src\actualizar_todo.py
```

o por WSL:

```powershell
wsl -d Ubuntu -- bash /mnt/c/Users/David/Desktop/proyecto_verano_laliga/src/wsl/actualizar_todo.sh
```

| Opción | Para qué |
|---|---|
| `--sin-red` | No descarga nada; usa lo que haya |
| `--sims N` | Número de simulaciones (10.000 por defecto) |
| `--solo-simulador` | Solo regenera el simulador |
| `--refrescar-calendario` | Vuelve a bajar el calendario |
| `--sin-champions` | Omite la Champions |

Hace: descarga de resultados 2026/27 → recreación de la BD (con copia `.bak`) → simulador de ligas (JSON y Excel) → Champions. No toca SELAE ni el registro prospectivo. Deja log en `outputs/logs/`.

**Recrear solo la base de datos** (en este orden; `cargar.py` borra todo):

```powershell
python src\bd\cargar.py
python src\bd\champions\cargar_champions.py
python src\bd\calendario\cargar_calendario.py
```

**Excel de seguimiento de la Quiniela:**

```powershell
wsl -d Ubuntu -- bash /mnt/c/Users/David/Desktop/proyecto_verano_laliga/src/wsl/seguimiento_excel.sh
```

---

## Simular la liga o la Champions a mano

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -m simulador --liga todas --sims 10000     # o --liga SP1 / SP2
.venv\Scripts\python.exe -m champions --sims 10000 [--sin-red] [--sin-excel]
```

Unos 16 s por división. Salidas: `outputs/simulacion_temporada.json`, `outputs/simulacion_champions.json` y los Excel en `EXCELS/`. Si un Excel está abierto, se guarda una copia con la fecha en el nombre.

Validaciones (no hace falta repetirlas):

```powershell
.venv\Scripts\python.exe -m simulador.validar --informe
.venv\Scripts\python.exe -m champions.validar
```

---

### Probar resultados supuestos (calculadora)

Escribir los goles en las hojas «Calculadora» de `EXCELS/simulacion_temporada.xlsx`, guardar y hacer doble clic en `calculadora.cmd`. Equivale a `PYTHONPATH=src python -m simulador.calculadora`. Detalle en [EXCELS.md](EXCELS.md).

### Mi quiniela

`EXCELS/mi_quiniela.xlsx` se actualiza con la sincronización. A mano: `wsl -d Ubuntu -- bash src/wsl/mi_quiniela.sh` (con el archivo cerrado).

## Evaluar el registro prospectivo

```powershell
python src\quiniela\congelacion.py comprobar           # ¿siguen intactos v1/v2?
python src\quiniela\registro_prospectivo.py verificar  # ¿cadena de hashes íntegra?
python src\quiniela\registro_prospectivo.py evaluar    # log loss, acierto y Brier de v1, v2 y mercado
python src\quiniela\mercado_v4.py verificar
python src\quiniela\mercado_v4.py evaluar
```

---

## Reproducir las evaluaciones históricas

El orden importa: cada paso lee lo que deja el anterior.

| Paso | Comando | Informe |
|---|---|---|
| 1. v1 walk-forward y mercado | `python src/laliga/evaluar_historico_sp1_sp2.py` | `docs/laliga/evaluacion_modelo_sp1_sp2.md` |
| 2. Poisson / Dixon-Coles | `python src/laliga/evaluar_poisson_walk_forward.py` | `docs/laliga/evaluacion_poisson_sp1_sp2_walk_forward.md` |
| 3. Calibración Dixon-Coles | `python src/laliga/evaluar_calibracion_dixon_coles.py` | `docs/laliga/calibracion_dixon_coles.md` |
| 4. xG (Understat) | `python src/laliga/evaluar_xg_walk_forward.py` | `docs/laliga/evaluacion_xg_walk_forward.md` |
| 5. Ranking Elo | `python src/laliga/ranking_elo_actual.py` | `docs/laliga/elo_actual_sp1_sp2.md` |
| 6. v2 | `python src/laliga/v2/evaluar_v2.py` | `data/laliga/v2/resumen_v2.md` |
| 7. v2 frente al mercado | `python src/laliga/v2/comparar_mercado_v2.py` | `docs/laliga/v2_vs_mercado.md` |
| 8. v3 (negativo) | `python -W ignore src/laliga/v3/evaluar_v3.py --todos` | `data/laliga/v3/resumen_v3.md` |
| 9. Tarjetas v1 frente a v2 | `python src/quiniela/backtest_tarjetas_v1_v2.py` | `docs/quiniela/backtest_tarjetas_v1_v2.md` |
| 10. Tarjetas con premios | `python src/quiniela/backtest_tarjetas_oficiales_premios.py` | `docs/quiniela/backtest_premios_modelo_2024_2026.md` |
| 11. Baselines | `python src/quiniela/comparar_baselines_premios.py` | `docs/quiniela/comparacion_baselines_2024_2026.md` |
| 12. EV con q real | `python src/quiniela/backtest_ev_real.py informe` | `docs/quiniela/backtest_ev_real.md` |

> [!CAUTION]
> Las confirmaciones ciegas (v4, EV real, Elo europeo, selecciones) ya se ejecutaron y están bloqueadas con un `.lock`. **No las relances**: repetir una confirmación la convierte en selección.

---

## Regenerar las figuras de la documentación

```bash
pip install matplotlib
python src/docs/generar_figuras.py                  # todas
python src/docs/generar_figuras.py --solo champions simulador_posiciones
```

Escribe los PNG en `docs/img/`. Solo lee artefactos ya generados; si falta uno, esa figura se salta con un aviso. Las figuras de la temporada en curso (simulaciones, Elo) muestran la fecha de su archivo: conviene regenerarlas tras actualizar.

---

## Pasar los tests

```powershell
pytest tests/
```

Unos 190 tests; la suite completa tarda unos minutos. `tests/test_smoke.py` comprueba que las dependencias de `requirements.txt` se pueden importar. `test_congelacion_real_intacta` falla **a propósito** si alguien cambia un archivo congelado.

---

## GitHub Actions

```powershell
& "C:\Program Files\GitHub CLI\gh.exe" workflow run "Actualizar diario" --ref main   # lanzar a mano
& "C:\Program Files\GitHub CLI\gh.exe" run list --workflow "Actualizar diario"      # ver ejecuciones
& "C:\Program Files\GitHub CLI\gh.exe" run download <id>                              # bajar outputs/ y EXCELS/
```

GitHub desactiva los flujos programados tras 60 días sin actividad; los commits diarios lo evitan.

---

## Problemas frecuentes

<details>
<summary><b>Una tarea programada falla con <code>0x800711C7</code> o «Una directiva de Control de aplicaciones bloqueó este archivo»</b></summary>

Es Smart App Control de Windows 11 bloqueando ejecutables sin firmar de la `.venv` (evento 3077 en `Microsoft-Windows-CodeIntegrity/Operational`). No es un fallo del código. Soluciones: lanzar lo mismo por WSL (`src/wsl/*.sh`) o dejar que lo haga GitHub Actions. Recrear la `.venv` con un Python firmado no sirve: los `.pyd` de pandas y pyarrow siguen sin firmar.
</details>

<details>
<summary><b>SELAE devuelve 403</b></summary>

El antibots rechaza `urllib`. Instala `curl_cffi` (`pip install curl_cffi`); el código lo usa automáticamente.
</details>

<details>
<summary><b>El JSON avisa de que los datos tienen más de 10 días</b></summary>

Los CSV `data/laliga/SP{1,2}_26-27_*.csv` no están al día. Lanza `predecir_jornada.py --descargar-resultados` o `actualizar_todo.py`, o haz `git pull` si GitHub ya los ha bajado.
</details>

<details>
<summary><b>Conflicto de git en <code>data/prospectivo_2026_27/</code></b></summary>

Alguien registró en local además de GitHub. No edites el CSV a mano: quédate con la versión de `origin/main` (`git checkout origin/main -- data/prospectivo_2026_27/`) y verifica con `registro_prospectivo.py verificar`.
</details>

<details>
<summary><b><code>congelacion.py comprobar</code> dice que la huella no coincide</b></summary>

Se ha modificado un archivo congelado (o sus saltos de línea). Deshaz el cambio. Si el cambio es deliberado, `python src/quiniela/congelacion.py crear --forzar --motivo "..."`: queda en el historial y esa parte del registro se evalúa aparte.
</details>

<details>
<summary><b>El Excel no se actualiza</b></summary>

Si estaba abierto, el script guarda una copia con la fecha en el nombre dentro de `EXCELS/`. Ciérralo y vuelve a lanzar.
</details>
