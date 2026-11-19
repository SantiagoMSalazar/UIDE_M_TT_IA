CREATE TABLE bodega (
    id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id    integer NOT NULL REFERENCES auth_user (id) ON DELETE CASCADE,
    nombre        text NOT NULL CHECK (char_length(nombre) BETWEEN 1 AND 80),
    latitud       double precision NOT NULL CHECK (latitud BETWEEN -90 AND 90),
    longitud      double precision NOT NULL CHECK (longitud BETWEEN -180 AND 180),
    hora_salida_s integer NOT NULL CHECK (hora_salida_s BETWEEN 0 AND 86399),
    principal     boolean NOT NULL DEFAULT false,
    UNIQUE (usuario_id, nombre)
);
CREATE UNIQUE INDEX bodega_una_principal_por_usuario ON bodega (usuario_id) WHERE principal;
