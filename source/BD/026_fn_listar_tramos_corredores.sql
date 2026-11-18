-- Lista los pares de nodos OSM de todos los corredores ordenados por id del ECU 911, nodo de origen y de destino.
CREATE OR REPLACE FUNCTION fn_listar_tramos_corredores()
RETURNS TABLE (id_ecu911 text, nodo_desde bigint, nodo_hasta bigint)
LANGUAGE sql STABLE AS $$
    SELECT c.id_ecu911, t.nodo_desde, t.nodo_hasta
    FROM tramo_corredor t JOIN corredor_vial c ON c.id = t.corredor_id
    ORDER BY c.id_ecu911, t.nodo_desde, t.nodo_hasta;
$$;
