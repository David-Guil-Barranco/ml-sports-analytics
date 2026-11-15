"""Parser de footballcsv/europe-champions-league (AAAA-AA/champs.csv).

Columnas: Stage, Round, Group, Date, Team 1 ("Club › PAÍS (nivel)"), FT, HT, Team 2, ∑FT, ET, P, Comments.
En la clasificatoria el HT de la fuente es siempre 0-0 (relleno) y no se carga.
FT = 90 minutos (con "(*)" si hubo prórroga), ET = total tras la prórroga ("1-0 (a.e.t.)"), P = penaltis ("6-5 (pen.)").
"""
from __future__ import annotations

import csv
import re
from datetime import date
from pathlib import Path

from comun import partido_vacio

MESES = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
RE_FECHA = re.compile(r"^\((\w{3})\)\s+(\d{1,2})\s+([A-Z][a-z]{2})\s+(\d{4})")
RE_EQ = re.compile(r"^(.*?)\s+›\s+([A-Z]{2,4})(?:\s+\(\d+\))?$")
RE_MARC = re.compile(r"^(\d+)-(\d+)(?:\s+\((?:\*|a\.e\.t\.|pen\.)\))?$")

RONDAS = {
    "prelim. round": "Ronda previa", "qual. round 1": "Previa 1", "qual. round 2": "Previa 2", "qual. round 3": "Previa 3",
    "playoff round": "Previa playoff", "round 1": "Primera ronda", "round 2": "Segunda ronda",
    "round of 16": "Octavos", "quarterfinals": "Cuartos", "semifinals": "Semifinales", "final": "Final",
}
IDA_VUELTA = {"leg 1": "ida", "leg 2": "vuelta", "replay": "desempate"}


def _marc(txt: str) -> tuple[int, int] | None:
    m = RE_MARC.match((txt or "").strip())
    return (int(m.group(1)), int(m.group(2))) if m else None


def parsear(ruta: Path, temporada: str, url: str = "") -> tuple[list[dict], list[str]]:
    partidos: list[dict] = []
    avisos: list[str] = []
    with ruta.open(encoding="utf-8", newline="") as fh:
        for n, r in enumerate(csv.DictReader(fh), 2):
            stage = r["Stage"].strip()
            ronda_raw, _, pata = [s.strip() for s in r["Round"].partition("|")]
            es_grupo = bool(r["Group"].strip()) or stage.startswith("Group")
            clasif = stage == "Qualifying" or ronda_raw.lower().startswith(("prelim", "qual", "playoff"))
            if clasif:
                fase, ronda = "clasificatoria", RONDAS.get(ronda_raw.lower(), ronda_raw)
            elif es_grupo:
                fase = "grupos"
                ronda = {"Group 1st": "Primera fase de grupos", "Group 2nd": "Segunda fase de grupos"}.get(stage, "Fase de grupos")
            else:
                fase, ronda = "eliminatoria", RONDAS.get(ronda_raw.lower(), ronda_raw)
            mf = RE_FECHA.match(r["Date"].strip())
            m1, m2 = RE_EQ.match(r["Team 1"].strip()), RE_EQ.match(r["Team 2"].strip())
            ft = _marc(r["FT"])
            if not (mf and m1 and m2 and ft):
                avisos.append(f"{ruta.name}:{n}: fila no interpretable: {dict(r)}")
                continue
            p = partido_vacio(
                temporada=temporada, fase=fase, ronda=ronda, grupo=r["Group"].strip() or None,
                ida_vuelta=IDA_VUELTA.get(pata.lower()) if pata else None, clasificatoria=int(clasif),
                fecha=date(int(mf.group(4)), MESES[mf.group(3)], int(mf.group(2))).isoformat(),
                local_nombre=m1.group(1), local_pais=m1.group(2), visit_nombre=m2.group(1), visit_pais=m2.group(2),
                gl=ft[0], gv=ft[1], fuente="footballcsv/europe-champions-league", url=url, archivo=ruta.name, linea=n,
                comentarios=r["Comments"].strip() or None)
            ht = _marc(r["HT"])
            if ht and not clasif:  # en la clasificatoria el descanso es siempre 0-0 (marcador de relleno): se descarta
                p["htl"], p["htv"] = ht
            et = _marc(r["ET"])
            if et:
                p["etl"], p["etv"] = et
            pen = _marc(r["P"])
            if pen:
                p["pl"], p["pv"] = pen
            partidos.append(p)
    return partidos, avisos
