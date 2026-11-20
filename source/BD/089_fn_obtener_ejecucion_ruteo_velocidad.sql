-- Devuelve la ejecución de fn_obtener_ejecucion_ruteo_horario con la velocidad segura y el margen de contratiempos (NULL en las anteriores), o NULL si no existe.
CREATE OR REPLACE FUNCTION fn_obtener_ejecucion_ruteo_velocidad(p_id integer)
RETURNS jsonb
LANGUAGE sql STABLE AS $$
    SELECT fn_obtener_ejecucion_ruteo_horario(e.id) || jsonb_build_object(
        'velocidad_segura_kmh', e.velocidad_segura_kmh, 'margen_contratiempos_pct', e.margen_contratiempos_pct
    )
    FROM ejecucion_ruteo e
    WHERE e.id = p_id;
$$;
