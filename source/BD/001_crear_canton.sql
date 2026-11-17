CREATE TABLE canton (
    id     integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre text NOT NULL UNIQUE CHECK (btrim(nombre) <> '')
);
