-- Resume las comparaciones de la más nueva a la más vieja: escenario, parámetros de ACO y corridas por algoritmo (las de ACO).
CREATE OR REPLACE FUNCTION fn_listar_comparaciones_algoritmos()
RETURNS TABLE (
    id integer, creada_en timestamptz, instituciones integer, vehiculos integer, capacidad_camion integer,
    dias_habiles integer, hormigas integer, iteraciones integer, alfa double precision, beta double precision,
    rho double precision, p_mejor double precision, corridas integer
)
LANGUAGE sql STABLE AS $$
    SELECT c.id, c.creada_en, c.instituciones, c.vehiculos, c.capacidad_camion, c.dias_habiles,
           c.hormigas, c.iteraciones, c.alfa, c.beta, c.rho, c.p_mejor,
           (SELECT count(*) FROM corrida_comparacion co WHERE co.comparacion_id = c.id AND co.algoritmo = 'aco')::integer
    FROM comparacion_algoritmos c
    ORDER BY c.creada_en DESC, c.id DESC;
$$;
