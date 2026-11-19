-- La comparación de origen de la configuración vigente pasa a ser una clave foránea; antes de este script no había comparaciones guardadas.
UPDATE configuracion_ruteo SET comparacion_id = NULL;

ALTER TABLE configuracion_ruteo
    ADD CONSTRAINT configuracion_ruteo_comparacion_id_fkey
    FOREIGN KEY (comparacion_id) REFERENCES comparacion_algoritmos (id);
