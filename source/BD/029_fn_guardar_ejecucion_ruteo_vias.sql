-- Guarda la ejecución con fn_guardar_ejecucion_ruteo, su versión de velocidades y el estado efectivo de cada corredor conocido; devuelve su id.
CREATE OR REPLACE FUNCTION fn_guardar_ejecucion_ruteo_vias(p_ejecucion jsonb)
RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer := fn_guardar_ejecucion_ruteo(p_ejecucion);
BEGIN
    UPDATE ejecucion_ruteo SET version_velocidades = p_ejecucion->>'version_velocidades' WHERE id = v_id;
    INSERT INTO via_ejecucion (ejecucion_id, corredor_id, estado_via_id)
        SELECT v_id, c.id, (SELECT e.id FROM estado_via e WHERE e.nombre = v->>'estado')
        FROM jsonb_array_elements(p_ejecucion->'vias') AS v
        JOIN corredor_vial c ON c.id_ecu911 = v->>'id';
    RETURN v_id;
END;
$$;
