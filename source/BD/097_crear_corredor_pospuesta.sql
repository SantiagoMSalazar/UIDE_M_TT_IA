-- Corredores cerrados que aíslan cada escuela pospuesta; cada uno es una vía registrada en la misma ejecución.
CREATE TABLE corredor_pospuesta (
    ejecucion_id   integer NOT NULL,
    institucion_id integer NOT NULL,
    corredor_id    integer NOT NULL,
    PRIMARY KEY (ejecucion_id, institucion_id, corredor_id),
    FOREIGN KEY (ejecucion_id, institucion_id) REFERENCES pospuesta_ejecucion (ejecucion_id, institucion_id) ON DELETE CASCADE,
    FOREIGN KEY (ejecucion_id, corredor_id) REFERENCES via_ejecucion (ejecucion_id, corredor_id) ON DELETE CASCADE
);
