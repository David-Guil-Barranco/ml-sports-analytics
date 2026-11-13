"""Esqueleto seguro para registrar predicciones públicas desde ahora.

SIN PROBAR con páginas reales. Los adaptadores solo aceptan atributos de datos
explícitos en HTML sintético; no se activa la descarga de ningún proveedor.
Antes de habilitar una fuente hay que confirmar permisos, robots.txt y formato.
"""
from __future__ import annotations

import csv
import datetime as dt
import re
import time
import urllib.robotparser
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
SALIDA = ROOT / "data/quiniela/modelos_publicos/predicciones.csv"
FRECUENCIA_MINIMA_SEG = 5.0
USER_AGENT = "QuinielaResearchBot/1.0 (uso personal; contacto: local)"
FUENTES = {
    "opta": {"permitida": False, "nota": "SIN PROBAR; confirmar licencia y formato"},
    "besoccer": {"permitida": False, "nota": "SIN PROBAR; API requiere contratación"},
    "forebet": {"permitida": False, "nota": "SIN PROBAR; automatización no verificada"},
}
_ultima_peticion = 0.0


def robots_permite(url: str, user_agent: str = USER_AGENT) -> bool:
    """Consulta robots.txt del mismo host; error de consulta = denegar por defecto."""
    p = urlparse(url)
    robots_url = f"{p.scheme}://{p.netloc}/robots.txt"
    try:
        req = Request(robots_url, headers={"User-Agent": user_agent})
        with urlopen(req, timeout=10) as r:
            contenido = r.read().decode("utf-8", errors="replace")
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(robots_url)
        rp.parse(contenido.splitlines())
        return rp.can_fetch(user_agent, url)
    except Exception:
        return False


def adaptador_opta(html: str, url: str) -> list[dict]:
    """Lee solo un posible formato futuro con data-p1/data-px/data-p2 explícitos."""
    return _leer_atributos(html, "opta", url)


def adaptador_besoccer(html: str, url: str) -> list[dict]:
    """Adaptador de reserva; no infiere resultados desde la presentación visual."""
    return _leer_atributos(html, "besoccer", url)


def adaptador_forebet(html: str, url: str) -> list[dict]:
    """Puede guardar probabilidades o marcador previsto si están declarados en datos."""
    rows = _leer_atributos(html, "forebet", url)
    if rows:
        return rows
    patron = re.compile(r'<[^>]*data-local="([^"]+)"[^>]*data-visitante="([^"]+)"[^>]*data-marcador="(\d+\s*[-:]\s*\d+)"[^>]*>')
    return [{"fuente": "forebet", "partido": f"{a} - {b}", "marcador": c.replace(" ", ""), "url": url}
            for a, b, c in patron.findall(html)]


def _leer_atributos(html: str, fuente: str, url: str) -> list[dict]:
    pat = re.compile(r'<[^>]*data-local="([^"]+)"[^>]*data-visitante="([^"]+)"[^>]*data-p1="([0-9.]+)"[^>]*data-px="([0-9.]+)"[^>]*data-p2="([0-9.]+)"[^>]*>')
    out = []
    for local, visitante, p1, px, p2 in pat.findall(html):
        probs = [float(p1), float(px), float(p2)]
        if min(probs) < 0 or max(probs) > 1 or abs(sum(probs) - 1) > 0.02:
            continue
        out.append({"fuente": fuente, "partido": f"{local} - {visitante}",
                    "p1": probs[0], "pX": probs[1], "p2": probs[2], "url": url})
    return out


def recolectar(fuente: str, url: str, *, salida: Path = SALIDA) -> int:
    """Descarga/append solo tras activación manual y robots.txt favorable."""
    global _ultima_peticion
    if fuente not in FUENTES:
        raise ValueError(f"Fuente desconocida: {fuente}")
    if not FUENTES[fuente]["permitida"]:
        raise RuntimeError(f"Fuente desactivada: {FUENTES[fuente]['nota']}")
    if not robots_permite(url):
        raise PermissionError("robots.txt prohíbe o no pudo verificarse; no se descarga")
    espera = FRECUENCIA_MINIMA_SEG - (time.monotonic() - _ultima_peticion)
    if espera > 0:
        time.sleep(espera)
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=20) as r:
        html = r.read().decode("utf-8", errors="replace")
    _ultima_peticion = time.monotonic()
    adaptadores = {"opta": adaptador_opta, "besoccer": adaptador_besoccer, "forebet": adaptador_forebet}
    filas = adaptadores[fuente](html, url)
    ahora = dt.datetime.now(dt.timezone.utc).isoformat()
    salida.parent.mkdir(parents=True, exist_ok=True)
    campos = ["timestamp_utc", "fuente", "partido", "p1", "pX", "p2", "marcador", "url"]
    nuevo = not salida.exists()
    with salida.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        if nuevo:
            w.writeheader()
        for fila in filas:
            w.writerow({"timestamp_utc": ahora, **fila})
    return len(filas)


if __name__ == "__main__":
    import sys
    for _flujo in (sys.stdout, sys.stderr):  # consola de Windows: forzar UTF-8
        if hasattr(_flujo, "reconfigure"):
            _flujo.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit("SIN PROBAR: los adaptadores están desactivados hasta verificar permiso y formato.")
