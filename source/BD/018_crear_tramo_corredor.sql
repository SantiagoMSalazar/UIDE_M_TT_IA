CREATE TABLE tramo_corredor (
    corredor_id integer NOT NULL REFERENCES corredor_vial (id) ON DELETE CASCADE,
    nodo_desde  bigint NOT NULL,
    nodo_hasta  bigint NOT NULL CHECK (nodo_hasta <> nodo_desde),
    PRIMARY KEY (corredor_id, nodo_desde, nodo_hasta)
);
