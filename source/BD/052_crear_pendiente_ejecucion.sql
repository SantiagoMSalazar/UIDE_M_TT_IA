CREATE TABLE pendiente_ejecucion (
    ejecucion_id    integer NOT NULL REFERENCES ejecucion_ruteo (id) ON DELETE CASCADE,
    institucion_id  integer NOT NULL REFERENCES institucion (id),
    kits_pendientes integer NOT NULL CHECK (kits_pendientes > 0),
    PRIMARY KEY (ejecucion_id, institucion_id)
);
