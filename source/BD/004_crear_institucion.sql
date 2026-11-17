CREATE TABLE institucion (
    id               integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    amie             text NOT NULL UNIQUE CHECK (btrim(amie) <> ''),
    nombre           text NOT NULL CHECK (btrim(nombre) <> ''),
    parroquia_id     integer NOT NULL REFERENCES parroquia (id),
    sostenimiento_id integer NOT NULL REFERENCES sostenimiento (id),
    latitud          double precision NOT NULL CHECK (latitud BETWEEN -90 AND 90),
    longitud         double precision NOT NULL CHECK (longitud BETWEEN -180 AND 180)
);
