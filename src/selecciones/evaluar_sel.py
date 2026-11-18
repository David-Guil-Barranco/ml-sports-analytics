"""Evaluación del Elo de selecciones según docs/protocolo_elo_selecciones.md.

Fases (cada una reanudable y con salidas en data/selecciones/):
  seleccion     rejilla en 2010-2019 (ordinal ajustado con 1990-2009); guarda la configuración elegida.
  confirmacion  2021-2026, UNA sola vez (se bloquea con data/selecciones/confirmacion.lock); ordinal reajustado con 1990-2019.
Uso: python -I src/selecciones/evaluar_sel.py seleccion | confirmacion
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import elo_sel as es  # noqa: E402

SAL = es.ROOT / "data/selecciones"
SEL_ANIOS = (2010, 2019)
ENT_ANIOS = (1990, 2009)
CONF_ANIOS = (2021, 2026)
REJILLA = {"escala_k": (0.5, 0.75, 1.0), "ventaja_local": (60.0, 100.0, 140.0), "regresion": (0.0, 0.1)}
REF_ELO_PLANO = es.ParamsElo(ventaja_local=100.0, regresion=0.0, margen=False, k_plano=20.0)


def _mask(d, a, b):
    return ((d.anio >= a) & (d.anio <= b)).to_numpy()


def frecuencias_walk_forward(d: pd.DataFrame, evaluar: np.ndarray, ventana: int = 20) -> np.ndarray:
    """Referencia: frecuencias 1/X/2 de los `ventana` años anteriores, por separado en campo neutral y no neutral."""
    P = np.zeros((len(d), 3))
    for anio in sorted(d.loc[evaluar, "anio"].unique()):
        previo = d[(d.anio < anio) & (d.anio >= anio - ventana)]
        for neutral in (False, True):
            f = previo[previo.neutral == neutral].y.value_counts(normalize=True).reindex([0, 1, 2]).fillna(1 / 3).to_numpy()
            idx = ((d.anio == anio) & (d.neutral == neutral)).to_numpy()
            P[idx] = f
    return P


def bootstrap_anios(delta_por_anio: np.ndarray, n: int = 10000, semilla: int = 0) -> tuple[float, float]:
    rng = np.random.default_rng(semilla)
    m = np.array([rng.choice(delta_por_anio, len(delta_por_anio)).mean() for _ in range(n)])
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def por_anio(d, P, mascara) -> pd.Series:
    sub = d[mascara]
    ll = -np.log(P[mascara][np.arange(mascara.sum()), sub.y.to_numpy()])
    return pd.Series(ll, index=sub.index).groupby(sub.anio).mean()


def seleccion(d: pd.DataFrame) -> dict:
    ent, sel = _mask(d, *ENT_ANIOS), _mask(d, *SEL_ANIOS)
    y = d.y.to_numpy()
    filas = []
    for k, h, rg in itertools.product(*REJILLA.values()):
        p = es.ParamsElo(escala_k=k, ventaja_local=h, regresion=rg)
        dr, _ = es.construir(d, p)
        beta, c = es.ajustar_ordinal(dr[ent], y[ent])
        ll = es.log_loss(es.probs_ordinal(dr[sel], beta, c), y[sel])
        filas.append({"escala_k": k, "ventaja_local": h, "regresion": rg, "beta": beta, "c": c, "log_loss_sel": ll})
    tab = pd.DataFrame(filas).sort_values("log_loss_sel").reset_index(drop=True)
    # referencias en la selección
    dr0, _ = es.construir(d, REF_ELO_PLANO)
    b0, c0 = es.ajustar_ordinal(dr0[ent], y[ent])
    ll_plano = es.log_loss(es.probs_ordinal(dr0[sel], b0, c0), y[sel])
    ll_frec = es.log_loss(frecuencias_walk_forward(d, sel)[sel], y[sel])
    mejor = tab.iloc[0].to_dict()
    SAL.mkdir(parents=True, exist_ok=True)
    tab.to_csv(SAL / "seleccion_rejilla.csv", index=False)
    res = {"elegida": mejor, "log_loss_elo_plano_sel": ll_plano, "log_loss_frecuencias_sel": ll_frec,
           "partidos_sel": int(sel.sum())}
    (SAL / "seleccion.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return res


def confirmacion(d: pd.DataFrame) -> dict:
    lock = SAL / "confirmacion.lock"
    if lock.exists():
        raise SystemExit("La confirmación ya se ejecutó (confirmacion.lock). No se repite: ver data/selecciones/confirmacion.json.")
    SAL.mkdir(parents=True, exist_ok=True)
    lock.write_text("ejecutada una vez; no borrar", encoding="utf-8")
    sel = json.loads((SAL / "seleccion.json").read_text(encoding="utf-8"))["elegida"]
    ent = _mask(d, ENT_ANIOS[0], SEL_ANIOS[1])           # 1990-2019 para reajustar el ordinal
    conf = _mask(d, *CONF_ANIOS)
    y = d.y.to_numpy()
    p = es.ParamsElo(escala_k=sel["escala_k"], ventaja_local=sel["ventaja_local"], regresion=sel["regresion"])
    dr, _ = es.construir(d, p)
    b, c = es.ajustar_ordinal(dr[ent], y[ent])
    P_mod = es.probs_ordinal(dr, b, c)
    dr0, _ = es.construir(d, REF_ELO_PLANO)
    b0, c0 = es.ajustar_ordinal(dr0[ent], y[ent])
    P_plano = es.probs_ordinal(dr0, b0, c0)
    P_frec = frecuencias_walk_forward(d, conf)
    s_mod, s_plano, s_frec = (por_anio(d, P, conf) for P in (P_mod, P_plano, P_frec))
    medias = {"modelo": float(s_mod.mean()), "elo_plano": float(s_plano.mean()), "frecuencias": float(s_frec.mean())}
    mejor_ref = "elo_plano" if medias["elo_plano"] <= medias["frecuencias"] else "frecuencias"
    s_ref = {"elo_plano": s_plano, "frecuencias": s_frec}[mejor_ref]
    delta = (s_mod - s_ref)
    lo, hi = bootstrap_anios(delta.to_numpy())
    # subconjunto: las 60 selecciones con más partidos en 2000-2019
    cuenta = pd.concat([d[_mask(d, 2000, 2019)].home_team, d[_mask(d, 2000, 2019)].away_team]).value_counts()
    top = set(cuenta.index[:60])
    sub = conf & d.home_team.isin(top).to_numpy() & d.away_team.isin(top).to_numpy()
    sub_res = {k: float(por_anio(d, P, sub).mean()) for k, P in (("modelo", P_mod), ("elo_plano", P_plano), ("frecuencias", P_frec))}
    acierto = float((P_mod[conf].argmax(1) == y[conf]).mean())
    res = {"configuracion": sel, "beta": b, "c": c, "partidos_confirmacion": int(conf.sum()), "medias_log_loss": medias,
           "mejor_referencia": mejor_ref, "delta_medio": float(delta.mean()), "ic95_delta": [lo, hi],
           "anios_mejora": int((delta < 0).sum()), "anios": int(len(delta)),
           "delta_por_anio": {int(k): float(v) for k, v in delta.items()},
           "top60_log_loss": sub_res, "top60_partidos": int(sub.sum()), "acierto_modelo": acierto,
           "cumple_criterio": bool(delta.mean() < 0 and hi < 0 and (delta < 0).sum() >= 4)}
    (SAL / "confirmacion.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return res


def informe() -> Path:
    """Escribe docs/selecciones/informe_elo_selecciones.md a partir de las salidas (no se edita a mano)."""
    sel = json.loads((SAL / "seleccion.json").read_text(encoding="utf-8"))
    cf = json.loads((SAL / "confirmacion.json").read_text(encoding="utf-8"))
    e, m = sel["elegida"], cf["medias_log_loss"]
    filas = "\n".join(f"| {a} | {v:+.4f} |" for a, v in cf["delta_por_anio"].items())
    t = cf["top60_log_loss"]
    txt = f"""# Informe: Elo de selecciones (generado por `src/selecciones/evaluar_sel.py informe`)

Protocolo: `docs/protocolo_elo_selecciones.md`. Datos: `martj42/international_results` (CC0), hasta 17/11/2026.

## Selección (2010-2019, {sel['partidos_sel']} partidos)
Configuración elegida (rejilla del protocolo): escala K {e['escala_k']}, ventaja local {e['ventaja_local']:.0f}, regresión {e['regresion']}.
La elegida está en el **borde** de la rejilla (escala K máxima); la rejilla no se amplió tras verlo.
Log loss en selección: modelo {e['log_loss_sel']:.4f}, Elo simple {sel['log_loss_elo_plano_sel']:.4f}, frecuencias {sel['log_loss_frecuencias_sel']:.4f}.

## Confirmación ciega (2021-2026, {cf['partidos_confirmacion']} partidos; 2026 incompleto), ejecutada una vez
Log loss medio por año: modelo **{m['modelo']:.4f}**, Elo simple {m['elo_plano']:.4f}, frecuencias {m['frecuencias']:.4f}.
Mejor referencia: `{cf['mejor_referencia']}`. Δ medio {cf['delta_medio']:+.4f}, IC95 % por años [{cf['ic95_delta'][0]:+.4f}, {cf['ic95_delta'][1]:+.4f}], mejora en {cf['anios_mejora']}/{cf['anios']} años.
Acierto del modelo: {cf['acierto_modelo']:.3f} (solo informativo).

| Año | Δ log loss (modelo - referencia) |
|---|---|
{filas}

**Criterio del protocolo: {'CUMPLE' if cf['cumple_criterio'] else 'NO cumple'}.**

## Subconjunto: las 60 selecciones con más partidos ({cf['top60_partidos']} partidos)
Modelo {t['modelo']:.4f}, Elo simple {t['elo_plano']:.4f}, frecuencias {t['frecuencias']:.4f}.
La ventaja sobre el Elo simple se reduce mucho entre selecciones habituales (la de la Quiniela), aunque sigue siendo claramente mejor que las frecuencias.

## Limitaciones
- **No se ha comparado con el % del público de LAE**, que es lo que se usa hoy para estos partidos: casar los nombres de la Quiniela con los del conjunto exige una tabla de alias que no existe. Que el modelo supere a las frecuencias no demuestra que supere al público.
- Elo de solo resultados: no ve alineaciones ni bajas (relevante en amistosos).
- 2026 llega solo hasta el 17/11.
"""
    out = es.ROOT / "docs/selecciones/informe_elo_selecciones.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(txt, encoding="utf-8")
    return out


def main() -> int:
    fase = sys.argv[1] if len(sys.argv) > 1 else ""
    d = es.cargar()
    if fase == "seleccion":
        print(json.dumps(seleccion(d), indent=2))
    elif fase == "confirmacion":
        print(json.dumps(confirmacion(d), indent=2))
    elif fase == "informe":
        print(informe())
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
