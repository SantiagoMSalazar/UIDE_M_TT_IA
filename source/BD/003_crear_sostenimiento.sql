CREATE TABLE sostenimiento (
    id     integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre text NOT NULL UNIQUE CHECK (btrim(nombre) <> '')
);
