"""Genera las figuras de la documentación (docs/img/*.png) a partir de los datos del repositorio.

Uso (desde la raíz):  python src/docs/generar_figuras.py [--solo NOMBRE ...]

Solo lee artefactos ya generados por otros scripts (predicciones walk-forward, informes, validaciones, simulaciones);
no reentrena nada ni toca los modelos congelados. Si falta una fuente, esa figura se omite con un aviso y el resto
se genera igual. Las figuras de la temporada en curso (simulaciones, Elo actual) reflejan la fecha de su archivo.

Requiere matplotlib (no está en requirements.txt porque solo hace falta para la documentación).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
IMG = ROOT / "docs/img"

# Paleta (orden fijo de categorías; gris para referencias). Validada para daltonismo en los 3 primeros huecos.
AZUL, NARANJA, AQUA = "#257de0", "#f47230", "#00b894"
GRIS, GRIS_OSCURO = "#a3a3a3", "#666666"
TEXTO, TEXTO2 = "#191919", "#666666"
SECUENCIAL = LinearSegmentedColormap.from_list("azul", ["#ffffff", "#d6e6fa", "#8fbcf0", "#257de0", "#0b3d7a"])

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10.5, "axes.titlesize": 13, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.titlepad": 14, "axes.labelcolor": TEXTO2, "axes.edgecolor": "#cccccc",
    "axes.spines.top": False, "axes.axisbelow": True, "axes.spines.right": False, "axes.grid": True, "grid.color": "#ececec",
    "grid.linewidth": 0.8, "xtick.color": TEXTO2, "ytick.color": TEXTO2, "legend.frameon": False,
    "figure.dpi": 100, "savefig.dpi": 160, "savefig.bbox": "tight", "savefig.pad_inches": 0.25,
    "figure.facecolor": "white", "axes.facecolor": "white",
})


def coma(x: float, nd: int = 4) -> str:
    """Número con coma decimal (estilo del proyecto)."""
    return f"{x:.{nd}f}".replace(".", ",")


def pie(fig, texto: str, ax=None, y: float = -0.07) -> None:
    """Nota al pie con la fuente. Con `ax`, se coloca justo debajo de ese eje (coordenadas del eje)."""
    if ax is not None:
        ax.text(0, y, texto, fontsize=8.5, color=TEXTO2, ha="left", va="top", transform=ax.transAxes)
    else:
        fig.text(0.01, y, texto, fontsize=8.5, color=TEXTO2, ha="left", va="top")


def guardar(fig, nombre: str) -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    fig.savefig(IMG / f"{nombre}.png")
    plt.close(fig)
    print("  ok", nombre)


def tabla_md(ruta: Path, cabecera: str) -> pd.DataFrame:
    """Lee la primera tabla markdown cuya cabecera empieza por `cabecera`."""
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    i = next(k for k, l in enumerate(lineas) if l.startswith(cabecera))
    cols = [c.strip() for c in lineas[i].strip("|").split("|")]
    filas = []
    for l in lineas[i + 2:]:
        if not l.startswith("|"):
            break
        filas.append([c.strip() for c in l.strip("|").split("|")])
    return pd.DataFrame(filas, columns=cols)


# ----------------------------------------------------------------------------------------------- figuras
def f_logloss_modelos():
    """Log loss global (14.293 partidos con cuota, 2009/10-2025/26) de cada predictor."""
    t = tabla_md(ROOT / "docs/laliga/v2_vs_mercado.md", "| División | Partidos | Mercado")
    tot = t[t["División"] == "Total"].iloc[0]
    frec = 1.0632  # docs/ESTADO.md (frecuencia histórica walk-forward, mismo periodo)
    datos = [("Frecuencia histórica", frec, GRIS), ("v1 · Elo clásico", float(tot["v1"]), AZUL),
             ("v2 · Elo + XGBoost + goles", float(tot["v2"]), AZUL), ("Mercado (cuota media sin margen)", float(tot["Mercado"]), NARANJA)]
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    y = np.arange(len(datos))[::-1]
    for yi, (n, v, c) in zip(y, datos):
        ax.barh(yi, v - 0.98, left=0.98, height=0.56, color=c)
        ax.text(v + 0.0012, yi, coma(v), va="center", fontsize=10, color=TEXTO)
    ax.set_yticks(y, [d[0] for d in datos])
    ax.set_xlim(0.98, 1.072)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Log loss (menor es mejor)")
    ax.set_title("Cuánto se equivoca cada predictor (2009/10–2025/26, 14.293 partidos)")
    pie(fig, "Eje recortado en 0,98 para ver las diferencias. Fuente: docs/laliga/v2_vs_mercado.md y docs/ESTADO.md.")
    guardar(fig, "logloss_modelos")


def f_brecha_temporadas():
    t = tabla_md(ROOT / "docs/laliga/v2_vs_mercado.md", "| Temporada | División | Partidos")
    for c in ("Partidos", "Mercado", "v1", "v2"):
        t[c] = t[c].str.replace(",", "").astype(float)
    g = t.groupby("Temporada").apply(lambda d: pd.Series({c: np.average(d[c], weights=d.Partidos) for c in ("Mercado", "v1", "v2")}))
    x = np.arange(len(g))
    fig, ax = plt.subplots(figsize=(9.6, 4.2))
    for col, color, et in (("v1", GRIS, "v1 · Elo clásico"), ("v2", AZUL, "v2 · Elo + XGBoost + goles"), ("Mercado", NARANJA, "Mercado")):
        ax.plot(x, g[col], color=color, lw=2.2, marker="o", ms=5, label=et)
    ax.fill_between(x, g["Mercado"], g["v2"], color=AZUL, alpha=0.08)
    ax.set_xticks(x, [f"{s[:2]}/{s[3:]}" for s in g.index], rotation=45)
    ax.set_ylabel("Log loss por temporada")
    ax.set_title("La distancia con el mercado se mantiene todas las temporadas")
    ax.legend(loc="upper right", ncol=3)
    pie(fig, "Primera y Segunda juntas (media ponderada por partidos). Sombreado: lo que separa a v2 del mercado.")
    guardar(fig, "brecha_mercado_temporadas")


def f_v2_vs_v1():
    m = pd.read_csv(ROOT / "data/laliga/v2/metricas_v2_por_temporada.csv")
    m = m[m.model.isin(["v1 (congelado)", "Ensamble Elo2 + XGB + DC"])]
    g = m.groupby(["model", "season"]).apply(lambda d: np.average(d.ll, weights=d.n)).unstack(0)
    d = (g["Ensamble Elo2 + XGB + DC"] - g["v1 (congelado)"]).to_numpy()
    fig, ax = plt.subplots(figsize=(9.6, 3.8))
    x = np.arange(len(d))
    ax.bar(x, d, color=[AZUL if v < 0 else NARANJA for v in d], width=0.64)
    ax.axhline(0, color=GRIS_OSCURO, lw=1)
    ax.axhline(d.mean(), color=AZUL, lw=1.2, ls="--")
    ax.text(len(d) - 0.5, d.mean(), f"media {coma(d.mean())}", color=AZUL, va="bottom", ha="right", fontsize=9)
    ax.set_xticks(x, [f"{s[:2]}/{s[3:]}" for s in g.index], rotation=45)
    ax.set_ylabel("Δ log loss (v2 − v1)")
    ax.set_title(f"v2 mejora a v1 en {int((d < 0).sum())} de {len(d)} temporadas")
    pie(fig, "Barras por debajo de 0 = v2 mejor. Walk-forward: cada temporada se predice con modelos ajustados solo con las anteriores.")
    guardar(fig, "v2_vs_v1_temporadas")


def f_v4():
    c = json.loads((ROOT / "data/laliga/v4/confirmacion.json").read_text(encoding="utf-8"))
    s = [r["temporada"] for r in c["por_temporada"]]
    d = np.array([r["delta_log_loss"] for r in c["por_temporada"]])
    lo, hi = c["ic95_temporadas"]
    fig, ax = plt.subplots(figsize=(7.6, 3.6))
    x = np.arange(len(d))
    ax.bar(x, d, color=AZUL, width=0.56)
    ax.axhspan(lo, hi, color=AZUL, alpha=0.10, lw=0)
    ax.axhline(c["delta_media"], color=AZUL, lw=1.2, ls="--")
    ax.axhline(0, color=GRIS_OSCURO, lw=1)
    ax.text(len(d) - 0.45, hi, f"IC95 % [{coma(lo)}, {coma(hi)}]", color=AZUL, fontsize=9, ha="right", va="bottom")
    ax.set_xticks(x, [f"{t[:2]}/{t[3:]}" for t in s])
    ax.set_ylabel("Δ log loss (v4 − mercado)")
    ax.set_title("v4 · Mercado calibrado supera al mercado en 5 de 5 temporadas ciegas")
    pie(fig, "Confirmación ciega 2021/22–2025/26, ejecutada una sola vez. Fuente: data/laliga/v4/confirmacion.json.")
    guardar(fig, "v4_confirmacion")


def f_calibracion():
    p = pd.read_csv(ROOT / "data/laliga/v2/predicciones_v2_walk_forward.csv")
    nom = "Ensamble Elo2 + XGB + DC"
    fig, ax = plt.subplots(figsize=(5.8, 5.4))
    ax.plot([0, 0.88], [0, 0.88], color=GRIS, lw=1, ls="--", label="calibración perfecta")
    bins = np.linspace(0, 0.85, 18)
    for j, (s, col) in enumerate(zip("1X2", (AZUL, NARANJA, AQUA))):
        q = p[f"{nom}|p_{s}"].to_numpy()
        y = (p.target.to_numpy() == j).astype(float)
        k = np.digitize(q, bins)
        xs, ys, ns = [], [], []
        for b in np.unique(k):
            m = k == b
            if m.sum() >= 40:
                xs.append(q[m].mean()); ys.append(y[m].mean()); ns.append(m.sum())
        ax.plot(xs, ys, color=col, lw=2, marker="o", ms=4.5, label=f"signo {s}")
    ax.set_xlim(0, 0.88); ax.set_ylim(0, 0.88)
    ax.set_xlabel("Probabilidad predicha por v2")
    ax.set_ylabel("Frecuencia observada")
    ax.set_title("Calibración de v2: lo que dice frente a lo que pasa")
    ax.legend(loc="upper left")
    pie(fig, "Walk-forward 2009/10–2025/26, grupos de ≥ 40 partidos. La X nunca pasa de ~0,35: es normal.")
    guardar(fig, "calibracion_v2")


def f_elo_frecuencias():
    p = pd.read_csv(ROOT / "data/laliga/predicciones_sp1_sp2_walk_forward.csv", usecols=["elo_signed", "target", "p_1", "p_X", "p_2"])
    p = p.dropna()
    d = p.elo_signed * 400
    bins = np.arange(-300, 351, 50)
    k = np.digitize(d, bins)
    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    for j, (s, col, pc) in enumerate(zip("1X2", (AZUL, NARANJA, AQUA), ("p_1", "p_X", "p_2"))):
        xs, obs, mod = [], [], []
        for b in np.unique(k):
            m = k == b
            if m.sum() >= 60:
                xs.append(d[m].mean()); obs.append((p.target[m] == j).mean()); mod.append(p[pc][m].mean())
        ax.plot(xs, mod, color=col, lw=2.2, label=f"P({s}) modelo v1")
        ax.scatter(xs, obs, color=col, s=34, edgecolor="white", linewidth=1.2, zorder=3)
    ax.axvline(0, color=GRIS, lw=1)
    ax.set_xlabel("Diferencia de Elo antes del partido (local + ventaja − visitante)")
    ax.set_ylabel("Probabilidad")
    ax.set_title("De la diferencia de Elo a las probabilidades 1-X-2")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, title="línea = modelo · punto = frecuencia real",
              title_fontsize=9)
    pie(fig, "Predicciones walk-forward de v1 (2009/10–2025/26), agrupadas en tramos de 50 puntos Elo.", ax=ax, y=-0.36)
    guardar(fig, "elo_a_probabilidades")


def f_dixon_coles():
    from scipy.stats import poisson
    rho = json.loads((ROOT / "data/laliga/v2/rho_dc_v2.json").read_text(encoding="utf-8"))["rho"]["SP1"]
    lh, la, n = 1.55, 1.05, 6
    g = np.outer(poisson.pmf(np.arange(11), lh), poisson.pmf(np.arange(11), la))
    g[0, 0] *= 1 - lh * la * rho; g[0, 1] *= 1 + lh * rho; g[1, 0] *= 1 + la * rho; g[1, 1] *= 1 - rho
    g /= g.sum()
    p1, px, p2 = np.tril(g, -1).sum(), np.trace(g), np.triu(g, 1).sum()
    fig, ax = plt.subplots(figsize=(6.4, 5.6))
    ax.grid(False)
    ax.imshow(g[:n, :n], cmap=SECUENCIAL, vmin=0, vmax=g.max() * 1.05)
    for i in range(n):
        for j in range(n):
            v = g[i, j] * 100
            ax.text(j, i, f"{v:.1f}".replace(".", ","), ha="center", va="center", fontsize=9,
                    color="white" if g[i, j] > g.max() * 0.55 else TEXTO)
    ax.set_xticks(range(n)); ax.set_yticks(range(n))
    ax.set_xlabel("Goles del visitante"); ax.set_ylabel("Goles del local")
    ax.set_title(f"Marcadores con Poisson + Dixon-Coles (λ = {coma(lh, 2)} / {coma(la, 2)})")
    pie(fig, f"% de cada marcador. Debajo de la diagonal gana el local (P(1) = {coma(p1 * 100, 1)} %),\n"
             f"diagonal = X "
             f"({coma(px * 100, 1)} %), encima gana el visitante ({coma(p2 * 100, 1)} %). ρ = {coma(rho, 3)} (Primera, congelado).")
    guardar(fig, "dixon_coles_rejilla")


def f_resultados():
    p = pd.read_csv(ROOT / "data/laliga/predicciones_sp1_sp2_walk_forward.csv", usecols=["season", "target"])
    t = p.groupby("season").target.value_counts(normalize=True).unstack().fillna(0)
    fig, ax = plt.subplots(figsize=(9.6, 3.9))
    x = np.arange(len(t))
    base = np.zeros(len(t))
    for j, (s, col) in enumerate(zip(("1 (local)", "X (empate)", "2 (visitante)"), (AZUL, NARANJA, AQUA))):
        ax.bar(x, t[j], bottom=base, color=col, width=0.78, label=s, edgecolor="white", linewidth=1.5)
        base += t[j].to_numpy()
    for xi, (a, b) in enumerate(zip(t[0], t[1])):
        ax.text(xi, a / 2, f"{a * 100:.0f}", ha="center", va="center", color="white", fontsize=8)
        ax.text(xi, a + b / 2, f"{b * 100:.0f}", ha="center", va="center", color="white", fontsize=8)
    ax.set_xticks(x, [f"{s[:2]}/{s[3:]}" for s in t.index], rotation=45)
    ax.set_ylim(0, 1); ax.set_yticks([0, .25, .5, .75, 1], ["0 %", "25 %", "50 %", "75 %", "100 %"])
    ax.grid(axis="x", visible=False)
    ax.set_title("Reparto de resultados en Primera y Segunda por temporada")
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    guardar(fig, "reparto_resultados")


def f_elo_actual():
    e = pd.read_csv(ROOT / "data/laliga/elo_actual_sp1_sp2.csv", encoding="utf-8-sig")
    e = e[e.division == "SP1"].sort_values("elo")
    fecha = e.fecha_corte.iloc[0]
    fig, ax = plt.subplots(figsize=(7.6, 6.4))
    y = np.arange(len(e))
    ax.barh(y, e.elo - 1350, left=1350, color=AZUL, height=0.62)
    for yi, v in zip(y, e.elo):
        ax.text(v + 3, yi, f"{v:.0f}", va="center", fontsize=8.5, color=TEXTO)
    ax.axvline(1500, color=GRIS, lw=1, ls="--")
    ax.set_yticks(y, e.team)
    ax.set_xlim(1350, e.elo.max() + 40)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Elo (v1)")
    ax.set_title("Ranking Elo de Primera")
    pie(fig, f"Corte {fecha}. Línea discontinua: 1500, el nivel de partida. Fuente: data/laliga/elo_actual_sp1_sp2.csv.", ax=ax, y=-0.1)
    guardar(fig, "elo_actual_primera")


def f_simulador_posiciones():
    d = json.loads((ROOT / "outputs/simulacion_temporada.json").read_text(encoding="utf-8"))
    div = next(x for x in d["divisiones"] if x["codigo"] == "SP1")
    eq = sorted(div["equipos"], key=lambda e: sum((i + 1) * p for i, p in enumerate(e["posiciones"])))
    m = np.array([e["posiciones"] for e in eq])
    fig, ax = plt.subplots(figsize=(10.4, 7.4))
    ax.grid(False)
    ax.imshow(m, cmap=SECUENCIAL, vmin=0, vmax=max(0.6, m.max()), aspect="auto")
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            if m[i, j] >= 0.02:
                ax.text(j, i, f"{m[i, j] * 100:.0f}", ha="center", va="center", fontsize=7.5,
                        color="white" if m[i, j] > 0.33 else TEXTO)
    for z in (0.5, 6.5, 17.5):
        ax.axvline(z, color=NARANJA, lw=1.4)
    ax.set_xticks(range(m.shape[1]), range(1, m.shape[1] + 1))
    ax.set_yticks(range(len(eq)), [f"{e['equipo']}  ({e.get('puntos_actuales', 0):.0f} pts)" for e in eq])
    ax.xaxis.tick_top(); ax.xaxis.set_label_position("top")
    ax.set_xlabel("Puesto final")
    ax.set_title(f"Primera {d.get('temporada', '')}: probabilidad (%) de cada puesto final", pad=46)
    pie(fig, f"{d.get('n_simulaciones', 0):,} simulaciones Monte Carlo tras la jornada {d.get('jornadas_jugadas')} "
             f"(generado {d.get('generado', '')[:10]}). Líneas naranjas: título · Europa (1-7) · descenso (18-20).".replace(",", "."), ax=ax, y=-0.02)
    guardar(fig, "simulador_posiciones_primera")


def f_simulador_validacion():
    filas = []
    for f in sorted((ROOT / "data/simulador/validacion/cortes").glob("*.json")):
        c = json.loads(f.read_text(encoding="utf-8"))
        for clave in ("p", "ref_a", "ref_b"):
            vals = []
            zonas = c["equipos"][0]["zonas"].keys()
            for z in zonas:
                vals.append(np.mean([(e["zonas"][z][clave] - e["zonas"][z]["y"]) ** 2 for e in c["equipos"]]))
            filas.append({"temporada": c["temporada"], "J": c["J"], "div": c["division"], "fuente": clave, "brier": np.mean(vals)})
    t = pd.DataFrame(filas).groupby(["temporada", "fuente"]).brier.mean().unstack()
    x = np.arange(len(t))
    fig, ax = plt.subplots(figsize=(9.6, 4.0))
    for col, color, et in (("ref_b", GRIS, "Proyección lineal de puntos"), ("ref_a", NARANJA, "Puntos esperados (sin azar)"),
                           ("p", AZUL, "Simulador Monte Carlo")):
        ax.plot(x, t[col], color=color, lw=2.2, marker="o", ms=5, label=et)
    ax.set_xticks(x, [s[2:4] + "/" + s[-2:] for s in t.index], rotation=45)
    ax.set_ylim(0, None)
    ax.set_ylabel("Brier de las zonas (menor es mejor)")
    ax.set_title("Validación del simulador: 84 cortes en 14 temporadas")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, fontsize=9)
    pie(fig, "Cortes tras las jornadas 10, 19 y 28 de Primera y Segunda. Las referencias dan 0/1, lo que infla la ventaja.",
        ax=ax, y=-0.33)
    guardar(fig, "simulador_validacion")


def f_champions():
    d = json.loads((ROOT / "outputs/simulacion_champions.json").read_text(encoding="utf-8"))
    eq = sorted(d["equipos"], key=lambda e: -e["p_campeon"])[:14][::-1]
    rondas = [("p_cuartos", "Cuartos", "#d6e6fa"), ("p_semifinales", "Semifinales", "#8fbcf0"),
              ("p_final", "Final", AZUL), ("p_campeon", "Campeón", "#0b3d7a")]
    fig, ax = plt.subplots(figsize=(8.8, 6.0))
    y = np.arange(len(eq))
    for clave, et, col in rondas:
        ax.barh(y, [e[clave] for e in eq], color=col, height=0.66, label=et)
    for yi, e in zip(y, eq):
        ax.text(e["p_cuartos"] + 0.01, yi, f"{e['p_campeon'] * 100:.1f} %".replace(".", ","), va="center", fontsize=8.5, color=TEXTO)
    ax.set_yticks(y, [e["equipo"] for e in eq])
    ax.set_xlim(0, 1.08); ax.set_xticks([0, .25, .5, .75, 1], ["0 %", "25 %", "50 %", "75 %", "100 %"])
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", title="llegar a…", title_fontsize=9)
    ax.set_title("Champions 2026/27: probabilidad de llegar a cada ronda")
    pie(fig, f"Los 14 favoritos al título (cifra = P(campeón)). {d.get('n_simulaciones', 0)} simulaciones, "
             f"generado {str(d.get('generado', ''))[:10]}. Elo europeo propio + Poisson/Dixon-Coles.", ax=ax, y=-0.08)
    guardar(fig, "champions_rondas")


def f_quiniela_roi():
    r = pd.read_csv(ROOT / "data/quiniela/v2/backtest_tarjetas_v1_v2_resumen.csv")
    r = r[r.model.isin(["v1", "v2"])]
    etiquetas = []
    fig, ax = plt.subplots(figsize=(9.2, 4.0))
    combos = r[["strategy", "budget_eur"]].drop_duplicates().to_records(index=False)
    x = np.arange(len(combos))
    for k, (mod, col) in enumerate((("v1", GRIS), ("v2", AZUL))):
        v = [float(r[(r.model == mod) & (r.strategy == s) & (r.budget_eur == b)].roi.iloc[0]) for s, b in combos]
        ax.bar(x + (k - 0.5) * 0.36, np.array(v) * 100, width=0.34, color=col, label={"v1": "v1 · Elo clásico", "v2": "v2 · Elo + XGBoost + goles"}[mod])
    for s, b in combos:
        etiquetas.append(("Máx. prob." if s.startswith("Máx") else "Sistema 13+") + f"\n{b} €/jornada")
    ax.axhline(0, color=GRIS_OSCURO, lw=1)
    ax.axhline(-45, color=NARANJA, lw=1.2, ls="--", label="−45 %: lo que retiene el juego (paga el 55 %)")
    ax.set_xticks(x, etiquetas, fontsize=9)
    ax.set_ylim(-100, 5)
    ax.set_ylabel("ROI (%)")
    ax.legend(loc="lower left", ncol=3, fontsize=9)
    ax.set_title("Backtest con premios reales: 62 jornadas, ninguna estrategia gana")
    pie(fig, "Tarjetas oficiales 2024/25–2025/26, 0,75 € por columna. Fuente: data/quiniela/v2/backtest_tarjetas_v1_v2_resumen.csv.")
    guardar(fig, "quiniela_roi")


def f_selecciones():
    c = json.loads((ROOT / "data/selecciones/confirmacion.json").read_text(encoding="utf-8"))
    m = c["medias_log_loss"]
    datos = [("Frecuencias", m["frecuencias"], GRIS), ("Elo simple (K fijo)", m["elo_plano"], NARANJA),
             ("Elo de selecciones del proyecto", m["modelo"], AZUL)]
    fig, ax = plt.subplots(figsize=(8.0, 2.8))
    y = np.arange(len(datos))[::-1]
    for yi, (n, v, col) in zip(y, datos):
        ax.barh(yi, v - 0.8, left=0.8, color=col, height=0.55)
        ax.text(v + 0.003, yi, coma(v), va="center", fontsize=10)
    ax.set_yticks(y, [d[0] for d in datos]); ax.set_xlim(0.8, 1.08)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Log loss (menor es mejor)")
    ax.set_title("Elo de selecciones: confirmación ciega 2021–2026")
    pie(fig, f"{c['partidos_confirmacion']:,} partidos internacionales. Eje recortado en 0,8. Fuente: data/selecciones/confirmacion.json.".replace(",", "."))
    guardar(fig, "selecciones_logloss")


FIGURAS = {f.__name__[2:]: f for f in (f_logloss_modelos, f_brecha_temporadas, f_v2_vs_v1, f_v4, f_calibracion,
                                         f_elo_frecuencias, f_dixon_coles, f_resultados, f_elo_actual,
                                         f_simulador_posiciones, f_simulador_validacion, f_champions,
                                         f_quiniela_roi, f_selecciones)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--solo", nargs="*", choices=sorted(FIGURAS), help="generar solo estas figuras")
    a = ap.parse_args(argv)
    fallos = 0
    for nombre, f in FIGURAS.items():
        if a.solo and nombre not in a.solo:
            continue
        try:
            f()
        except Exception as e:  # noqa: BLE001  (una fuente ausente no debe frenar el resto)
            fallos += 1
            print(f"  AVISO {nombre}: {type(e).__name__}: {e}", file=sys.stderr)
    print(f"Figuras en {IMG.relative_to(ROOT)} ({fallos} con aviso)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
