-- Parada de una ruta de corrida, en orden, con la hora de fin de servicio y los kits entregados.
CREATE TABLE parada_corrida (
    id             integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ruta_id        integer NOT NULL REFERENCES ruta_corrida (id) ON DELETE CASCADE,
    orden          integer NOT NULL CHECK (orden >= 1),
    institucion_id integer NOT NULL REFERENCES institucion (id),
    fin_servicio_s integer NOT NULL CHECK (fin_servicio_s >= 0),
    kits           integer NOT NULL CHECK (kits >= 0),
    UNIQUE (ruta_id, orden)
);
