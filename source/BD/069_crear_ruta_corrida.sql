-- Ruta programada de la mejor corrida de cada algoritmo, con su día y vehículo.
CREATE TABLE ruta_corrida (
    id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    corrida_id  integer NOT NULL REFERENCES corrida_comparacion (id) ON DELETE CASCADE,
    numero      integer NOT NULL CHECK (numero >= 1),
    dia         integer NOT NULL CHECK (dia >= 1),
    vehiculo    integer NOT NULL CHECK (vehiculo >= 1),
    distancia_m double precision NOT NULL CHECK (distancia_m >= 0),
    UNIQUE (corrida_id, numero)
);
