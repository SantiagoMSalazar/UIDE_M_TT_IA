CREATE TABLE via_ejecucion (
    ejecucion_id  integer NOT NULL REFERENCES ejecucion_ruteo (id) ON DELETE CASCADE,
    corredor_id   integer NOT NULL REFERENCES corredor_vial (id) ON DELETE CASCADE,
    estado_via_id integer REFERENCES estado_via (id),
    PRIMARY KEY (ejecucion_id, corredor_id)
);
