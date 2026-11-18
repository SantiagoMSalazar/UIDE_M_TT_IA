CREATE TABLE poblado_corredor (
    corredor_id integer NOT NULL REFERENCES corredor_vial (id) ON DELETE CASCADE,
    latitud     double precision NOT NULL CHECK (latitud BETWEEN -90 AND 90),
    longitud    double precision NOT NULL CHECK (longitud BETWEEN -180 AND 180),
    PRIMARY KEY (corredor_id, latitud, longitud)
);
