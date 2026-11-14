"""Histórico del % del público por signo de La Quiniela (SELAE) e informe de cobertura y calidad.

Fuente: `servicios/estadisticas?jornada=J&temporada=AAAA` (% enteros 1/X/2 por partido, "acumulados hasta el día" de
`fecha_actualizacion`) para cada sorteo del listado oficial `buscadorSorteos` (cacheado en data/quiniela/selae_cache/sorteos).
Contraste: los TXT oficiales "Estadísticas de pronósticos" que SELAE enlaza en cada sorteo (solo algunas jornadas).

Salidas: data/quiniela/publico/historico_selae_estadisticas.csv e informe docs/quiniela/historico_publico_cobertura.md
(generado: no se edita a mano). Las respuestas se cachean en data/quiniela/selae_cache/{estadisticas,pronosticos_txt}.

Uso: python src/quiniela/historico_publico.py descargar [--desde 2009] | construir
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/quiniela"))
CACHE = ROOT / "data/quiniela/selae_cache"
SORTEOS = CACHE / "sorteos"
EST = CACHE / "estadisticas"
TXT = CACHE / "pronosticos_txt"
SALIDA = ROOT / "data/quiniela/publico/historico_selae_estadisticas.csv"
INFORME = ROOT / "docs/quiniela/historico_publico_cobertura.md"
BASE = "https://www.loteriasyapuestas.es"


def sorteos(desde: int = 2009) -> list[dict]:
    """Sorteos del listado oficial cacheado, de la temporada que empieza en `desde` en adelante, sin la actual."""
    out = []
    for f in sorted(SORTEOS.glob("sorteos_*.json")):
        ini = int(f.stem.split("_")[1].split("-")[0])
        if ini < desde or ini >= 2026:
            continue
        for s in json.loads(f.read_text(encoding="utf-8")):
            if str(s.get("jornada", "")).isdigit() and s.get("partidos"):
                s["_ini"] = ini
                out.append(s)
    return out


def _txt_url(s: dict) -> str | None:
    docs = (s.get("contenidosRelacionados") or {}).get("documentos") or []
    for d in docs:
        u = d.get("urlContenido") or ""  # el título llega con mojibake: se identifica por la URL ("pronos_1X2_..._S.txt")
        if re.search(r"pronos", u, re.I) and u.lower().endswith(".txt"):
            return d["urlContenido"]
    return None


def descargar(desde: int = 2009, pausa: float = 0.25) -> None:
    import seguimiento_excel as se
    EST.mkdir(parents=True, exist_ok=True); TXT.mkdir(parents=True, exist_ok=True)
    lista = sorteos(desde)
    nuevos = 0
    for k, s in enumerate(lista, 1):
        ini, j = s["_ini"], int(s["jornada"])
        ruta = EST / f"{ini}_j{j:02d}.json"
        if not ruta.exists():
            try:
                datos = se._json(se.URL_ESTADISTICAS.format(jornada=j, temporada=ini))
            except Exception as e:  # noqa: BLE001
                datos = {"_error": f"{type(e).__name__}: {e}"}
            ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
            nuevos += 1
            time.sleep(pausa)
        u = _txt_url(s)
        rt = TXT / f"{ini}_j{j:02d}.txt"
        if u and not rt.exists():
            try:
                rt.write_text(se._get(BASE + u.replace(" ", "%20")), encoding="utf-8")
            except Exception as e:  # noqa: BLE001
                print(f"TXT {ini} j{j}: {e}")
            time.sleep(pausa)
        if k % 100 == 0:
            print(f"{k}/{len(lista)} sorteos", flush=True)
    print(f"Descargas nuevas: {nuevos}")


def _norm(t: str) -> str:
    t = "".join(c for c in unicodedata.normalize("NFKD", str(t)) if not unicodedata.combining(c))
    t = re.sub(r"\((m|f)\)", "", t, flags=re.I)
    return re.sub(r"[^a-z0-9]", "", t.lower())


def leer_txt(texto: str) -> dict[int, tuple[str, list[int]]]:
    """n -> (nombre 'LOCAL-VISITANTE', [p1, pX, p2]) del TXT oficial (CSV con ';')."""
    out = {}
    for linea in texto.lstrip("﻿").splitlines():
        c = [x.strip() for x in linea.split(";")]
        if len(c) >= 5 and c[1].isdigit() and all(x.isdigit() for x in c[2:5]):
            n = int(c[1])
            if n <= 14:
                out[n] = (c[0].rstrip("."), [int(x) for x in c[2:5]])
    return out


def marcar_validez(df: pd.DataFrame) -> pd.DataFrame:
    """Regla de validez de una fila (fijada tras ver que la API devuelve a veces la foto de otra temporada):
    estado ok, suma 100±1, foto a ≤ 2 días del sorteo y, si hay TXT oficial, % que no difieran en más de 1 punto."""
    df = df.copy()
    ok = df.estado.eq("ok")
    dias = pd.to_numeric(df.get("foto_dias_antes_sorteo"), errors="coerce")
    suma_ok = df.get("suma_ok").eq(True) if "suma_ok" in df else pd.Series(False, index=df.index)
    txt = df.get("txt_pct", pd.Series("", index=df.index)).fillna("")
    motivo = pd.Series("", index=df.index)
    motivo[~ok] = "sin_datos"
    motivo[ok & ~suma_ok] = "suma_fuera_de_100"
    motivo[ok & suma_ok & (dias.abs() > 2)] = "foto_lejos_del_sorteo"
    motivo[ok & suma_ok & (dias.abs() <= 2) & txt.eq("distinto")] = "difiere_del_txt_oficial"
    df["valida"] = motivo.eq("")
    df["motivo_exclusion"] = motivo
    return df


def construir() -> pd.DataFrame:
    filas = []
    for s in sorteos(2009):
        ini, j = s["_ini"], int(s["jornada"])
        temporada = f"{ini % 100:02d}-{(ini + 1) % 100:02d}"
        base = {"temporada": temporada, "jornada": j, "fecha_sorteo": s["fecha_sorteo"][:10]}
        ruta = EST / f"{ini}_j{j:02d}.json"
        est = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None
        rt = TXT / f"{ini}_j{j:02d}.txt"
        txt = leer_txt(rt.read_text(encoding="utf-8")) if rt.exists() else {}
        partidos = {int(p["posicion"]): p for p in s["partidos"]}
        if not est or "_error" in est or "fecha_actualizacion" not in est:
            filas.append({**base, "n": 0, "estado": "sin_datos_api" if est else "sin_descargar"})
            continue
        foto = pd.to_datetime(str(est["fecha_actualizacion"]).replace("\\", ""), dayfirst=True, errors="coerce")
        por_orden = {int(v["orden"]): v for k, v in est.items() if isinstance(v, dict) and "orden" in v}
        for n in range(1, 15):
            v, p = por_orden.get(n), partidos.get(n)
            if v is None or p is None:
                filas.append({**base, "n": n, "estado": "partido_ausente"})
                continue
            try:
                q = [int(v["valor1"]), int(v["valorx"]), int(v["valor2"])]
            except (TypeError, ValueError):
                filas.append({**base, "n": n, "local": p["local"], "visitante": p["visitante"], "estado": "valor_no_numerico"})
                continue
            fila = {**base, "n": n, "local": " ".join(str(p["local"]).split()), "visitante": " ".join(str(p["visitante"]).split()),
                    "fecha_foto": foto.date().isoformat() if pd.notna(foto) else "", "pct1": q[0], "pctX": q[1], "pct2": q[2],
                    "suma": sum(q), "estado": "ok"}
            fila["suma_ok"] = abs(sum(q) - 100) <= 1
            fila["foto_dias_antes_sorteo"] = (pd.Timestamp(base["fecha_sorteo"]) - foto).days if pd.notna(foto) else None
            if txt:
                nombre_txt, q_txt = txt.get(n, ("", []))
                nom = _norm(f"{p['local']}-{p['visitante']}")
                ratio = difflib.SequenceMatcher(None, _norm(nombre_txt), nom).ratio() if nombre_txt else 0
                fila["txt_equipos"] = "igual" if _norm(nombre_txt) == nom else ("similar" if ratio >= 0.8 else "distinto")
                fila["txt_pct"] = "igual" if q_txt == q else ("dif_1" if q_txt and max(abs(a - b) for a, b in zip(q_txt, q)) <= 1 else "distinto")
            filas.append(fila)
    df = pd.DataFrame(filas)
    df = marcar_validez(df)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(SALIDA, index=False, encoding="utf-8")
    return df


def informe(df: pd.DataFrame) -> None:
    jor = df.groupby(["temporada", "jornada"]).agg(ok=("estado", lambda e: (e == "ok").sum()), n=("n", "size")).reset_index()
    jor["completa"] = jor.ok == 14
    ok = df[df.estado == "ok"].copy()
    ok["suma_ok"] = ok.suma_ok.astype(bool)
    ok["foto_dias_antes_sorteo"] = pd.to_numeric(ok.foto_dias_antes_sorteo)
    L = ["# Histórico del % del público (SELAE): cobertura y calidad", "",
         "Generado por `src/quiniela/historico_publico.py` (no editar a mano). Fuente: API `estadisticas` de SELAE, "
         "% enteros por signo, 'acumulados hasta el día' de la fecha de actualización; listado de sorteos: `buscadorSorteos`. "
         f"Datos en `{SALIDA.relative_to(ROOT).as_posix()}`.", "",
         f"Sorteos del listado: {len(jor)}. Con los 14 partidos con % **válidos**: {int(jor.completa.sum())} ({jor.completa.mean():.1%}). "
         f"Filas partido con datos de la API: {len(ok):,}; válidas: {int(ok.valida.sum()):,}.", "",
         "**Regla de validez** (columna `valida` del CSV; `motivo_exclusion` dice por qué se descarta una fila): datos presentes, suma 100±1, "
         "fecha de la foto a ≤ 2 días del día del sorteo y, si existe el TXT oficial, % que no difieran de él en más de 1 punto. "
         "La API devuelve en bastantes jornadas la foto de otra temporada (hasta 716 días de diferencia) o de meses después: esas filas no sirven "
         "para saber qué sabía el público antes del cierre. De 2009/10 a 2011/12 la API no devuelve nada y 2012/13 es casi todo vacío. "
         "Una foto 1-2 días posterior al sorteo se acepta (el público casi no cambia) pero queda anotada en `foto_dias_antes_sorteo` (negativo = posterior).", "",
         "## Cobertura por temporada", "", "| Temporada | Sorteos | Con 14 filas válidas | Sin datos API | Filas con datos | Filas válidas | Excluidas: suma | Excluidas: foto lejana | Excluidas: ≠ TXT |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    val = df[df.estado == "ok"].groupby(["temporada", "jornada"]).valida.sum().rename("v").reset_index()
    jor = jor.merge(val, on=["temporada", "jornada"], how="left").fillna({"v": 0})
    jor["completa"] = jor.v == 14
    for t, g in jor.groupby("temporada"):
        o = ok[ok.temporada == t]
        sd = df[(df.temporada == t) & (df.estado == "sin_datos_api")].groupby("jornada").size().shape[0]
        m = o.motivo_exclusion
        L.append(f"| {t} | {len(g)} | {int(g.completa.sum())} | {sd} | {len(o)} | {int(o.valida.sum())} | "
                 f"{(m == 'suma_fuera_de_100').sum()} | {(m == 'foto_lejos_del_sorteo').sum()} | {(m == 'difiere_del_txt_oficial').sum()} |")
    c = ok[ok.txt_equipos.notna()] if "txt_equipos" in ok else ok.iloc[0:0]
    cc = c[c.foto_dias_antes_sorteo.abs() <= 2]
    L += ["", "## Contraste con los TXT oficiales de pronósticos", ""]
    if len(c):
        L += [f"Jornadas con TXT contrastable: {c.groupby(['temporada', 'jornada']).ngroups}; filas comparadas: {len(c):,}.", "",
              "| Comprobación | Igual | Similar / ±1 | Distinto |", "|---|---:|---:|---:|",
              f"| Equipos (API sorteo vs TXT) | {(c.txt_equipos == 'igual').sum()} | {(c.txt_equipos == 'similar').sum()} | {(c.txt_equipos == 'distinto').sum()} |",
              f"| % por signo (API vs TXT), todas las filas | {(c.txt_pct == 'igual').sum()} | {(c.txt_pct == 'dif_1').sum()} | {(c.txt_pct == 'distinto').sum()} |",
              f"| % por signo, solo filas con foto a ≤ 2 días del sorteo | {(cc.txt_pct == 'igual').sum()} | {(cc.txt_pct == 'dif_1').sum()} | {(cc.txt_pct == 'distinto').sum()} |", ""]
        mal = cc[(cc.txt_equipos == "distinto") | (cc.txt_pct == "distinto")]
        if len(mal):
            L += ["Filas discordantes con foto cercana al sorteo (primeras 25):", "", "| Temporada | Jornada | n | Partido | Equipos | % |", "|---|---:|---:|---|---|---|"]
            L += [f"| {r.temporada} | {r.jornada} | {r.n} | {r.local} - {r.visitante} | {r.txt_equipos} | {r.txt_pct} |" for r in mal.head(25).itertuples()]
            L.append("")
    else:
        L.append("No hay TXT descargados para contrastar.\n")
    malas = ok[~ok.suma_ok]
    L += ["## Filas con suma fuera de 100±1", "", f"{len(malas)} de {len(ok):,} ({len(malas) / max(len(ok), 1):.2%})."]
    if len(malas):
        L += ["", "| Temporada | Jornada | n | % 1/X/2 | Suma |", "|---|---:|---:|---|---:|"]
        L += [f"| {r.temporada} | {r.jornada} | {r.n} | {r.pct1}/{r.pctX}/{r.pct2} | {r.suma} |" for r in malas.head(25).itertuples()]
    sin = jor[~jor.completa]
    L += ["", "## Sorteos sin los 14 partidos con %", "", f"{len(sin)} sorteos: " + (", ".join(f"{r.temporada} j{r.jornada}" for r in sin.head(60).itertuples()) + (" ..." if len(sin) > 60 else "") if len(sin) else "ninguno") + "."]
    INFORME.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:30]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("descargar", "construir"))
    ap.add_argument("--desde", type=int, default=2009)
    a = ap.parse_args(argv)
    if a.cmd == "descargar":
        descargar(a.desde)
    else:
        informe(construir())
    return 0


if __name__ == "__main__":
    for _f in (sys.stdout, sys.stderr):
        if hasattr(_f, "reconfigure"):
            _f.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
