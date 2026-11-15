-- Fase 2: UEFA Champions League / Copa de Europa 1992/93-2025/26 (CC0: footballcsv y openfootball).
-- Tablas propias (prefijo champions_); no tocan equipos, alias_equipo, partidos ni ninguna tabla de la fase 1.
-- Se recrean enteras con `python src/bd/champions/cargar_champions.py` (DROP + CREATE: idempotente).

-- Clave = nombre normalizado + país ('real madrid|ESP'); los clubes españoles enlazados usan la clave
-- interna de equipos ('Ath Madrid|ESP'). equipo_id solo está informado en clubes españoles que existen en equipos.
CREATE TABLE champions_clubes (
    clave      TEXT PRIMARY KEY,
    nombre     TEXT NOT NULL,           -- nombre más frecuente en las fuentes
    pais       TEXT NOT NULL,           -- código UEFA/FIFA de tres letras de la fuente (ESP, ENG, GER...)
    equipo_id  TEXT REFERENCES equipos(id)
);

-- Nombres tal cual vienen en cada fuente -> club (trazabilidad de la unificación).
CREATE TABLE champions_alias_club (
    alias      TEXT NOT NULL,
    pais       TEXT NOT NULL,
    fuente     TEXT NOT NULL,
    club_clave TEXT NOT NULL REFERENCES champions_clubes(clave),
    PRIMARY KEY (alias, pais, fuente)
);

-- goles_* = marcador a los 90 minutos (FT); *_ht = descanso; *_prorroga = marcador TOTAL tras la prórroga (si la hubo);
-- penaltis_* = tanda de penaltis (si la hubo). local = primer club citado en la fuente (no implica sede: las finales son en campo neutral).
CREATE TABLE champions_partidos (
    id                  INTEGER PRIMARY KEY,
    temporada           TEXT NOT NULL,             -- '2011-12'
    clasificatoria      INTEGER NOT NULL CHECK (clasificatoria IN (0, 1)),  -- 1 = ronda previa/clasificatoria
    fase                TEXT NOT NULL CHECK (fase IN ('clasificatoria','grupos','liga','eliminatoria')),
    ronda               TEXT NOT NULL,             -- 'Fase de grupos', 'Octavos', 'Final', 'Previa 2'...
    grupo               TEXT,                      -- letra, si la fuente la da
    jornada             INTEGER,                   -- jornada de grupo/liga si la fuente la da
    ida_vuelta          TEXT CHECK (ida_vuelta IN ('ida','vuelta','unico','desempate')),
    fecha               TEXT NOT NULL,             -- ISO aaaa-mm-dd
    hora                TEXT,                      -- hh:mm tal cual la fuente (openfootball); footballcsv no la da
    local_id            TEXT NOT NULL REFERENCES champions_clubes(clave),
    visitante_id        TEXT NOT NULL REFERENCES champions_clubes(clave),
    goles_local         INTEGER NOT NULL,
    goles_visitante     INTEGER NOT NULL,
    goles_ht_local      INTEGER,
    goles_ht_visitante  INTEGER,
    prorroga_local      INTEGER,
    prorroga_visitante  INTEGER,
    penaltis_local      INTEGER,
    penaltis_visitante  INTEGER,
    comentarios         TEXT,
    fuente              TEXT NOT NULL,
    licencia            TEXT NOT NULL,
    url                 TEXT NOT NULL,
    archivo_origen      TEXT NOT NULL,
    UNIQUE (temporada, clasificatoria, ronda, fecha, local_id, visitante_id)
);
CREATE INDEX ix_champions_temp ON champions_partidos (temporada, clasificatoria, fecha);
CREATE INDEX ix_champions_local ON champions_partidos (local_id);
CREATE INDEX ix_champions_visit ON champions_partidos (visitante_id);

-- Avisos del análisis de las fuentes (líneas sin resultado, formatos raros...). Se vuelcan al informe.
CREATE TABLE champions_incidencias (
    archivo  TEXT NOT NULL,
    motivo   TEXT NOT NULL
);

-- Partidos con algún club español enlazado a equipos (para cruzar con la liga).
CREATE VIEW champions_partidos_espanoles AS
SELECT p.*, cl.equipo_id AS local_equipo_id, cv.equipo_id AS visitante_equipo_id
FROM champions_partidos p
JOIN champions_clubes cl ON cl.clave = p.local_id
JOIN champions_clubes cv ON cv.clave = p.visitante_id
WHERE cl.equipo_id IS NOT NULL OR cv.equipo_id IS NOT NULL;
