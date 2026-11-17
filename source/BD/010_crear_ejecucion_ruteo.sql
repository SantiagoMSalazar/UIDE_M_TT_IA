CREATE TABLE ejecucion_ruteo (
    id                    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    creada_en             timestamptz NOT NULL DEFAULT now(),
    vehiculos             integer NOT NULL CHECK (vehiculos >= 1),
    dias_habiles          integer NOT NULL CHECK (dias_habiles >= 1),
    max_escuelas_por_ruta integer NOT NULL CHECK (max_escuelas_por_ruta >= 1),
    hormigas              integer NOT NULL CHECK (hormigas >= 1),
    iteraciones           integer NOT NULL CHECK (iteraciones >= 1),
    semilla               bigint NOT NULL CHECK (semilla >= 0),
    distancia_total_m     double precision NOT NULL CHECK (distancia_total_m >= 0),
    factible              boolean NOT NULL,
    duracion_s            double precision NOT NULL CHECK (duracion_s >= 0)
);
