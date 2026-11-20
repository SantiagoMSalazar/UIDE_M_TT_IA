-- Devuelve la ejecución de fn_obtener_ejecucion_ruteo_velocidad con las escuelas pospuestas por AMIE, cada una con sus kits y los corredores cerrados (id, descripción y estado en la ejecución) que la aíslan ([] en las anteriores), o NULL si no existe.
CREATE OR REPLACE FUNCTION fn_obtener_ejecucion_ruteo_pospuestas(p_id integer)
RETURNS jsonb
LANGUAGE sql STABLE AS $$
    SELECT fn_obtener_ejecucion_ruteo_velocidad(e.id) || jsonb_build_object(
        'pospuestas', COALESCE((
            SELECT jsonb_agg(jsonb_build_object(
                'amie', i.amie, 'nombre', i.nombre, 'latitud', i.latitud, 'longitud', i.longitud, 'kits', po.kits,
                'corredores', COALESCE((
                    SELECT jsonb_agg(jsonb_build_object(
                        'id', c.id_ecu911, 'descripcion', c.descripcion, 'estado', ev.nombre
                    ) ORDER BY c.id_ecu911)
                    FROM corredor_pospuesta cp
                    JOIN corredor_vial c ON c.id = cp.corredor_id
                    JOIN via_ejecucion v ON v.ejecucion_id = cp.ejecucion_id AND v.corredor_id = cp.corredor_id
                    LEFT JOIN estado_via ev ON ev.id = v.estado_via_id
                    WHERE cp.ejecucion_id = po.ejecucion_id AND cp.institucion_id = po.institucion_id
                ), '[]'::jsonb)
            ) ORDER BY i.amie)
            FROM pospuesta_ejecucion po JOIN institucion i ON i.id = po.institucion_id
            WHERE po.ejecucion_id = e.id
        ), '[]'::jsonb)
    )
    FROM ejecucion_ruteo e WHERE e.id = p_id;
$$;
