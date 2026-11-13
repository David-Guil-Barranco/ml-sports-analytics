"""Descarga, extrae y contrasta notas de premios de SELAE."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import math
import re
import sys
import time
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CACHE = RAIZ / "data/quiniela/selae_cache/notas_prensa"
SALIDA = RAIZ / "data/quiniela/premios_selae_notas.csv"
TERCEROS = RAIZ / "data/quiniela/premios_apuestaquiniela_2024_2026.csv"
CRUCE = RAIZ / "data/quiniela/cruce_premios_selae_vs_terceros.csv"
INFORME = RAIZ / "docs/quiniela/cruce_premios_selae_vs_terceros.md"
MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
         "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
CATS = ("pleno15", "14", "13", "12", "11", "10")


def _num(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))


def parsear_nota(texto: str, fecha_url: dt.date | None = None) -> dict:
    """Extrae campos del texto extraído por pdfplumber."""
    # Hay TXT de referencia guardados con mojibake; tolerar ambas variantes.
    texto = texto.replace("Ã­", "i").replace("Ã³", "o").replace("Ã¡", "a").replace("Ã©", "e").replace("Ãº", "u")
    plano = "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))
    m = re.search(r"dia\s+(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", plano, re.I)
    if m and m.group(2).lower() in MESES:
        fecha = dt.date(int(m.group(3)), MESES[m.group(2).lower()], int(m.group(1)))
    else:
        m = re.search(r"de fecha\s+(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", plano, re.I)
        fecha = (dt.date(int(m.group(3)), MESES[m.group(2).lower()], int(m.group(1)))
                 if m and m.group(2).lower() in MESES else fecha_url)
    if fecha is None:
        raise ValueError("No se pudo determinar la fecha del sorteo")
    # El texto de la temporada puede partirse en líneas ("2024-\n2025") o llevar "La Quiniela" intercalado.
    jm = re.search(r"Jornada\s+(\d+)\S*[\s\S]{0,60}?temporada\s+(\d{4})-\s*(\d{4})", plano, re.I)
    if not jm:
        raise ValueError("No se encontró jornada y temporada")
    sm = re.search(r"Pleno al quince\s+((?:[12X]\s*-\s*){14}[0-9M]+\s*-?)", plano, re.I)
    if not sm:
        raise ValueError("No se encontraron los 14 signos y Pleno al 15")
    signs = [s.strip() for s in sm.group(1).upper().split("-") if s.strip()]  # 14 signos + resultado del Pleno (p. ej. "10", "2M")
    if len(signs) != 15 or any(s not in ("1", "X", "2") for s in signs[:14]):
        raise ValueError(f"Fila de signos no reconocida: {sm.group(1)!r}")
    rm = re.search(r"recaudacion de esta jornada ascendio a\s*([\d.,]+)", plano, re.I)
    if not rm:
        raise ValueError("No se encontró la recaudación")
    out = {"fecha": fecha.isoformat(), "jornada": int(jm.group(1)),
           "temporada": f"{jm.group(2)}-{jm.group(3)}", "signos": " ".join(signs[:14]),
           "pleno15_signo": signs[14], "recaudacion_eur": _num(rm.group(1))}
    for cat in CATS:
        label = "Pleno al 15" if cat == "pleno15" else cat + " Aciertos"
        cm = re.search(rf"{re.escape(label)}\s+([\d.]+)\s+(BOTE|[\d.,]+)", plano, re.I)
        if not cm:
            raise ValueError(f"No se encontró categoría {label}")
        bote = cm.group(2).upper() == "BOTE"
        out[f"acertantes_{cat}"] = int(cm.group(1).replace(".", ""))
        out[f"premio_unitario_{cat}_eur"] = math.nan if bote else _num(cm.group(2))
        out[f"bote_{cat}"] = bote
    return out


def url_fecha(fecha: dt.date) -> str:
    return ("https://www.loteriasyapuestas.es/f/loterias/documentos/Quiniela/Notas%20de%20prensa/"
            f"NOTA_DE_PRENSA_LA_QUINIELA_{fecha:%d_%m_%y}.pdf")


def obtener_pdf(fecha: dt.date, sin_red: bool = False) -> bytes | None:
    CACHE.mkdir(parents=True, exist_ok=True)
    ruta = CACHE / f"NOTA_DE_PRENSA_LA_QUINIELA_{fecha:%d_%m_%y}.pdf"
    ausentes = CACHE / "_sin_nota.txt"
    if ruta.exists():
        contenido = ruta.read_bytes()
        return contenido if contenido.startswith(b"%PDF") else None
    comprobadas = set(ausentes.read_text(encoding="utf-8").splitlines()) if ausentes.exists() else set()
    if fecha.isoformat() in comprobadas or sin_red:
        return None
    from curl_cffi import requests
    respuesta = requests.get(url_fecha(fecha), impersonate="chrome", timeout=30)
    if respuesta.content.startswith(b"%PDF"):
        ruta.write_bytes(respuesta.content)
        return respuesta.content
    # Solo un 404 de una fecha ya antigua cuenta como "sin nota": un 403/5xx es un fallo transitorio y las notas de
    # los últimos días pueden publicarse más tarde.
    if respuesta.status_code == 404 and (dt.date.today() - fecha).days > 7:
        with ausentes.open("a", encoding="utf-8") as f:
            f.write(fecha.isoformat() + "\n")
    elif respuesta.status_code != 404:
        print(f"AVISO {fecha}: HTTP {respuesta.status_code} sin PDF (no se marca como ausente)", file=sys.stderr)
    return None


def _fecha_es(valor: str) -> dt.date:
    m = re.fullmatch(r"\s*(\d{1,2}) de (\w+) de (\d{4})\s*", valor, re.I)
    if not m or m.group(2).lower() not in MESES:
        raise ValueError(f"Fecha española inválida: {valor}")
    return dt.date(int(m.group(3)), MESES[m.group(2).lower()], int(m.group(1)))


def cruzar(selae: list[dict], terceros: list[dict]) -> tuple[list[dict], str]:
    terc = {}
    for row in terceros:
        try:
            terc[_fecha_es(row["date"]).isoformat()] = row
        except (ValueError, KeyError):
            continue
    por_fecha = {r["fecha"]: r for r in selae}
    discrepancias = []
    campos = []
    for c in ("14", "13", "12", "11", "10"):
        campos += [(f"acertantes_{c}", f"winners{c}", False), (f"premio_unitario_{c}_eur", f"prize{c}_eur", True)]
    campos += [("recaudacion_eur", "revenue_eur", True)]
    for fecha in sorted(por_fecha.keys() & terc.keys()):
        s, t = por_fecha[fecha], terc[fecha]
        for cs, ct, euros in campos:
            a, b = float(s[cs]), float(t[ct])
            if euros and math.isnan(a) and b == 0:
                continue  # BOTE en la nota (sin acertantes) = 0 en el archivo de terceros: misma información
            if (math.isnan(a) and not math.isnan(b)) or (not math.isnan(a) and (math.isnan(b) or abs(a-b) > (0.01 if euros else 0))):
                discrepancias.append({"fecha": fecha, "campo": cs, "valor_selae": s[cs], "valor_terceros": t[ct]})
        bets_est = s["recaudacion_eur"] / 0.75
        bets = float(t["bets"])
        if abs(bets_est-bets) > 0.5:
            discrepancias.append({"fecha": fecha, "campo": "bets_vs_recaudacion_0_75", "valor_selae": bets_est, "valor_terceros": bets})
    fechas_comunes = por_fecha.keys() & terc.keys()
    por_campo = {}
    for d in discrepancias:
        por_campo[d["campo"]] = por_campo.get(d["campo"], 0) + 1
    lineas = ["# Cruce de premios SELAE y archivo de terceros", "",
              f"- Sorteos con nota SELAE: {len(selae)}", f"- Sorteos de terceros sin nota: {len(set(terc)-set(por_fecha))}",
              f"- Notas sin fila de terceros: {len(set(por_fecha)-set(terc))}",
              f"- Sorteos comparables: {len(fechas_comunes)}", f"- Discrepancias totales: {len(discrepancias)}", "",
              "La categoría SELAE Pleno al 15 es la Categoría Especial y se conserva separada; el archivo de terceros no tiene esa categoría. La categoría SELAE 14 se compara con winners14/prize14_eur.", "",
              "## Discrepancias por campo", ""]
    lineas += [f"- {k}: {v}" for k, v in sorted(por_campo.items())] or ["- Ninguna."]
    lineas += ["", "## Listado", "", "| Fecha | Campo | SELAE | Terceros |", "|---|---|---:|---:|"]
    lineas += [f"| {d['fecha']} | {d['campo']} | {d['valor_selae']} | {d['valor_terceros']} |" for d in discrepancias] or ["| — | — | — | — |"]
    return discrepancias, "\n".join(lineas) + "\n"


def cobertura(registros: list[dict], desde: dt.date, hasta: dt.date) -> str:
    """Notas encontradas por temporada frente a la jornada más alta vista (las jornadas sin nota quedan sin datos)."""
    por_temp: dict[str, list[dict]] = {}
    for r in registros:
        por_temp.setdefault(r["temporada"], []).append(r)
    lineas = [f"## Cobertura de notas (barrido {desde} a {hasta})", "",
              "| Temporada | Notas | Jornada máx. vista | Cobertura sobre la jornada máx. | Primera | Última |", "|---|---:|---:|---:|---|---|"]
    for temp, rs in sorted(por_temp.items()):
        jmax = max(r["jornada"] for r in rs)
        lineas.append(f"| {temp} | {len(rs)} | {jmax} | {len({r['jornada'] for r in rs}) / jmax:.0%} | "
                      f"{min(r['fecha'] for r in rs)} | {max(r['fecha'] for r in rs)} |")
    return "\n".join(lineas) + "\n"


def ejecutar(desde: dt.date, hasta: dt.date, sin_red: bool = False) -> None:
    registros, errores = [], []
    dia = desde
    while dia <= hasta:
        pdf = obtener_pdf(dia, sin_red)
        if pdf:
            from predecir_jornada import texto_pdf
            try:
                registros.append(parsear_nota(texto_pdf(pdf), dia))
            except Exception as e:  # noqa: BLE001  una nota rara no debe abortar el barrido
                errores.append((dia.isoformat(), f"{type(e).__name__}: {e}"))
        if not sin_red and dia < hasta:
            time.sleep(0.4)
        dia += dt.timedelta(days=1)
    registros.sort(key=lambda r: r["fecha"])
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    columnas = ["fecha", "jornada", "temporada", "signos", "pleno15_signo", "recaudacion_eur"]
    for cat in CATS:
        columnas += [f"acertantes_{cat}", f"premio_unitario_{cat}_eur", f"bote_{cat}"]
    with SALIDA.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columnas, delimiter=";")
        w.writeheader()
        w.writerows(registros)
    with TERCEROS.open(encoding="utf-8-sig", newline="") as f:
        terceros = list(csv.DictReader(f, delimiter=";"))
    discrepancias, informe = cruzar(registros, terceros)
    with CRUCE.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["fecha", "campo", "valor_selae", "valor_terceros"], delimiter=";")
        w.writeheader()
        w.writerows(discrepancias)
    INFORME.parent.mkdir(parents=True, exist_ok=True)
    informe += "\n" + cobertura(registros, desde, hasta)
    informe += "\n## Notas descargadas pero no parseadas\n\n" + ("\n".join(f"- {f}: {m}" for f, m in errores) or "Ninguna.") + "\n"
    INFORME.write_text(informe, encoding="utf-8")
    for f, m in errores:
        print(f"AVISO nota {f} no parseada: {m}", file=sys.stderr)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--desde", type=dt.date.fromisoformat, default=dt.date(2024, 8, 1))
    ap.add_argument("--hasta", type=dt.date.fromisoformat, default=dt.date.today())
    ap.add_argument("--sin-red", action="store_true")
    args = ap.parse_args(argv)
    ejecutar(args.desde, args.hasta, args.sin_red)
    print(f"Notas: {SALIDA}; cruce: {CRUCE}; informe: {INFORME}")
    return 0


if __name__ == "__main__":
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
