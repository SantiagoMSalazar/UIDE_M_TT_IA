CREATE TABLE estado_corredor_consulta (
    consulta_id   integer NOT NULL REFERENCES consulta_vias (id) ON DELETE CASCADE,
    corredor_id   integer NOT NULL REFERENCES corredor_vial (id) ON DELETE CASCADE,
    estado_via_id integer NOT NULL REFERENCES estado_via (id),
    observaciones text NOT NULL,
    PRIMARY KEY (consulta_id, corredor_id)
);
