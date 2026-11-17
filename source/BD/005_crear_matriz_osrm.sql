CREATE TABLE matriz_osrm (
    id           integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    clave        text NOT NULL UNIQUE CHECK (btrim(clave) <> ''),
    perfil       text NOT NULL CHECK (btrim(perfil) <> ''),
    puntos       jsonb NOT NULL CHECK (jsonb_typeof(puntos) = 'array'),
    distancias_m jsonb NOT NULL CHECK (jsonb_typeof(distancias_m) = 'array'),
    tiempos_s    jsonb NOT NULL CHECK (jsonb_typeof(tiempos_s) = 'array'),
    creada_en    timestamptz NOT NULL DEFAULT now()
);
