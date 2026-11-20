-- Devuelve la ejecución de fn_obtener_ejecucion_ruteo_flota con el horario de visita y la salida de cada ruta (NULL en las anteriores), o NULL si no existe.
CREATE OR REPLACE FUNCTION fn_obtener_ejecucion_ruteo_horario(p_id integer)
RETURNS jsonb
LANGUAGE sql STABLE AS $$
    SELECT b.ejecucion || jsonb_build_object(
        'hora_inicio_visita_s', e.hora_inicio_visita_s,
        'hora_fin_visita_s', e.hora_fin_visita_s,
        'rutas', COALESCE((
            SELECT jsonb_agg(r.ruta || jsonb_build_object('salida_s', re.salida_s) ORDER BY re.numero)
            FROM jsonb_array_elements(b.ejecucion->'rutas') AS r (ruta)
            JOIN ruta_ejecucion re ON re.ejecucion_id = e.id AND re.numero = (r.ruta->>'numero')::integer
        ), '[]'::jsonb)
    )
    FROM ejecucion_ruteo e CROSS JOIN LATERAL (SELECT fn_obtener_ejecucion_ruteo_flota(e.id) AS ejecucion) b
    WHERE e.id = p_id;
$$;
