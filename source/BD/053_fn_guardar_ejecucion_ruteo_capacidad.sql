-- Guarda la ejecución con fn_guardar_ejecucion_ruteo_bodega, la capacidad del camión, los kits de cada parada y los kits pendientes por AMIE; devuelve su id.
CREATE OR REPLACE FUNCTION fn_guardar_ejecucion_ruteo_capacidad(p_ejecucion jsonb)
RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer := fn_guardar_ejecucion_ruteo_bodega(p_ejecucion);
BEGIN
    UPDATE ejecucion_ruteo SET capacidad_camion = (p_ejecucion->>'capacidad_camion')::integer WHERE id = v_id;
    UPDATE parada_ruta p SET kits = (pa.parada->>'kits')::integer
        FROM jsonb_array_elements(p_ejecucion->'rutas') AS r
        JOIN ruta_ejecucion re ON re.ejecucion_id = v_id AND re.numero = (r->>'numero')::integer
        CROSS JOIN LATERAL jsonb_array_elements(r->'paradas') WITH ORDINALITY AS pa (parada, orden)
        WHERE p.ruta_id = re.id AND p.orden = pa.orden;
    INSERT INTO pendiente_ejecucion (ejecucion_id, institucion_id, kits_pendientes)
        SELECT v_id, (SELECT i.id FROM institucion i WHERE i.amie = pe->>'amie'), (pe->>'kits_pendientes')::integer
        FROM jsonb_array_elements(p_ejecucion->'pendientes') AS pe;
    RETURN v_id;
END;
$$;
