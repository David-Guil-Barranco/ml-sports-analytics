"""Carga la UEFA Champions League (Copa de Europa) 1992/93-2025/26 en data/bd/futbol.sqlite (fase 2).

Fuentes (CC0), en data/externos/champions/ (se bajan con descargar_champions.py):
  - footballcsv/europe-champions-league: 1992/93-2010/11 (fase principal) y la clasificatoria 1992/93-2015/16.
  - openfootball/champions-league: 2011/12-2025/26 (fase principal; clasificatoria solo 2024/25 y 2025/26).
  - En el solape 2011/12-2015/16 manda openfootball y footballcsv solo se usa para contrastar (tabla champions_contraste).
Idempotente: borra y recrea SOLO las tablas champions_* (no toca ninguna tabla de la fase 1 ni del calendario).
Necesita la tabla equipos de la fase 1 (python src/bd/cargar.py): los clubes españoles se enlazan con ella.
Uso: python src/bd/champions/cargar_champions.py [--bd RUTA] [--sin-informe]
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import parser_footballcsv as pfc  # noqa: E402
import parser_openfootball_champions as pof  # noqa: E402
from comun import normalizar, temporada_txt  # noqa: E402

RAIZ = AQUI.parents[2]
RUTA_BD = RAIZ / "data" / "bd" / "futbol.sqlite"
CACHE = RAIZ / "data" / "externos" / "champions"
ESQUEMA = AQUI / "esquema_champions.sql"
ALIAS = AQUI / "alias_clubes.json"
LICENCIA = "CC0 1.0 (dominio público)"
PRIMER_ANIO, ULTIMO_ANIO = 1992, 2025
SOLAPE = ("2011-12", "2015-16")  # temporadas con las dos fuentes
URL_FC = "https://github.com/footballcsv/europe-champions-league/blob/master/{t}/champs.csv"
URL_OF = "https://github.com/openfootball/champions-league/blob/master/{t}/{f}.txt"
TABLAS = ("champions_incidencias", "champions_contraste", "champions_partidos", "champions_alias_club", "champions_clubes")


class ErrorCarga(Exception):
    pass


def temporadas() -> list[str]:
    return [temporada_txt(a) for a in range(PRIMER_ANIO, ULTIMO_ANIO + 1)]


def esperado(t: str) -> tuple[int, str]:
    """Partidos esperados de la fase principal (sin clasificatoria) y su justificación según el formato de la época."""
    a = int(t[:4])
    if t == "1992-93":
        return 74, "Ronda 1 (16 eliminatorias a doble partido = 32, más 1 partido de desempate), Ronda 2 (8 x 2 = 16), 2 grupos de 4 (2 x 12 = 24) y final"
    if t == "1993-94":
        return 75, "Ronda 1 (32), Ronda 2 (16), 2 grupos de 4 (24), 2 semifinales a partido único y final"
    if a <= 1996:
        return 61, "4 grupos de 4 (4 x 12 = 48), cuartos (4 x 2 = 8), semifinales (2 x 2 = 4) y final"
    if a <= 1998:
        return 85, "6 grupos de 4 (6 x 12 = 72), cuartos (8), semifinales (4) y final"
    if a <= 2002:
        return 157, "primera fase de 8 grupos (96), segunda fase de 4 grupos (48), cuartos (8), semifinales (4) y final"
    if t == "2019-20":
        return 119, "8 grupos (96), octavos a doble partido (16) y, por la pandemia, cuartos, semifinales y final a partido único (4 + 2 + 1)"
    if a <= 2023:
        return 125, "8 grupos de 4 (96), octavos (16), cuartos (8), semifinales (4) y final"
    return 189, "fase liga de 36 equipos (144), playoff de acceso (16), octavos (16), cuartos (8), semifinales (4) y final"


# ---------------------------------------------------------------- lectura de las fuentes

def leer_fuentes(cache: Path = CACHE) -> dict:
    """Parsea todos los archivos de la caché. Devuelve filas por (fuente, temporada, clasificatoria) y avisos."""
    out = {"of": {}, "of_q": {}, "fc": {}, "avisos": [], "cabecera": {}}
    for t in temporadas():
        f = cache / "footballcsv" / f"{t}_champs.csv"
        if f.exists():
            ps, av = pfc.parsear(f, t, URL_FC.format(t=t))
            out["fc"][t] = ps
            out["avisos"] += [(f.name, a) for a in av]
        for clave, nombre, fich in (("of", "cl", "cl"), ("of_q", "clq", "clq")):
            f = cache / "openfootball" / f"{t}_{fich}.txt"
            if f.exists():
                ps, av = pof.parsear(f, t, clasificatoria=(clave == "of_q"), url=URL_OF.format(t=t, f=nombre))
                out[clave][t] = ps
                out["avisos"] += [(f.name, a) for a in av]
                m = re.search(r"^#\s*Matches\s+(\d+)", f.read_text(encoding="utf-8"), re.M)
                if m:
                    out["cabecera"][(clave, t)] = int(m.group(1))
    return out


def seleccionar(fu: dict) -> tuple[list[dict], dict[str, list[dict]]]:
    """Filas a cargar y, aparte, las de footballcsv del solape (solo para contrastar)."""
    filas: list[dict] = []
    para_contrastar: dict[str, list[dict]] = {}
    for t in temporadas():
        fc = fu["fc"].get(t, [])
        if t in fu["of"]:
            filas += fu["of"][t]
            if SOLAPE[0] <= t <= SOLAPE[1]:
                para_contrastar[t] = [p for p in fc if not p["clasificatoria"]]
        else:
            filas += [p for p in fc if not p["clasificatoria"]]
        if t in fu["of_q"]:
            filas += fu["of_q"][t]
        else:
            filas += [p for p in fc if p["clasificatoria"]]
    return filas, para_contrastar


# ---------------------------------------------------------------- clubes

class Clubes:
    """Resuelve (nombre, país) -> clave de club. Los españoles deben estar en alias_clubes.json."""

    def __init__(self, ruta_alias: Path = ALIAS, equipos_bd: set[str] | None = None):
        cfg = json.loads(ruta_alias.read_text(encoding="utf-8"))
        self.espanoles = cfg["espanoles"]
        self.sin_equipo = cfg.get("espanoles_sin_equipo", {})
        self.alias = {self._k(k): self._k(v) for k, v in cfg["alias"].items()}
        self.no_unir = cfg.get("no_unir", [])
        self.equipos_bd = equipos_bd
        self.clubes: dict[str, dict] = {}
        self.nombres: dict[str, Counter] = defaultdict(Counter)
        self.alias_vistos: set[tuple[str, str, str, str]] = set()
        self.sin_casar: set[tuple[str, str]] = set()

    @staticmethod
    def _k(txt: str) -> str:
        return txt

    def clave(self, nombre: str, pais: str, fuente: str) -> str | None:
        norm = normalizar(nombre)
        if not norm:
            raise ErrorCarga(f"nombre de club vacío tras normalizar: {nombre!r} ({pais})")
        k = self.alias.get(f"{pais}|{norm}", f"{pais}|{norm}")
        norm = k.split("|", 1)[1]
        equipo_id = None
        if pais == "ESP":
            if norm in self.espanoles:
                equipo_id = self.espanoles[norm]
                if self.equipos_bd is not None and equipo_id not in self.equipos_bd:
                    raise ErrorCarga(f"{nombre!r} apunta a equipos.id {equipo_id!r}, que no existe en la tabla equipos")
                clave = f"{equipo_id}|ESP"
            elif norm in self.sin_equipo:
                clave = f"{norm}|ESP"
            else:
                self.sin_casar.add((nombre, pais))
                return None
        else:
            clave = f"{norm}|{pais}"
        self.clubes.setdefault(clave, {"pais": pais, "equipo_id": equipo_id})
        self.nombres[clave][nombre] += 1
        self.alias_vistos.add((nombre, pais, fuente, clave))
        return clave

    def nombre(self, clave: str) -> str:
        c = self.nombres[clave]
        return sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


def resolver_clubes(filas: list[dict], clubes: Clubes) -> None:
    for p in filas:
        p["local_id"] = clubes.clave(p["local_nombre"], p["local_pais"], p["fuente"])
        p["visitante_id"] = clubes.clave(p["visit_nombre"], p["visit_pais"], p["fuente"])
    if clubes.sin_casar:
        lista = "\n".join(f"  - {n} ({c})" for n, c in sorted(clubes.sin_casar, key=lambda x: (x[1], x[0])))
        raise ErrorCarga("Clubes españoles sin casar con equipos (añadir a 'espanoles' o 'espanoles_sin_equipo' en "
                         f"alias_clubes.json):\n{lista}")


def completar_ida_vuelta(filas: list[dict]) -> None:
    """Etiqueta ida/vuelta/único en eliminatorias y clasificatoria donde la fuente no lo dice."""
    grupos: dict[tuple, list[dict]] = defaultdict(list)
    for p in filas:
        if p["fase"] in ("eliminatoria", "clasificatoria") and p["ida_vuelta"] is None:
            grupos[(p["temporada"], p["clasificatoria"], p["ronda"], frozenset((p["local_id"], p["visitante_id"])))].append(p)
    for lst in grupos.values():
        lst.sort(key=lambda p: p["fecha"])
        if len(lst) == 1:
            lst[0]["ida_vuelta"] = "unico"
        elif len(lst) == 2:
            lst[0]["ida_vuelta"], lst[1]["ida_vuelta"] = "ida", "vuelta"
        else:
            for p in lst:
                p["comentarios"] = (p["comentarios"] or "") + f" [{len(lst)} partidos entre los mismos clubes en la ronda; ida/vuelta sin asignar]"


# ---------------------------------------------------------------- contraste entre fuentes

def contrastar(of_filas: list[dict], fc_por_temp: dict[str, list[dict]], clubes: Clubes) -> list[dict]:
    """Empareja por (local, visitante, fecha ±1 día) openfootball con footballcsv y compara marcadores."""
    res: list[dict] = []
    for t, fc in sorted(fc_por_temp.items()):
        for p in fc:
            p["local_id"] = clubes.clave(p["local_nombre"], p["local_pais"], p["fuente"])
            p["visitante_id"] = clubes.clave(p["visit_nombre"], p["visit_pais"], p["fuente"])
        base = [p for p in of_filas if p["temporada"] == t and not p["clasificatoria"]]
        usados: set[int] = set()
        for p in base:
            elegido = None
            for invertido in (False, True):  # finales en campo neutral: las fuentes pueden invertir local y visitante
                a_id, b_id = (p["visitante_id"], p["local_id"]) if invertido else (p["local_id"], p["visitante_id"])
                cand = [i for i, q in enumerate(fc) if i not in usados and q["local_id"] == a_id and q["visitante_id"] == b_id
                        and abs((date.fromisoformat(q["fecha"]) - date.fromisoformat(p["fecha"])).days) <= 1]
                if cand:
                    elegido = (min(cand, key=lambda i: abs((date.fromisoformat(fc[i]["fecha"]) - date.fromisoformat(p["fecha"])).days)),
                               invertido)
                    break
            if elegido is None:
                res.append(dict(temporada=t, fecha=p["fecha"], local_id=p["local_id"], visitante_id=p["visitante_id"],
                                estado="solo_openfootball", detalle=""))
                continue
            i, invertido = elegido
            usados.add(i)
            q = fc[i]
            difs, notas = [], []
            if invertido:
                notas.append("local y visitante invertidos entre fuentes")
            if q["fecha"] != p["fecha"]:
                difs.append(f"fecha {p['fecha']} vs {q['fecha']}")
            for campo, (cl, cv) in {"FT": ("gl", "gv"), "HT": ("htl", "htv"), "prórroga": ("etl", "etv"),
                                    "penaltis": ("pl", "pv")}.items():
                va = (p[cl], p[cv])
                vb = (q[cv], q[cl]) if invertido else (q[cl], q[cv])
                if va == vb:
                    continue
                if campo == "HT" and va[0] is None:
                    notas.append("HT ausente en openfootball")
                else:
                    difs.append(f"{campo} {_fmt(va)} vs {_fmt(vb)}")
            estado = "discrepa" if difs else ("coincide_sin_ht" if "HT ausente en openfootball" in notas else "coincide")
            res.append(dict(temporada=t, fecha=p["fecha"], local_id=p["local_id"], visitante_id=p["visitante_id"],
                            estado=estado, detalle="; ".join(difs + notas)))
        for i, q in enumerate(fc):
            if i not in usados:
                res.append(dict(temporada=t, fecha=q["fecha"], local_id=q["local_id"], visitante_id=q["visitante_id"],
                                estado="solo_footballcsv", detalle=""))
    return res


def _fmt(v: tuple) -> str:
    return "-" if v[0] is None else f"{v[0]}-{v[1]}"


# ---------------------------------------------------------------- validaciones previas

def validar_filas(filas: list[dict], fu: dict) -> list[str]:
    """Problemas que impiden cargar (duplicados, recuentos que no cuadran, resultados vacíos)."""
    problemas: list[str] = []
    vistos: Counter = Counter()
    for p in filas:
        vistos[(p["temporada"], p["clasificatoria"], p["ronda"], p["fecha"], p["local_id"], p["visitante_id"])] += 1
        if p["gl"] is None or p["gv"] is None:
            problemas.append(f"sin goles FT: {p['archivo']}:{p['linea']}")
        if p["local_id"] == p["visitante_id"]:
            problemas.append(f"mismo club como local y visitante: {p['archivo']}:{p['linea']}")
    problemas += [f"duplicado {k}: {n} filas" for k, n in vistos.items() if n > 1]
    por_temp = Counter(p["temporada"] for p in filas if not p["clasificatoria"])
    for t in temporadas():
        n_esp, _ = esperado(t)
        if por_temp[t] != n_esp:
            problemas.append(f"{t}: {por_temp[t]} partidos de fase principal, esperados {n_esp}")
    for (clave, t), n in sorted(fu["cabecera"].items()):
        fich = f"{t}_{'cl' if clave == 'of' else 'clq'}.txt"
        real = len(fu[clave].get(t, [])) + sum(1 for a, _ in fu["avisos"] if a == fich)
        if real != n:
            problemas.append(f"{fich}: la cabecera de openfootball dice {n} partidos y se leyeron {real} (incluidos avisos)")
    return problemas


# ---------------------------------------------------------------- escritura

def escribir(con: sqlite3.Connection, filas: list[dict], clubes: Clubes, contraste: list[dict], avisos: list[tuple]) -> None:
    for t in TABLAS:
        con.execute(f"DROP TABLE IF EXISTS {t}")
    con.execute("DROP VIEW IF EXISTS champions_partidos_espanoles")
    con.executescript(ESQUEMA.read_text(encoding="utf-8"))
    con.execute("""CREATE TABLE champions_contraste (
        temporada TEXT NOT NULL, fecha TEXT NOT NULL, local_id TEXT NOT NULL, visitante_id TEXT NOT NULL,
        estado TEXT NOT NULL CHECK (estado IN ('coincide','coincide_sin_ht','discrepa','solo_openfootball','solo_footballcsv')),
        detalle TEXT NOT NULL)""")
    con.executemany("INSERT INTO champions_clubes VALUES (?,?,?,?)",
                    [(k, clubes.nombre(k), v["pais"], v["equipo_id"]) for k, v in sorted(clubes.clubes.items())])
    con.executemany("INSERT INTO champions_alias_club VALUES (?,?,?,?)", sorted(clubes.alias_vistos))
    orden = sorted(filas, key=lambda p: (p["temporada"], p["clasificatoria"] == 0, p["fecha"], p["hora"] or "", p["local_id"]))
    for p in orden:
        con.execute(
            "INSERT INTO champions_partidos (temporada,clasificatoria,fase,ronda,grupo,jornada,ida_vuelta,fecha,hora,local_id,"
            "visitante_id,goles_local,goles_visitante,goles_ht_local,goles_ht_visitante,prorroga_local,prorroga_visitante,"
            "penaltis_local,penaltis_visitante,comentarios,fuente,licencia,url,archivo_origen) VALUES "
            "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (p["temporada"], p["clasificatoria"], p["fase"], p["ronda"], p["grupo"], p["jornada"], p["ida_vuelta"], p["fecha"],
             p["hora"], p["local_id"], p["visitante_id"], p["gl"], p["gv"], p["htl"], p["htv"], p["etl"], p["etv"], p["pl"],
             p["pv"], (p["comentarios"] or None), p["fuente"], LICENCIA, p["url"], p["archivo"]))
    con.executemany("INSERT INTO champions_contraste VALUES (?,?,?,?,?,?)",
                    [(c["temporada"], c["fecha"], c["local_id"], c["visitante_id"], c["estado"], c["detalle"]) for c in contraste])
    con.executemany("INSERT INTO champions_incidencias VALUES (?,?)", avisos)
    con.commit()


def cargar(ruta_bd: Path = RUTA_BD, cache: Path = CACHE, ruta_alias: Path = ALIAS) -> dict:
    if not ruta_bd.exists():
        raise ErrorCarga(f"no existe {ruta_bd}: ejecuta antes python src/bd/cargar.py (fase 1)")
    con = sqlite3.connect(ruta_bd)
    try:
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='equipos'").fetchone():
            raise ErrorCarga("la BD no tiene la tabla equipos: ejecuta antes python src/bd/cargar.py (fase 1)")
        equipos_bd = {r[0] for r in con.execute("SELECT id FROM equipos")}
        fu = leer_fuentes(cache)
        if not fu["of"] and not fu["fc"]:
            raise ErrorCarga(f"caché vacía en {cache}: ejecuta python src/bd/champions/descargar_champions.py")
        filas, para_contrastar = seleccionar(fu)
        clubes = Clubes(ruta_alias, equipos_bd)
        resolver_clubes(filas, clubes)
        completar_ida_vuelta(filas)
        problemas = validar_filas(filas, fu)
        if problemas:
            raise ErrorCarga("Validación fallida:\n" + "\n".join(f"  - {p}" for p in problemas))
        clubes_c = Clubes(ruta_alias, equipos_bd)  # instancia aparte: los nombres de footballcsv del solape no crean clubes
        contraste = contrastar(filas, para_contrastar, clubes_c)
        if clubes_c.sin_casar:
            raise ErrorCarga(f"clubes españoles sin casar en footballcsv del solape: {sorted(clubes_c.sin_casar)}")
        escribir(con, filas, clubes, contraste, fu["avisos"])
        return {"partidos": len(filas), "clubes": len(clubes.clubes), "avisos": len(fu["avisos"]), "contraste": len(contraste)}
    finally:
        con.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bd", type=Path, default=RUTA_BD)
    ap.add_argument("--sin-informe", action="store_true")
    a = ap.parse_args()
    try:
        r = cargar(a.bd)
    except ErrorCarga as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print(f"Champions cargada: {r['partidos']} partidos, {r['clubes']} clubes, {r['avisos']} avisos de fuente, "
          f"{r['contraste']} filas de contraste.")
    if not a.sin_informe:
        import informe_champions
        print("Informe:", informe_champions.generar(a.bd))
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(main())
