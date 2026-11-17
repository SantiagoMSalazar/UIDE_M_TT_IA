CREATE TABLE parroquia (
    id        integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    canton_id integer NOT NULL REFERENCES canton (id),
    nombre    text NOT NULL CHECK (btrim(nombre) <> ''),
    UNIQUE (canton_id, nombre)
);
