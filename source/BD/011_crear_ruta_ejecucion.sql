CREATE TABLE ruta_ejecucion (
    id           integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ejecucion_id integer NOT NULL REFERENCES ejecucion_ruteo (id) ON DELETE CASCADE,
    numero       integer NOT NULL CHECK (numero >= 1),
    dia          integer NOT NULL CHECK (dia >= 1),
    vehiculo     integer NOT NULL CHECK (vehiculo >= 1),
    distancia_m  double precision NOT NULL CHECK (distancia_m >= 0),
    UNIQUE (ejecucion_id, numero)
);
