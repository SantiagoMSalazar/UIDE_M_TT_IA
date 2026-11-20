-- Suma por AMIE los kits registrados en las paradas de las ejecuciones del ciclo; solo las escuelas con algún registro, ordenadas por AMIE.
CREATE OR REPLACE FUNCTION fn_listar_entregas_ciclo(p_ciclo_id integer)
RETURNS TABLE (amie text, kits bigint)
LANGUAGE sql STABLE AS $$
    SELECT i.amie, sum(ep.kits)
    FROM entrega_parada ep
    JOIN parada_ruta p ON p.id = ep.parada_id
    JOIN ruta_ejecucion r ON r.id = p.ruta_id
    JOIN ejecucion_ruteo e ON e.id = r.ejecucion_id
    JOIN institucion i ON i.id = p.institucion_id
    WHERE e.ciclo_id = p_ciclo_id
    GROUP BY i.amie ORDER BY i.amie;
$$;
