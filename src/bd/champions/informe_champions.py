"""Genera docs/bd/cobertura_champions.md a partir de la BD (todos los números salen de consultas; nada a mano).

Uso: python src/bd/champions/informe_champions.py   (lo llama también cargar_champions.py)
"""
from __future__ import annotations

import difflib
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import cargar_champions as cc  # noqa: E402

RAIZ = cc.RAIZ
SALIDA = RAIZ / "docs" / "bd" / "cobertura_champions.md"


def md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lineas = ["| " + " | ".join(map(str, cols)) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for fila in df.itertuples(index=False):
        lineas.append("| " + " | ".join("" if pd.isna(v) else (f"{v:.0f}" if isinstance(v, float) and v == int(v) else str(v)) for v in fila) + " |")
    return "\n".join(lineas)


def lista(items: list[str], vacio: str) -> str:
    return "\n".join(f"- {i}" for i in items) if items else f"- {vacio}"


def posibles_duplicados(clubes: pd.DataFrame) -> list[str]:
    """Pares de clubes del mismo país con nombres muy parecidos (revisión manual en alias_clubes.json)."""
    out = []
    for pais, g in clubes.groupby("pais"):
        filas = list(g.itertuples(index=False))
        for i, a in enumerate(filas):
            for b in filas[i + 1:]:
                na, nb = a.clave.split("|")[0].lower(), b.clave.split("|")[0].lower()
                ta, tb = set(na.split()), set(nb.split())
                if difflib.SequenceMatcher(None, na, nb).ratio() >= 0.8 or (ta and tb and (ta <= tb or tb <= ta)):
                    out.append(f"{pais}: «{a.nombre}» ({a.clave}) y «{b.nombre}» ({b.clave})")
    return out


def generar(ruta_bd: Path = cc.RUTA_BD, salida: Path = SALIDA) -> Path:
    con = sqlite3.connect(ruta_bd)
    q1 = lambda s: con.execute(s).fetchone()[0]  # noqa: E731
    df = lambda s: pd.read_sql_query(s, con)  # noqa: E731
    out = ["# Cobertura de la Champions League en la base de datos local (fase 2)", "",
           "Informe generado por `src/bd/champions/informe_champions.py` (no editar a mano). Base: `data/bd/futbol.sqlite`; "
           "se recrea con `python src/bd/champions/cargar_champions.py` (después de `python src/bd/cargar.py`, que reconstruye la BD "
           "entera y borra estas tablas).", "",
           "## Resumen", ""]
    res = df("""SELECT CASE clasificatoria WHEN 0 THEN 'fase principal' ELSE 'clasificatoria' END AS ambito,
                       COUNT(*) AS partidos, COUNT(DISTINCT temporada) AS temporadas, MIN(temporada) AS primera,
                       MAX(temporada) AS ultima, MIN(fecha) AS desde, MAX(fecha) AS hasta
                FROM champions_partidos GROUP BY clasificatoria ORDER BY clasificatoria""")
    out += [md(res), "",
            f"- Clubes: {q1('SELECT COUNT(*) FROM champions_clubes')} ({q1('SELECT COUNT(DISTINCT pais) FROM champions_clubes')} países); "
            f"españoles: {q1("SELECT COUNT(*) FROM champions_clubes WHERE pais='ESP'")}; "
            f"enlazados con `equipos`: {q1('SELECT COUNT(*) FROM champions_clubes WHERE equipo_id IS NOT NULL')}.",
            f"- Fuentes y licencia: {', '.join(r[0] + ' (' + str(r[1]) + ' partidos)' for r in con.execute('SELECT fuente, COUNT(*) FROM champions_partidos GROUP BY fuente'))}. "
            f"Licencia registrada en cada partido: {q1('SELECT licencia FROM champions_partidos LIMIT 1')}.",
            "- `goles_*` es el marcador a los 90 minutos; la prórroga guarda el marcador total tras ella y los penaltis la tanda.",
            "- `local` es el primer club citado por la fuente: en las finales (campo neutral) no implica sede.", ""]

    out += ["## Partidos de la fase principal por temporada frente a lo esperado", "",
            "Esperado según el formato de la época (justificación en la tabla siguiente).", ""]
    t = df("""SELECT temporada,
                     SUM(clasificatoria = 0) AS partidos,
                     SUM(clasificatoria = 1) AS clasificatoria,
                     GROUP_CONCAT(DISTINCT CASE WHEN clasificatoria = 0 THEN fuente END) AS fuente_principal
              FROM champions_partidos GROUP BY temporada ORDER BY temporada""")
    esp = [cc.esperado(x) for x in t["temporada"]]
    t["esperado"] = [e[0] for e in esp]
    t["diferencia"] = t["partidos"] - t["esperado"]
    t["fuente_principal"] = t["fuente_principal"].str.split("/").str[0]
    out += [md(t[["temporada", "partidos", "esperado", "diferencia", "clasificatoria", "fuente_principal"]]), "",
            "### Discrepancias de totales", "",
            lista([f"{r.temporada}: {r.partidos} frente a {r.esperado}" for r in t.itertuples() if r.diferencia != 0],
                  "ninguna: todas las temporadas cuadran con el formato esperado."), "",
            "### Formatos esperados", ""]
    bloques: dict[tuple[int, str], list[str]] = {}
    for tt, (n, d) in zip(t["temporada"], esp):
        bloques.setdefault((n, d), []).append(tt)
    todas = list(t["temporada"])

    def etiqueta(v: list[str]) -> str:
        if len(v) == 1:
            return v[0]
        fuera = [x for x in todas[todas.index(v[0]):todas.index(v[-1]) + 1] if x not in v]
        return f"{v[0]} a {v[-1]}" + (f" (salvo {', '.join(fuera)})" if fuera else "")

    out += [md(pd.DataFrame([{"temporadas": etiqueta(v), "n_temporadas": len(v), "partidos": n, "composicion": d}
                             for (n, d), v in bloques.items()])), ""]

    out += ["### Cobertura de la clasificatoria", "",
            f"- Temporadas con clasificatoria: {q1('SELECT COUNT(DISTINCT temporada) FROM champions_partidos WHERE clasificatoria=1')} de "
            f"{q1('SELECT COUNT(DISTINCT temporada) FROM champions_partidos')}.",
            "- Sin clasificatoria: " + ", ".join(r[0] for r in con.execute(
                "SELECT DISTINCT temporada FROM champions_partidos WHERE temporada NOT IN "
                "(SELECT temporada FROM champions_partidos WHERE clasificatoria=1) ORDER BY 1")) +
            " (ninguna de las dos fuentes la trae en esas temporadas; footballcsv llega hasta 2015-16 y openfootball solo la publica desde 2024-25).",
            "- Los descansos (HT) de la clasificatoria de footballcsv son siempre 0-0 en la fuente (relleno): no se cargan (quedan NULL).",
            f"- Partidos con descanso NULL: {q1('SELECT COUNT(*) FROM champions_partidos WHERE goles_ht_local IS NULL AND clasificatoria=0')} de la fase principal "
            f"(openfootball no da el descanso en algunos partidos).", ""]

    out += ["## Clubes", "",
            "Clave = nombre normalizado + país (`real madrid|ESP`); los españoles con equivalente en `equipos` usan su clave interna "
            "(`Ath Madrid|ESP`) y `equipo_id`. Los alias están en `src/bd/champions/alias_clubes.json`.", ""]
    es = df("""SELECT c.clave, c.nombre, c.equipo_id,
                      (SELECT COUNT(*) FROM champions_partidos p WHERE p.local_id=c.clave OR p.visitante_id=c.clave) AS partidos,
                      (SELECT MIN(temporada) FROM champions_partidos p WHERE p.local_id=c.clave OR p.visitante_id=c.clave) AS primera,
                      (SELECT MAX(temporada) FROM champions_partidos p WHERE p.local_id=c.clave OR p.visitante_id=c.clave) AS ultima
               FROM champions_clubes c WHERE c.pais='ESP' ORDER BY partidos DESC""")
    out += ["### Clubes españoles", "", md(es), "",
            "Clubes españoles sin equivalente en `equipos` (creados solo en `champions_clubes`): "
            + (", ".join(es[es.equipo_id.isna()].nombre) if es.equipo_id.isna().any() else "ninguno (todos existen en `equipos`).") , ""]
    por_temp = df("""SELECT temporada, COUNT(*) AS partidos_con_club_espanol
                     FROM champions_partidos p JOIN champions_clubes cl ON cl.clave=p.local_id JOIN champions_clubes cv ON cv.clave=p.visitante_id
                     WHERE p.clasificatoria=0 AND (cl.pais='ESP' OR cv.pais='ESP') GROUP BY temporada ORDER BY temporada""")
    clubes_es = df("""SELECT temporada, COUNT(DISTINCT clave) AS clubes_espanoles FROM (
                        SELECT temporada, local_id AS clave FROM champions_partidos WHERE clasificatoria=0
                        UNION SELECT temporada, visitante_id FROM champions_partidos WHERE clasificatoria=0)
                      JOIN champions_clubes USING (clave) WHERE pais='ESP' GROUP BY temporada""")
    pt = por_temp[["temporada", "partidos_con_club_espanol"]].merge(clubes_es, on="temporada")
    out += ["### Presencia española por temporada (fase principal)", "", md(pt), ""]

    out += ["## Contraste entre fuentes (solape 2011-12 a 2015-16, fase principal)", "",
            "Se empareja cada partido de openfootball (fuente cargada) con el de footballcsv por clubes y fecha (±1 día, "
            "admitiendo local y visitante invertidos) y se comparan FT, descanso, prórroga y penaltis.", ""]
    ct = df("SELECT estado, COUNT(*) AS partidos FROM champions_contraste GROUP BY estado ORDER BY partidos DESC")
    out += [md(ct), "",
            "`coincide_sin_ht`: todo coincide salvo que openfootball no trae descanso (footballcsv sí). "
            f"Total contrastado: {q1('SELECT COUNT(*) FROM champions_contraste')}; partidos del solape en la BD: "
            f"{q1(f"SELECT COUNT(*) FROM champions_partidos WHERE clasificatoria=0 AND temporada BETWEEN '{cc.SOLAPE[0]}' AND '{cc.SOLAPE[1]}'")}.", "",
            "### Discrepancias y partidos sin pareja (todos)", ""]
    dis = df("""SELECT c.temporada, c.fecha, a.nombre AS local, b.nombre AS visitante, c.estado, c.detalle
                FROM champions_contraste c JOIN champions_clubes a ON a.clave=c.local_id JOIN champions_clubes b ON b.clave=c.visitante_id
                WHERE c.estado NOT IN ('coincide','coincide_sin_ht') ORDER BY c.temporada, c.fecha""")
    out += [md(dis) if len(dis) else "- ninguna.", "",
            "### Partidos con local y visitante invertidos entre fuentes", ""]
    inv = df("""SELECT c.temporada, c.fecha, a.nombre AS local_openfootball, b.nombre AS visitante_openfootball, c.estado
                FROM champions_contraste c JOIN champions_clubes a ON a.clave=c.local_id JOIN champions_clubes b ON b.clave=c.visitante_id
                WHERE c.detalle LIKE '%invertidos%' ORDER BY c.temporada""")
    out += [md(inv) if len(inv) else "- ninguno.", ""]

    out += ["## Comprobaciones de integridad", "",
            f"- Duplicados (temporada, ámbito, ronda, fecha, local, visitante): "
            f"{q1('SELECT COUNT(*) FROM (SELECT 1 FROM champions_partidos GROUP BY temporada, clasificatoria, ronda, fecha, local_id, visitante_id HAVING COUNT(*)>1)')}",
            f"- Partidos con un club sin clave en `champions_clubes`: "
            f"{q1('SELECT COUNT(*) FROM champions_partidos WHERE local_id NOT IN (SELECT clave FROM champions_clubes) OR visitante_id NOT IN (SELECT clave FROM champions_clubes)')}",
            f"- Clubes sin ningún partido: "
            f"{q1('SELECT COUNT(*) FROM champions_clubes c WHERE NOT EXISTS (SELECT 1 FROM champions_partidos p WHERE p.local_id=c.clave OR p.visitante_id=c.clave)')}",
            f"- Clubes españoles con `equipo_id` que no existe en `equipos`: "
            f"{q1('SELECT COUNT(*) FROM champions_clubes WHERE equipo_id IS NOT NULL AND equipo_id NOT IN (SELECT id FROM equipos)')}",
            f"- Descanso mayor que el marcador final: "
            f"{q1('SELECT COUNT(*) FROM champions_partidos WHERE goles_ht_local>goles_local OR goles_ht_visitante>goles_visitante')}",
            f"- Prórroga con menos goles que el marcador a 90 minutos: "
            f"{q1('SELECT COUNT(*) FROM champions_partidos WHERE prorroga_local<goles_local OR prorroga_visitante<goles_visitante')}",
            f"- Penaltis sin prórroga registrada, o con tanda empatada: "
            f"{q1('SELECT COUNT(*) FROM champions_partidos WHERE penaltis_local IS NOT NULL AND (prorroga_local IS NULL OR penaltis_local=penaltis_visitante)')} "
            "(en eliminatorias a doble partido la prórroga del segundo partido no termina empatada: el empate es el global).",
            f"- Partidos con prórroga: {q1('SELECT COUNT(*) FROM champions_partidos WHERE prorroga_local IS NOT NULL')}; con penaltis: "
            f"{q1('SELECT COUNT(*) FROM champions_partidos WHERE penaltis_local IS NOT NULL')}.",
            f"- Eliminatorias con más de dos partidos entre los mismos clubes en una ronda (ida/vuelta sin asignar): "
            f"{q1("SELECT COUNT(*) FROM champions_partidos WHERE comentarios LIKE '%sin asignar%'")}",
            f"- Partidos de eliminatoria o clasificatoria sin `ida_vuelta`: "
            f"{q1("SELECT COUNT(*) FROM champions_partidos WHERE fase IN ('eliminatoria','clasificatoria') AND ida_vuelta IS NULL")}",
            "", "## Avisos de las fuentes (líneas sin resultado o no interpretables)", ""]
    av = con.execute("SELECT archivo, motivo FROM champions_incidencias ORDER BY archivo, motivo").fetchall()
    out += [lista([f"`{a}`: {m}" for a, m in av], "ninguno: todas las líneas de partido se interpretaron."), ""]

    clubes = df("SELECT clave, nombre, pais FROM champions_clubes ORDER BY pais, clave")
    dup = posibles_duplicados(clubes)
    cfg = json.loads(cc.ALIAS.read_text(encoding="utf-8"))
    out += ["## Unificación de clubes: puntos a revisar", "",
            f"Pares de clubes del mismo país con nombre muy parecido que NO se han unido ({len(dup)}); revisar en `alias_clubes.json`:", "",
            lista(dup, "ninguno."), "",
            "Separaciones deliberadas (`no_unir` en el JSON):", "", lista(cfg.get("no_unir", []), "ninguna."), "",
            f"Alias de nombre registrados: {q1('SELECT COUNT(*) FROM champions_alias_club')} "
            f"(nombres distintos por fuente y país que apuntan a {q1('SELECT COUNT(DISTINCT club_clave) FROM champions_alias_club')} clubes).", "",
            "## Limitaciones", "",
            "- Un club que cambia de nombre o se refunda (p. ej. Steaua/FCSB) puede aparecer como dos clubes si no está en `alias_clubes.json`; "
            "lo anterior lista los candidatos detectados automáticamente, pero no hay garantía de exhaustividad.",
            "- `hora` solo existe en los partidos de openfootball (hora local de cada sede, como la publica la fuente); no se normaliza a UTC.",
            "- Ida/vuelta: footballcsv la da; en openfootball se deduce por fecha entre los mismos clubes de una ronda (en 2019-20 los octavos se completaron en agosto de 2020).",
            "- Los marcadores se aceptan tal cual salen de las fuentes (CC0, sin contraste oficial con UEFA salvo el solape descrito).",
            "- Esta BD no incluye tarjetas, goleadores, estadios ni asistencia."]
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text("\n".join(out) + "\n", encoding="utf-8")
    con.close()
    return salida


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    print(generar())
