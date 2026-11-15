-- Esquema de la base de datos local (fase 1: Primera y Segunda, fuente Football-Data).
-- Se recrea entera con `python src/bd/cargar.py`.
PRAGMA foreign_keys = ON;

CREATE TABLE competiciones (
    id      TEXT PRIMARY KEY,          -- 'SP1', 'SP2' (código de Football-Data)
    nombre  TEXT NOT NULL,
    nivel   INTEGER NOT NULL           -- 1 = Primera, 2 = Segunda
);

-- Clave interna estable = nombre Football-Data actual del proyecto (p. ej. 'Ath Madrid').
CREATE TABLE equipos (
    id      TEXT PRIMARY KEY,
    nombre  TEXT NOT NULL
);

-- Nombres alternativos: variantes de Football-Data entre temporadas y la clave normalizada
-- del modelo (modelo_base.team_key). Las fases siguientes añadirán SELAE, ClubElo, etc.
CREATE TABLE alias_equipo (
    alias      TEXT NOT NULL,
    fuente     TEXT NOT NULL,
    equipo_id  TEXT NOT NULL REFERENCES equipos(id),
    PRIMARY KEY (alias, fuente)
);

CREATE TABLE partidos (
    id               INTEGER PRIMARY KEY,
    competicion_id   TEXT NOT NULL REFERENCES competiciones(id),
    temporada        TEXT NOT NULL,     -- '2026-27'
    jornada_aprox    INTEGER,           -- máx. del nº de partido de local y visitante (Football-Data no da jornada)
    fecha            TEXT NOT NULL,     -- ISO aaaa-mm-dd
    hora             TEXT,              -- hh:mm (solo desde 2019/20 aprox.)
    local_id         TEXT NOT NULL REFERENCES equipos(id),
    visitante_id     TEXT NOT NULL REFERENCES equipos(id),
    goles_local      INTEGER NOT NULL,
    goles_visitante  INTEGER NOT NULL,
    goles_ht_local       INTEGER,
    goles_ht_visitante   INTEGER,
    resultado        TEXT NOT NULL CHECK (resultado IN ('1','X','2')),  -- FTR de la fuente (H/D/A -> 1/X/2)
    fuente           TEXT NOT NULL,
    licencia         TEXT NOT NULL,
    url              TEXT NOT NULL,
    archivo_origen   TEXT NOT NULL,
    UNIQUE (competicion_id, temporada, fecha, local_id, visitante_id)
);
CREATE INDEX ix_partidos_temp ON partidos (competicion_id, temporada, fecha);

-- Cuotas 1X2 de Football-Data. tipo = 'apertura' (columnas sin C) o 'cierre' (con C).
-- casa: B365, BW, IW, LB, PS, WH, VC, ..., Avg (media), Max (máxima). BbAv/BbMx antiguos se guardan como Avg/Max.
CREATE TABLE cuotas (
    partido_id  INTEGER NOT NULL REFERENCES partidos(id),
    casa        TEXT NOT NULL,
    tipo        TEXT NOT NULL CHECK (tipo IN ('apertura','cierre')),
    h           REAL NOT NULL,
    d           REAL NOT NULL,
    a           REAL NOT NULL,
    PRIMARY KEY (partido_id, casa, tipo)
);

CREATE TABLE estadisticas_partido (
    partido_id          INTEGER PRIMARY KEY REFERENCES partidos(id),
    tiros_local         INTEGER, tiros_visitante         INTEGER,
    tiros_puerta_local  INTEGER, tiros_puerta_visitante  INTEGER,
    faltas_local        INTEGER, faltas_visitante        INTEGER,
    corners_local       INTEGER, corners_visitante       INTEGER,
    amarillas_local     INTEGER, amarillas_visitante     INTEGER,
    rojas_local         INTEGER, rojas_visitante         INTEGER,
    xg_local            REAL,    xg_visitante            REAL
);

-- Filas de los CSV que no se cargaron (vacías, duplicadas, ilegibles...). Se vuelcan al informe.
CREATE TABLE incidencias_carga (
    archivo  TEXT NOT NULL,
    linea    INTEGER,
    motivo   TEXT NOT NULL
);
