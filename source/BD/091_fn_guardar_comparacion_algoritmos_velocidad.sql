-- Guarda la comparación con fn_guardar_comparacion_algoritmos_horario y su velocidad segura y margen de contratiempos; devuelve su id.
CREATE OR REPLACE FUNCTION fn_guardar_comparacion_algoritmos_velocidad(p_comparacion jsonb)
RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer := fn_guardar_comparacion_algoritmos_horario(p_comparacion);
BEGIN
    UPDATE comparacion_algoritmos
        SET velocidad_segura_kmh = (p_comparacion->>'velocidad_segura_kmh')::integer,
            margen_contratiempos_pct = (p_comparacion->>'margen_contratiempos_pct')::integer
        WHERE id = v_id;
    RETURN v_id;
END;
$$;
