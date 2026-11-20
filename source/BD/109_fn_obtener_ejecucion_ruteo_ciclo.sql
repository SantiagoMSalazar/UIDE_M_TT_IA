-- Devuelve la ejecución de fn_obtener_ejecucion_ruteo_pospuestas con su ciclo de entregas (null sin ciclo) y los kits entregados registrados por ruta y orden de parada ([] sin registros), o NULL si no existe.
CREATE OR REPLACE FUNCTION fn_obtener_ejecucion_ruteo_ciclo(p_id integer)
RETURNS jsonb
LANGUAGE sql STABLE AS $$
    SELECT fn_obtener_ejecucion_ruteo_pospuestas(e.id) || jsonb_build_object(
        'ciclo_id', e.ciclo_id,
        'entregas', COALESCE((
            SELECT jsonb_agg(jsonb_build_object('numero', r.numero, 'orden', p.orden, 'kits', ep.kits) ORDER BY r.numero, p.orden)
            FROM entrega_parada ep
            JOIN parada_ruta p ON p.id = ep.parada_id
            JOIN ruta_ejecucion r ON r.id = p.ruta_id
            WHERE r.ejecucion_id = e.id
        ), '[]'::jsonb)
    )
    FROM ejecucion_ruteo e WHERE e.id = p_id;
$$;
