"""Sensibilidad del EV a bote, nº de apuestas y presupuesto para una jornada concreta (por defecto outputs/jornada_actual.json).

Escribe docs/quiniela/ev_bote.md. Usa las probabilidades del modelo oficial y los % de LAE de esa jornada.
No son resultados de backtest: es la salida del modelo de EV bajo sus supuestos (ver ev_pari_mutuel.md).
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/quiniela"))
import cartera  # noqa: E402
import ev_quiniela as evq  # noqa: E402
import reglas_premios as rg  # noqa: E402


def main(ruta=ROOT / "outputs/jornada_actual.json"):
    d = json.loads(Path(ruta).read_text(encoding="utf-8"))
    mo = d["modelo_oficial"]
    P = np.array([x[mo]["p"] for x in d["partidos"]], float)
    q = np.array([x["publico_pct"] for x in d["partidos"]], float)
    esc = np.array(json.loads((ROOT / "data/quiniela/v2/calibracion_publico.json").read_text())["escala_concentracion"])
    pl = d.get("pleno15") or {}
    pq = pp = None
    hipotetico = False
    if pl.get("p_goles_local"):
        pp = np.outer(pl["p_goles_local"], pl["p_goles_visitante"]).ravel(); pq = pp.copy()
    else:  # el partido 15 no está en el modelo: pleno hipotético (Poisson 1,5-1,1) con público = modelo (sin ventaja)
        from scipy.stats import poisson
        cat = lambda l: np.r_[poisson.pmf([0, 1, 2], l), 1 - poisson.cdf(2, l)]  # noqa: E731
        pp = np.outer(cat(1.5), cat(1.1)).ravel(); pq = pp.copy(); hipotetico = True
    L = ["# Sensibilidad del EV (modelo de reparto pari-mutuel)", "",
         f"Jornada {d['jornada']} ({d['temporada']}), modelo {mo}, % de LAE de esa jornada, presupuesto 6 € (8 columnas). Salida del modelo bajo sus supuestos, **no un backtest** (ver `docs/quiniela/ev_pari_mutuel.md`). " + ("El partido 15 de esta jornada no está en el modelo: se usa un Pleno al 15 HIPOTÉTICO (goles Poisson 1,5-1,1) con público igual al modelo, es decir sin ventaja en el Pleno." if hipotetico else "El Pleno al 15 viene del modelo de goles.") + "", "",
         "EV/€ = valor esperado de los premios dividido por el coste. 1,00 = equilibrio; 0,55 sería el retorno medio de la Quiniela.", "",
         "| Apuestas | Bote Especial | Máx. prob. EV/€ | Máx. EV EV/€ | Máx. EV: aporte categorías 10-14 | Máx. EV: aporte Especial |", "|---:|---:|---:|---:|---:|---:|"]
    for T in (3_000_000, 4_000_000, 5_000_000):
        for bote in (0, 2e6, 5e6, 8e6):
            m = evq.ModeloEV(P, q, T, bote=bote, pleno_p=pp, pleno_q=pq, lam_escala=esc)
            mx = 8
            cp = cartera.expand_system(cartera.choose_system_13plus(P, mx)[0]); cp = cp + cartera.best_additional_columns(P, mx - len(cp), set(cp))
            _, ce = evq.sistema_max_ev(m, mx)
            m0 = evq.ModeloEV(P, q, T, bote=bote, lam_escala=esc)   # sin Especial
            e_tot, e_ord = m.ev_exacto(ce), m0.ev_exacto(ce)
            L.append(f"| {T/1e6:.0f} M | {bote/1e6:.0f} M€ | {m.ev_exacto(cp) / (len(cp) * 0.75):.2f} | {e_tot / (len(ce) * 0.75):.2f} | "
                     f"{e_ord / (len(ce) * 0.75):.2f} | {(e_tot - e_ord) / (len(ce) * 0.75):.2f} |")
    L += ["", "Lectura: estas cifras son el EV que calcula el modelo para columnas ELEGIDAS por tener p/q alto, y están sobreestimadas. En el backtest de 62 tarjetas "
          "(`docs/quiniela/backtest_ev.md`) el modelo predecía para las carteras de máximo EV un retorno de 1,13 (10 €), 0,97 (100 €) y 0,64 (1000 €) por euro, y el retorno real fue 0,28, 0,34 y 0,19 "
          "(con la ventaja de elegir entre miles de columnas sobre un p ruidoso: 'maldición del ganador'; y público estimado, no real). "
          "La parte de la Categoría Especial crece con el bote, pero exige acertar los 14 signos y el Pleno al 15 (probabilidad ~1e-6 por columna): es varianza enorme y sensible a que el público no sea independiente. "
          "Conclusión: no hay evidencia de EV positivo; si lo hubiera sería solo con botes grandes, y con una ventaja de p sobre q que hoy no se ha podido validar."]
    out = ROOT / "docs/quiniela/ev_bote.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    main(*sys.argv[1:])
