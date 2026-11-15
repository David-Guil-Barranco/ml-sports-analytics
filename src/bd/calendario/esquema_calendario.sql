-- Calendario de partidos (fase 3). Se añade a la BD de la fase 1 sin tocar sus tablas.
-- Un partido por (competición, temporada, local, visitante): en liga a doble vuelta cada par se juega una vez como local.
CREATE TABLE IF NOT EXISTS calendario (
    id               INTEGER PRIMARY KEY,
    competicion_id   TEXT NOT NULL REFERENCES competiciones(id),
    temporada        TEXT NOT NULL,          -- '2026-27'
    jornada          INTEGER NOT NULL,
    fecha            TEXT,                   -- ISO aaaa-mm-dd (fecha local de España)
    hora_utc         TEXT,                   -- aaaa-mm-ddThh:mm:ssZ; NULL si la fuente no da hora
    local_id         TEXT NOT NULL REFERENCES equipos(id),
    visitante_id     TEXT NOT NULL REFERENCES equipos(id),
    estado           TEXT NOT NULL CHECK (estado IN ('programado','jugado','aplazado','otro')),
    estado_fuente    TEXT,                   -- valor original de la fuente
    resultado_fuente TEXT,                   -- 'g-g' si la fuente trae marcador (solo contraste)
    fuente           TEXT NOT NULL,
    licencia         TEXT NOT NULL,
    url              TEXT NOT NULL,
    capturado_utc    TEXT NOT NULL,
    UNIQUE (competicion_id, temporada, local_id, visitante_id),
    CHECK (local_id <> visitante_id)
);
CREATE INDEX IF NOT EXISTS ix_calendario_jornada ON calendario (competicion_id, temporada, jornada);

-- Partidos del calendario sin resultado en `partidos` (mismo par local-visitante y temporada).
-- Para una división: SELECT * FROM partidos_pendientes WHERE competicion_id = 'SP1'.
DROP VIEW IF EXISTS partidos_pendientes;
CREATE VIEW partidos_pendientes AS
SELECT c.id, c.competicion_id, c.temporada, c.jornada, c.fecha, c.hora_utc,
       c.local_id, c.visitante_id, c.estado, c.fuente
FROM calendario c
WHERE NOT EXISTS (SELECT 1 FROM partidos p
                  WHERE p.competicion_id = c.competicion_id AND p.temporada = c.temporada
                    AND p.local_id = c.local_id AND p.visitante_id = c.visitante_id)
ORDER BY c.competicion_id, c.jornada, c.fecha, c.hora_utc, c.local_id;
