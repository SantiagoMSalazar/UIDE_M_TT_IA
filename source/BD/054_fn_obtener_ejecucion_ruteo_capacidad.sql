-- Devuelve la ejecución de fn_obtener_ejecucion_ruteo_bodega con la capacidad del camión, cada ruta con su carga (suma de los kits de sus paradas) y sus paradas con kits (NULL en las anteriores) y los pendientes por AMIE, o NULL si no existe.
CREATE OR REPLACE FUNCTION fn_obtener_ejecucion_ruteo_capacidad(p_id integer)
RETURNS jsonb
LANGUAGE sql STABLE AS $$
    SELECT fn_obtener_ejecucion_ruteo_bodega(e.id) || jsonb_build_object(
        'capacidad_camion', e.capacidad_camion,
        'rutas', COALESCE((
            SELECT jsonb_agg(jsonb_build_object(
                'numero', r.numero, 'dia', r.dia, 'vehiculo', r.vehiculo, 'distancia_m', r.distancia_m,
                'carga', (SELECT sum(p.kits) FROM parada_ruta p WHERE p.ruta_id = r.id),
                'paradas', COALESCE((
                    SELECT jsonb_agg(jsonb_build_object(
                        'amie', i.amie, 'nombre', i.nombre, 'latitud', i.latitud, 'longitud', i.longitud,
                        'fin_servicio_s', p.fin_servicio_s, 'kits', p.kits
                    ) ORDER BY p.orden)
                    FROM parada_ruta p JOIN institucion i ON i.id = p.institucion_id
                    WHERE p.ruta_id = r.id
                ), '[]'::jsonb)
            ) ORDER BY r.numero)
            FROM ruta_ejecucion r WHERE r.ejecucion_id = e.id
        ), '[]'::jsonb),
        'pendientes', COALESCE((
            SELECT jsonb_agg(jsonb_build_object(
                'amie', i.amie, 'nombre', i.nombre, 'latitud', i.latitud, 'longitud', i.longitud,
                'kits_pendientes', pe.kits_pendientes
            ) ORDER BY i.amie)
            FROM pendiente_ejecucion pe JOIN institucion i ON i.id = pe.institucion_id
            WHERE pe.ejecucion_id = e.id
        ), '[]'::jsonb)
    )
    FROM ejecucion_ruteo e WHERE e.id = p_id;
$$;
