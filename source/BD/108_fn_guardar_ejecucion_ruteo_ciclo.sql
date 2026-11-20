-- Guarda la ejecución con fn_guardar_ejecucion_ruteo_pospuestas y el ciclo de entregas en que se planificó (null sin ciclo); devuelve su id.
CREATE OR REPLACE FUNCTION fn_guardar_ejecucion_ruteo_ciclo(p_ejecucion jsonb)
RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer := fn_guardar_ejecucion_ruteo_pospuestas(p_ejecucion);
BEGIN
    UPDATE ejecucion_ruteo SET ciclo_id = (p_ejecucion->>'ciclo_id')::integer WHERE id = v_id;
    RETURN v_id;
END;
$$;
