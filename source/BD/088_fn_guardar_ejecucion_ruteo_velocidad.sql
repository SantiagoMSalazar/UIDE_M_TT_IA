-- Guarda la ejecución con fn_guardar_ejecucion_ruteo_horario y la velocidad segura y el margen de contratiempos usados; devuelve su id.
CREATE OR REPLACE FUNCTION fn_guardar_ejecucion_ruteo_velocidad(p_ejecucion jsonb)
RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer := fn_guardar_ejecucion_ruteo_horario(p_ejecucion);
BEGIN
    UPDATE ejecucion_ruteo
        SET velocidad_segura_kmh = (p_ejecucion->>'velocidad_segura_kmh')::integer,
            margen_contratiempos_pct = (p_ejecucion->>'margen_contratiempos_pct')::integer
        WHERE id = v_id;
    RETURN v_id;
END;
$$;
