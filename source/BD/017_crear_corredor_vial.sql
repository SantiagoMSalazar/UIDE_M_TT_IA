CREATE TABLE corredor_vial (
    id                integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_ecu911         text NOT NULL UNIQUE CHECK (btrim(id_ecu911) <> ''),
    descripcion       text NOT NULL CHECK (btrim(descripcion) <> ''),
    geometria         jsonb NOT NULL CHECK (jsonb_typeof(geometria) = 'array'),
    estado_forzado_id integer REFERENCES estado_via (id)
);
