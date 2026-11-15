"""Elo europeo propio (protocolo, sección 4): un único Elo para toda Europa, cronológico, con ligas nacionales y Champions.

Forma de actualización: la del Elo v2 del proyecto (src/laliga/v2/elo_v2.py): K = 16, multiplicador de margen de goles
ln(|dg|+1)+1, ventaja de local 55 puntos (0 en campo neutral), sin regresión entre temporadas. SIN búsqueda de hiperparámetros.

Estructura: cada club tiene un Elo interno (relativo a su liga) y cada liga un desplazamiento («ancla»):
    Elo efectivo = Elo interno + desplazamiento de su liga.
- Un partido de liga actualiza solo los Elo internos de los dos clubes (el desplazamiento se cancela).
- Un partido europeo entre clubes de ligas distintas actualiza los Elo internos con K completo y además mueve el
  desplazamiento de cada liga una fracción `ancla` de ese cambio. `ancla` es el ÚNICO parámetro ajustado (selección 2009/10-2022/23,
  confirmación 2023/24-2025/26); ancla = 0 significa que las ligas no se conectan entre sí más que por el Elo interno de cada club.
- Los clubes sin liga en Football-Data (noruegos, austríacos, azeríes, checos, eslovacos, ucranianos, y cualquier otro país) forman la pseudo-liga
  «OTRA»: desplazamiento inicial de -60 puntos respecto a las ligas, sin partidos de liga; solo se mueven con sus partidos europeos. Su
  incertidumbre es mayor y se declara (`sin_liga`, nº de partidos europeos).
- Un club que llega nuevo a una liga entra en la media interna de esa liga menos 60 puntos (valor `ofs_nuevo` del Elo v2).
Sin fuga temporal: todos los partidos de la misma fecha se predicen antes de actualizar ninguno.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import config as C

PAIS_DE_LIGA = {**C.LIGAS, "SP1": "ESP"}
OTRA = "OTRA"


@dataclass
class Estado:
    interno: dict = field(default_factory=dict)       # club -> Elo interno
    liga: dict = field(default_factory=dict)          # club -> pseudo-liga (país o OTRA)
    ultima_temp: dict = field(default_factory=dict)   # club -> última temporada de liga en la que jugó
    desplazamiento: dict = field(default_factory=dict)
    n_europeos: dict = field(default_factory=dict)
    n_liga: dict = field(default_factory=dict)
    prepartido: list = field(default_factory=list)    # (fila, elo_efectivo_local, elo_efectivo_visitante) de partidos europeos
    ancla: float = 0.0

    def efectivo(self, club: str) -> float:
        return self.interno[club] + self.desplazamiento[self.liga[club]]

    def sin_liga(self, club: str) -> bool:
        return self.liga.get(club) == OTRA


def _temp_num(t: str) -> int:
    return int(t[:4])


def _media_liga(est: Estado, liga: str, temporada: str) -> float | None:
    y = _temp_num(temporada)
    v = [est.interno[c] for c, l in est.liga.items() if l == liga and est.ultima_temp.get(c, -1) >= y - 1]
    return float(np.mean(v)) if v else None


def _alta(est: Estado, club: str, liga: str | None, temporada: str, inicio: int) -> None:
    """Da de alta un club. `liga` None = sin liga conocida (pseudo-liga OTRA)."""
    if liga is None:
        est.liga[club], est.interno[club] = OTRA, C.ELO_INICIAL
        return
    media = _media_liga(est, liga, temporada)
    nuevo = C.ELO_INICIAL if (_temp_num(temporada) == inicio or media is None) else media - C.ELO_OFS_NUEVO
    est.liga[club], est.interno[club] = liga, nuevo


def regresar_temporada(est: Estado, temporada: str, rho_interno: float, rho_offset: float) -> None:
    """Regresión a la media al empezar una temporada nueva (desviación autorizada 15/11/2026, versión 2 del Elo europeo).

    - Elo interno de cada club con partidos de liga en la temporada anterior: se acerca a la media interna de su liga
      (interno <- media + rho_interno * (interno - media)); los clubes «sin liga» (OTRA) se acercan al nivel inicial.
    - Desplazamiento de cada liga: se acerca a la media de los desplazamientos de las ligas con liga propia
      (OTRA, a su valor inicial). Con rho = 1 no hace nada (versión 1).
    """
    y = _temp_num(temporada)
    if rho_interno != 1.0:
        medias = {l: _media_liga(est, l, temporada) for l in set(PAIS_DE_LIGA.values())}
        for c in list(est.interno):
            l = est.liga[c]
            if l == OTRA:
                est.interno[c] = C.ELO_INICIAL + rho_interno * (est.interno[c] - C.ELO_INICIAL)
            elif est.ultima_temp.get(c, -1) >= y - 1 and medias.get(l) is not None:
                est.interno[c] = medias[l] + rho_interno * (est.interno[c] - medias[l])
    if rho_offset != 1.0:
        propios = [l for l in est.desplazamiento if l != OTRA]
        m = float(np.mean([est.desplazamiento[l] for l in propios]))
        for l in propios:
            est.desplazamiento[l] = m + rho_offset * (est.desplazamiento[l] - m)
        est.desplazamiento[OTRA] = -C.ELO_OFS_SIN_LIGA + rho_offset * (est.desplazamiento[OTRA] + C.ELO_OFS_SIN_LIGA)


def construir(partidos: pd.DataFrame, ancla: float, hasta: pd.Timestamp | None = None, liga_de_club: dict | None = None,
              k: float | None = None, rho_interno: float = 1.0, rho_offset: float = 1.0, margen: bool = True) -> Estado:
    """Recorre cronológicamente `partidos` (columnas fecha, temporada, tipo 'L'/'C', liga, local, visitante, gl, gv, neutral, fila).

    `hasta`: solo se usan los partidos con fecha < hasta (estado «a una fecha de corte»).
    `liga_de_club`: club -> país de su liga (para dar de alta clubes que aparecen antes en la Champions que en su liga).
    Versión 1 (por defecto): k = C.ELO_K, sin regresión entre temporadas, con multiplicador de margen. Versión 2 y candidatos:
    `k`, `rho_interno`, `rho_offset` (regresión a la media al empezar cada temporada, `regresar_temporada`) y `margen` (False = sin multiplicador).
    """
    est = Estado(ancla=ancla)
    est.desplazamiento = {p: 0.0 for p in set(PAIS_DE_LIGA.values())}
    est.desplazamiento[OTRA] = -C.ELO_OFS_SIN_LIGA
    liga_de_club = liga_de_club or {}
    df = partidos if hasta is None else partidos[partidos.fecha < hasta]
    df = df.sort_values(["fecha", "tipo"], kind="stable")
    inicio = _temp_num(df.temporada.iloc[0]) if len(df) else 2008
    K, HFA = (C.ELO_K if k is None else k), C.ELO_HFA
    temp_vista = None
    for fecha, g in df.groupby("fecha", sort=True):
        cola = []
        tg = g.temporada.max()
        if temp_vista is not None and tg > temp_vista and (rho_interno != 1.0 or rho_offset != 1.0):
            regresar_temporada(est, tg, rho_interno, rho_offset)
        temp_vista = tg if temp_vista is None or tg > temp_vista else temp_vista
        for r in g.itertuples(index=False):
            if r.tipo == "L":
                pais = PAIS_DE_LIGA[r.liga]
                for c in (r.local, r.visitante):
                    if c not in est.interno:
                        _alta(est, c, pais, r.temporada, inicio)
                    est.liga[c] = pais   # un club que estaba como «sin liga» y aparece en una liga pasa a ella
                    est.ultima_temp[c] = _temp_num(r.temporada)
            else:
                for c in (r.local, r.visitante):
                    if c not in est.interno:
                        _alta(est, c, liga_de_club.get(c), r.temporada, inicio)
            eh, ea = est.efectivo(r.local), est.efectivo(r.visitante)
            hfa = 0.0 if r.neutral else HFA
            cola.append((r, eh + hfa - ea))
            if r.tipo == "C":
                est.prepartido.append((r.fila, eh, ea))
        for r, diff in cola:
            exp = 1.0 / (1.0 + 10 ** (-diff / 400.0))
            act = 1.0 if r.gl > r.gv else 0.5 if r.gl == r.gv else 0.0
            ch = K * ((math.log(abs(r.gl - r.gv) + 1) + 1) if margen else 1.0) * (act - exp)
            est.interno[r.local] += ch
            est.interno[r.visitante] -= ch
            if r.tipo == "C":
                est.n_europeos[r.local] = est.n_europeos.get(r.local, 0) + 1
                est.n_europeos[r.visitante] = est.n_europeos.get(r.visitante, 0) + 1
                ll, lv = est.liga[r.local], est.liga[r.visitante]
                if ll != lv and ancla:
                    est.desplazamiento[ll] += ancla * ch
                    est.desplazamiento[lv] -= ancla * ch
            else:
                est.n_liga[r.local] = est.n_liga.get(r.local, 0) + 1
                est.n_liga[r.visitante] = est.n_liga.get(r.visitante, 0) + 1
    return est


def tabla_prepartido(est: Estado) -> pd.DataFrame:
    return pd.DataFrame(est.prepartido, columns=["fila", "elo_local", "elo_visitante"]).set_index("fila")


def tabla_actual(est: Estado) -> pd.DataFrame:
    """Un renglón por club: Elo efectivo, interno, liga, partidos de liga y europeos."""
    filas = [{"club": c, "elo": est.efectivo(c), "elo_interno": est.interno[c], "liga": est.liga[c], "sin_liga": est.sin_liga(c),
              "partidos_liga": est.n_liga.get(c, 0), "partidos_europeos": est.n_europeos.get(c, 0)} for c in est.interno]
    return pd.DataFrame(filas).sort_values("elo", ascending=False).reset_index(drop=True)


# ------------------------------------------------------------------ partidos de entrada
def unir_partidos(ligas: pd.DataFrame, espana: pd.DataFrame, champions: pd.DataFrame, wiki: pd.DataFrame | None = None) -> pd.DataFrame:
    """Tabla única cronológica. `fila` indexa la tabla de Champions (para localizar cada partido europeo después)."""
    L = pd.concat([ligas, espana], ignore_index=True)[["fecha", "temporada", "liga", "local", "visitante", "gl", "gv"]]
    L["tipo"], L["neutral"], L["fila"] = "L", False, -1
    ch = champions.copy()
    if wiki is not None and len(wiki):
        w = wiki[wiki.jugado].copy()
        w["temporada"], w["clasificatoria"], w["fase"], w["ronda"], w["ida_vuelta"] = C.TEMPORADA_BD, 0, "liga", "Fase liga", None
        w["neutral"] = False
        ch = pd.concat([ch, w[["temporada", "clasificatoria", "fase", "ronda", "jornada", "ida_vuelta", "fecha", "local", "visitante", "gl", "gv", "neutral"]]],
                       ignore_index=True)
    ch = ch.reset_index(drop=True)
    ch["fila"] = ch.index
    E = ch[["fecha", "temporada", "local", "visitante", "gl", "gv", "neutral", "fila"]].copy()
    E["liga"], E["tipo"] = "CL", "C"
    return pd.concat([L, E], ignore_index=True), ch
