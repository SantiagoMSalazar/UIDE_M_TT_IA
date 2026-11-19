-- Corrida de un algoritmo en una comparación: una por semilla en ACO y GWO y una sin semilla en Clarke-Wright y OR-Tools.
CREATE TABLE corrida_comparacion (
    id             integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    comparacion_id integer NOT NULL REFERENCES comparacion_algoritmos (id) ON DELETE CASCADE,
    algoritmo      text NOT NULL CHECK (algoritmo IN ('aco', 'gwo', 'clarke_wright', 'ortools')),
    semilla        integer CHECK (semilla >= 0),
    distancia_m    double precision NOT NULL CHECK (distancia_m >= 0),
    rutas          integer NOT NULL CHECK (rutas >= 0),
    dias           integer NOT NULL CHECK (dias >= 0),
    factible       boolean NOT NULL,
    segundos       double precision NOT NULL CHECK (segundos >= 0),
    ventana_pct    double precision NOT NULL CHECK (ventana_pct BETWEEN 0 AND 100),
    CHECK ((algoritmo IN ('aco', 'gwo')) = (semilla IS NOT NULL)),
    UNIQUE NULLS NOT DISTINCT (comparacion_id, algoritmo, semilla)
);
