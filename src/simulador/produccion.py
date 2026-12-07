"""Construcción de las ligas con los datos actuales de la BD (producción)."""
from __future__ import annotations

import hashlib
import itertools

import numpy as np
import pandas as pd

from . import datos
from . import probabilidades as pr
from .config import TEMPORADA, TEMPORADA_BD
from .liga import Liga, rho_division, validar_division


def pares_ordenados(equipos: list) -> pd.DataFrame:
    return pd.DataFrame([{"local_id": a, "visitante_id": b} for a, b in itertools.permutations(equipos, 2)])


def pendientes_a_fecha(total: pd.DataFrame, jug: pd.DataFrame) -> pd.DataFrame:
    """Partidos del calendario que no se habían jugado a la fecha de corte (mismas columnas que la vista partidos_pendientes)."""
    jugados = set(zip(jug.local_id, jug.visitante_id))
    pend = total[[(a, b) not in jugados for a, b in zip(total.local_id, total.visitante_id)]].copy()
    pend = pend.assign(hora_utc=None, estado="pendiente", fuente="calendario")
    return pend[["jornada", "fecha", "hora_utc", "local_id", "visitante_id", "estado", "fuente"]].sort_values(
        ["jornada", "fecha", "local_id"]).reset_index(drop=True)


def aplicar_supuestos(jug: pd.DataFrame, pend: pd.DataFrame, supuestos: list) -> tuple[pd.DataFrame, pd.DataFrame, list]:
    """Pasa de pendientes a jugados los partidos supuestos. Devuelve también los que no estaban pendientes."""
    marcador = {(a, b): (gl, gv) for a, b, gl, gv in supuestos}
    es = pd.Series([(a, b) in marcador for a, b in zip(pend.local_id, pend.visitante_id)], index=pend.index, dtype=bool)
    mov = pend[es]
    claves = list(zip(mov.local_id, mov.visitante_id))
    nuevos = pd.DataFrame({"fecha": mov.fecha.to_numpy(), "hora": None, "local_id": mov.local_id.to_numpy(),
                           "visitante_id": mov.visitante_id.to_numpy(), "gl": [marcador[c][0] for c in claves],
                           "gv": [marcador[c][1] for c in claves], "jornada_aprox": mov.jornada.to_numpy()})
    if len(nuevos):
        jug = pd.concat([jug, nuevos], ignore_index=True).sort_values(["fecha", "local_id"]).reset_index(drop=True)
    return jug, pend[~es].reset_index(drop=True), [c for c in marcador if c not in claves]


def construir(con, division: str, con_playoff: bool = True, hasta_fecha: str | None = None,
              supuestos: list | None = None) -> tuple[Liga, dict]:
    """Liga con los datos de la BD. Con `hasta_fecha` (AAAA-MM-DD) reconstruye la situación al final de ese día: solo los
    resultados con fecha <= hasta_fecha, el modelo v2 con el estado de entonces y solo las cuotas capturadas antes.
    `supuestos`: [(local_id, visitante_id, gl, gv)] de partidos pendientes que se tratan como jugados (calculadora); no se guardan."""
    jug = datos.jugados(con, division, TEMPORADA_BD, hasta_fecha)
    total = datos.calendario_total(con, division, TEMPORADA_BD)
    pend = datos.pendientes(con, division, TEMPORADA_BD) if hasta_fecha is None else pendientes_a_fecha(total, jug)
    if jug.empty and pend.empty:
        raise RuntimeError(f"La BD no tiene partidos de {division} {TEMPORADA_BD}.")
    equipos = datos.equipos_de(jug, pend)
    ignorados = []
    if supuestos:
        jug, pend, ignorados = aplicar_supuestos(jug, pend, supuestos)
    validar_division(division, len(equipos))
    avisos = [f"{division}: {a} - {b} no está entre los pendientes de la base de datos (¿ya tiene resultado real?); no se aplica tu supuesto."
              for a, b in ignorados]
    if len(jug) + len(pend) != len(total):
        avisos.append(f"{division}: jugados ({len(jug)}) + pendientes ({len(pend)}) != calendario ({len(total)}).")
    hist = pr.historico_modelo(jug, division, TEMPORADA)
    if hasta_fecha is not None:
        corte = pd.Timestamp(hasta_fecha) + pd.Timedelta(days=1)
        hist = hist[hist.kickoff < corte].reset_index(drop=True)
    else:
        corte = pd.Timestamp(jug.fecha.max() if len(jug) else pend.fecha.min()) + pd.Timedelta(days=1)
    claves_hist = set(hist.home_key) | set(hist.away_key)
    nuevos = [e for e in equipos if pr.clave_equipo(e) not in claves_hist]
    if nuevos:
        avisos.append(f"{division}: equipos sin histórico en el modelo (Elo inicial): {', '.join(nuevos)}.")
    filas = pend[["local_id", "visitante_id"]].assign(division=division)
    pares = pares_ordenados(equipos).assign(division=division) if (division == "SP2" and con_playoff) else None
    if pares is not None:
        # una sola llamada con todos los pares ordenados: contiene los partidos pendientes (cada par local-visitante es único)
        pv2_all = pr.p_v2(hist, pares.reset_index(drop=True), TEMPORADA, corte)
        pv2_all.index = pd.MultiIndex.from_frame(pares[["local_id", "visitante_id"]].reset_index(drop=True))
        pv2_pend = pv2_all.loc[list(zip(filas.local_id, filas.visitante_id))].reset_index(drop=True)
    else:
        pv2_pend = pr.p_v2(hist, filas.reset_index(drop=True), TEMPORADA, corte).reset_index(drop=True)
    cuotas = pr.cuotas_pendientes(filas.reset_index(drop=True), hist, hasta=corte if hasta_fecha is not None else None)
    p, fuente = pr.combinar(pv2_pend, cuotas)
    pend = pend.copy().reset_index(drop=True).rename(columns={"fuente": "fuente_calendario"})
    pend[["p1", "pX", "p2"]] = p
    pend["fuente"] = fuente
    pend["p_v2_1"], pend["p_v2_X"], pend["p_v2_2"] = pv2_pend.p1, pv2_pend.pX, pv2_pend.p2
    pend["cuota_avg"] = [cuotas[i]["avg"] if i in cuotas else None for i in range(len(pend))]
    pend["cuota_captura_utc"] = [cuotas[i]["captura_utc"] if i in cuotas else None for i in range(len(pend))]
    pares_p = None
    if pares is not None:
        pp = pares[["local_id", "visitante_id"]].reset_index(drop=True)
        pp[["p1", "pX", "p2"]] = pv2_all[["p1", "pX", "p2"]].to_numpy()
        pares_p = pp
    liga = Liga(division, equipos, jug[["local_id", "visitante_id", "gl", "gv"]], pend, rho_division(division), pares_p)
    liga.jug_info = jug   # solo presentación (fecha, jornada) para el Excel; no interviene en la simulación
    if len(jug) and hasta_fecha is None:
        dias = (pd.Timestamp.now().normalize() - pd.Timestamp(jug.fecha.max())).days
        if dias > 7:
            avisos.append(f"{division}: el último resultado de la BD es del {jug.fecha.max()} (hace {dias} días); actualiza los CSV de Football-Data y la BD.")
    if liga.error_lambda > 1e-6:
        avisos.append(f"{division}: la calibración de las tasas Poisson no reproduce algún p(1X2) (error máx. {liga.error_lambda:.2e}).")
    h = hashlib.sha256()
    h.update(jug.to_csv(index=False).encode())
    h.update(pend[["jornada", "fecha", "local_id", "visitante_id", "p1", "pX", "p2", "fuente"]].round(10).to_csv(index=False).encode())
    meta = {"division": division, "n_equipos": len(equipos), "jugados": int(len(jug)), "pendientes": int(len(pend)),
            "fuentes_p": {k: int(v) for k, v in pend.fuente.value_counts().items()}, "corte_modelo": str(corte), "hasta_fecha": hasta_fecha,
            "ultimo_resultado": str(jug.fecha.max()) if len(jug) else None, "rho_dc": liga.rho,
            "error_max_calibracion_lambda": liga.error_lambda, "huella_entradas": h.hexdigest()[:16], "avisos": avisos}
    return liga, meta
