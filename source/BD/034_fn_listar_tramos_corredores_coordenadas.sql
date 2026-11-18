-- Lista los pares de nodos de fn_listar_tramos_corredores con la coordenada de cada nodo (NULL si no está en nodo_osm), en el mismo orden.
CREATE OR REPLACE FUNCTION fn_listar_tramos_corredores_coordenadas()
RETURNS TABLE (
    id_ecu911 text, nodo_desde bigint, nodo_hasta bigint,
    latitud_desde double precision, longitud_desde double precision,
    latitud_hasta double precision, longitud_hasta double precision
)
LANGUAGE sql STABLE AS $$
    SELECT t.id_ecu911, t.nodo_desde, t.nodo_hasta, d.latitud, d.longitud, h.latitud, h.longitud
    FROM fn_listar_tramos_corredores() t
    LEFT JOIN nodo_osm d ON d.id = t.nodo_desde
    LEFT JOIN nodo_osm h ON h.id = t.nodo_hasta
    ORDER BY t.id_ecu911, t.nodo_desde, t.nodo_hasta;
$$;
