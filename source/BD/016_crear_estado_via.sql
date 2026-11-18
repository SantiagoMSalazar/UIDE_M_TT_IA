CREATE TABLE estado_via (
    id     integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre text NOT NULL UNIQUE CHECK (btrim(nombre) <> '')
);
