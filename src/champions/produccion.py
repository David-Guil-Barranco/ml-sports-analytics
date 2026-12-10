"""Construcción del torneo 2026/27 con los datos actuales (Wikipedia + BD + ligas nacionales) y simulación de producción."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from . import config as C
from . import datos as D
from . import descarga as DS
from . import elo as E
from . import entrenar as T
from . import modelo_partido as M
from . import torneo as TO
from . import wikipedia as W


def elo_club(est: E.Estado, club: str) -> tuple[float, bool]:
    """(Elo efectivo, sin_liga). Un club sin ningún partido en la historia parte del nivel de «sin liga»."""
    if club in est.interno:
        return est.efectivo(club), est.sin_liga(club)
    return C.ELO_INICIAL + est.desplazamiento[E.OTRA], True


def theta_para(ch: pd.DataFrame, antes_de: str | None = None) -> np.ndarray:
    """Ajuste de p(1X2) con los partidos europeos (no neutrales) anteriores a la temporada `antes_de` (None = todos)."""
    aj = ch if antes_de is None else ch[ch.temporada < antes_de]
    aj = aj[~aj.neutral]
    return M.ajustar(aj.d.to_numpy(), aj.y.to_numpy())


def construir(sin_red: bool = False, con=None, supuestos: list | None = None, hasta_fecha: str | None = None) -> dict:
    """Todo lo necesario para simular y presentar la Champions 2026/27. Falla con mensajes claros (alias, parser, datos).
    `hasta_fecha` (AAAA-MM-DD): reconstruye la situación al final de ese día (resultados y Elo solo hasta entonces; el resto, pendientes).
    `supuestos`: [(local, visitante, gl, gv)] de partidos pendientes que se tratan como jugados (calculadora); no se guardan."""
    con = con or D.conectar()
    alias = D.cargar_alias()
    texto, info_wiki = DS.descargar_wikipedia(sin_red=sin_red)
    eqs = W.equipos(texto)
    pts = W.partidos(texto)
    problemas = W.validar(eqs, pts)
    if problemas:
        raise W.ErrorWikipedia("La página de Wikipedia no es coherente: " + " ".join(problemas))
    mapa = D.resolver_clubes(eqs, alias, con)
    falta = D.resolver_partidos_wiki(pts, mapa)
    if falta:
        raise D.ErrorAlias("Partidos con clubes que no están en la lista de equipos: " + ", ".join(falta))
    wiki_df = D.wiki_a_dataframe(pts, mapa)
    if hasta_fecha is not None:
        despues = wiki_df.fecha > pd.Timestamp(hasta_fecha)
        wiki_df.loc[despues, "jugado"] = False
        wiki_df.loc[despues, ["gl", "gv"]] = None
    ignorados = []
    for local, visit, gl, gv in supuestos or []:
        fila = (wiki_df.local == local) & (wiki_df.visitante == visit) & ~wiki_df.jugado.astype(bool)
        if not fila.any():
            ignorados.append((local, visit))
            continue
        wiki_df.loc[fila, ["gl", "gv"]] = gl, gv
        wiki_df.loc[fila, "jugado"] = True
    ent = T.cargar_entrada(con, alias, wiki_df, hasta=hasta_fecha)
    ancla = T.cargar_ancla()
    est = E.construir(ent.partidos, ancla, liga_de_club=ent.liga_de_club)
    ch = T.tabla_evaluacion(ent, est)
    theta = theta_para(ch)
    clubes = [mapa[e["enlace"]] for e in eqs]
    idx = {c: i for i, c in enumerate(clubes)}
    elo, sin_liga = zip(*[elo_club(est, c) for c in clubes])
    jug = wiki_df[wiki_df.jugado]
    pen = wiki_df[~wiki_df.jugado]
    jugados = np.array([[idx[r.local], idx[r.visitante], int(r.gl), int(r.gv)] for r in jug.itertuples()]).reshape(-1, 4)
    pendientes = np.array([[idx[r.local], idx[r.visitante]] for r in pen.itertuples()]).reshape(-1, 2)
    t = TO.preparar(clubes, np.array(elo), theta, jugados, pendientes)
    h = hashlib.sha256()
    h.update(wiki_df.to_csv(index=False).encode())
    h.update(np.round(t.elo, 6).tobytes())
    h.update(np.round(theta, 8).tobytes())
    meta = {
        "equipos": [{"enlace": e["enlace"], "nombre_wikipedia": e["nombre"], "pais": e["pais"], "bote": e["bote"], "clave": mapa[e["enlace"]],
                     "elo": float(elo[i]), "sin_liga": bool(sin_liga[i]), "partidos_europeos": int(est.n_europeos.get(mapa[e["enlace"]], 0)),
                     "partidos_liga": int(est.n_liga.get(mapa[e["enlace"]], 0))} for i, e in enumerate(eqs)],
        "ancla": ancla, "theta": [float(x) for x in theta], "rho_dc": t.rho, "jugados": int(len(jug)), "pendientes": int(len(pen)),
        "jornadas_jugadas": int(jug.jornada.max()) if len(jug) else 0,
        "ultimo_resultado": str(jug.fecha.max().date()) if len(jug) else None, "wikipedia": info_wiki,
        "error_max_calibracion_lambda": t.error_lambda, "huella_entradas": h.hexdigest()[:16],
        "ultimo_partido_ligas": str(ent.partidos[ent.partidos.tipo == "L"].fecha.max().date()),
    }
    return {"ignorados": ignorados, "torneo": t, "meta": meta, "wiki_df": wiki_df, "estado_elo": est, "ent": ent, "equipos": eqs, "mapa": mapa}


def simular(prod: dict, n_sims: int, semilla: int) -> dict:
    res = TO.simular(prod["torneo"], n_sims, semilla)
    res["semilla"] = semilla
    return res
