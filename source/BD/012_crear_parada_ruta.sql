CREATE TABLE parada_ruta (
    id             integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ruta_id        integer NOT NULL REFERENCES ruta_ejecucion (id) ON DELETE CASCADE,
    orden          integer NOT NULL CHECK (orden >= 1),
    institucion_id integer NOT NULL REFERENCES institucion (id),
    fin_servicio_s integer NOT NULL CHECK (fin_servicio_s >= 0),
    UNIQUE (ruta_id, orden)
);
