CREATE TABLE consulta_vias (
    id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    consultada_en timestamptz NOT NULL DEFAULT now()
);
