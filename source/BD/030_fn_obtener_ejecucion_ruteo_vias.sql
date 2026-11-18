-- Devuelve la ejecución de fn_obtener_ejecucion_ruteo con su versión de velocidades y el estado de cada corredor por id, o NULL si no existe.
CREATE OR REPLACE FUNCTION fn_obtener_ejecucion_ruteo_vias(p_id integer)
RETURNS jsonb
LANGUAGE sql STABLE AS $$
    SELECT fn_obtener_ejecucion_ruteo(e.id) || jsonb_build_object(
        'version_velocidades', e.version_velocidades,
        'vias', COALESCE((
            SELECT jsonb_agg(jsonb_build_object(
                'id', c.id_ecu911, 'descripcion', c.descripcion, 'estado', ev.nombre
            ) ORDER BY c.id_ecu911)
            FROM via_ejecucion v
            JOIN corredor_vial c ON c.id = v.corredor_id
            LEFT JOIN estado_via ev ON ev.id = v.estado_via_id
            WHERE v.ejecucion_id = e.id
        ), '[]'::jsonb)
    )
    FROM ejecucion_ruteo e WHERE e.id = p_id;
$$;
