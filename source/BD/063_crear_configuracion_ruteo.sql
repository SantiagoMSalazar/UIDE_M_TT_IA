-- Configuración vigente única de la planificación: sin fila rigen los valores por defecto del dominio.
CREATE TABLE configuracion_ruteo (
    id             boolean PRIMARY KEY DEFAULT true CHECK (id),
    dias_habiles   integer NOT NULL CHECK (dias_habiles BETWEEN 1 AND 60),
    hormigas       integer NOT NULL CHECK (hormigas >= 1),
    iteraciones    integer NOT NULL CHECK (iteraciones >= 1),
    alfa           double precision NOT NULL CHECK (alfa >= 0),
    beta           double precision NOT NULL CHECK (beta >= 0),
    rho            double precision NOT NULL CHECK (rho > 0 AND rho <= 1),
    p_mejor        double precision NOT NULL CHECK (p_mejor > 0 AND p_mejor < 1),
    semilla        integer NOT NULL CHECK (semilla >= 0),
    comparacion_id integer
);
