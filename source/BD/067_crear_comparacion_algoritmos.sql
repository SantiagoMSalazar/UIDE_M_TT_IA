-- Comparación de Clarke-Wright, ACO, GWO y OR-Tools guardada por comparar_algoritmos --guardar: escenario fijo, depósito y parámetros de ACO.
CREATE TABLE comparacion_algoritmos (
    id                integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    creada_en         timestamptz NOT NULL DEFAULT now(),
    instituciones     integer NOT NULL CHECK (instituciones >= 1),
    vehiculos         integer NOT NULL CHECK (vehiculos >= 1),
    capacidad_camion  integer NOT NULL CHECK (capacidad_camion >= 1),
    dias_habiles      integer NOT NULL CHECK (dias_habiles >= 1),
    deposito_latitud  double precision NOT NULL CHECK (deposito_latitud BETWEEN -90 AND 90),
    deposito_longitud double precision NOT NULL CHECK (deposito_longitud BETWEEN -180 AND 180),
    hormigas          integer NOT NULL CHECK (hormigas >= 1),
    iteraciones       integer NOT NULL CHECK (iteraciones >= 1),
    alfa              double precision NOT NULL CHECK (alfa >= 0),
    beta              double precision NOT NULL CHECK (beta >= 0),
    rho               double precision NOT NULL CHECK (rho > 0 AND rho <= 1),
    p_mejor           double precision NOT NULL CHECK (p_mejor > 0 AND p_mejor < 1)
);
