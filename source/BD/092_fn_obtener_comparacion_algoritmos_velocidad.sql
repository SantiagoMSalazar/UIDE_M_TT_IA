-- Devuelve la comparación de fn_obtener_comparacion_algoritmos_horario con su velocidad segura y margen de contratiempos (NULL en las anteriores), o NULL si no existe.
CREATE OR REPLACE FUNCTION fn_obtener_comparacion_algoritmos_velocidad(p_id integer)
RETURNS jsonb
LANGUAGE sql STABLE AS $$
    SELECT fn_obtener_comparacion_algoritmos_horario(c.id) || jsonb_build_object(
        'velocidad_segura_kmh', c.velocidad_segura_kmh, 'margen_contratiempos_pct', c.margen_contratiempos_pct
    )
    FROM comparacion_algoritmos c
    WHERE c.id = p_id;
$$;
