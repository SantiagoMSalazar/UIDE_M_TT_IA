CREATE TABLE bodega_ejecucion (
    ejecucion_id  integer PRIMARY KEY REFERENCES ejecucion_ruteo (id) ON DELETE CASCADE,
    bodega_id     integer NOT NULL,
    nombre        text NOT NULL CHECK (char_length(nombre) BETWEEN 1 AND 80),
    latitud       double precision NOT NULL CHECK (latitud BETWEEN -90 AND 90),
    longitud      double precision NOT NULL CHECK (longitud BETWEEN -180 AND 180),
    hora_salida_s integer NOT NULL CHECK (hora_salida_s BETWEEN 0 AND 86399)
);
