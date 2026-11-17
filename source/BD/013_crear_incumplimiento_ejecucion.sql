CREATE TABLE incumplimiento_ejecucion (
    id           integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ejecucion_id integer NOT NULL REFERENCES ejecucion_ruteo (id) ON DELETE CASCADE,
    orden        integer NOT NULL CHECK (orden >= 1),
    mensaje      text NOT NULL CHECK (btrim(mensaje) <> ''),
    UNIQUE (ejecucion_id, orden)
);
