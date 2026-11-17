-- Devuelve una ejecución completa en JSON (rutas por número, paradas e incumplimientos en orden), o NULL si no existe.
CREATE OR REPLACE FUNCTION fn_obtener_ejecucion_ruteo(p_id integer)
RETURNS jsonb
LANGUAGE sql STABLE AS $$
    SELECT jsonb_build_object(
        'id', e.id, 'vehiculos', e.vehiculos, 'dias_habiles', e.dias_habiles,
        'max_escuelas_por_ruta', e.max_escuelas_por_ruta, 'hormigas', e.hormigas,
        'iteraciones', e.iteraciones, 'semilla', e.semilla, 'distancia_total_m', e.distancia_total_m,
        'factible', e.factible, 'duracion_s', e.duracion_s,
        'incumplimientos', COALESCE((
            SELECT jsonb_agg(m.mensaje ORDER BY m.orden)
            FROM incumplimiento_ejecucion m WHERE m.ejecucion_id = e.id
        ), '[]'::jsonb),
        'rutas', COALESCE((
            SELECT jsonb_agg(jsonb_build_object(
                'numero', r.numero, 'dia', r.dia, 'vehiculo', r.vehiculo, 'distancia_m', r.distancia_m,
                'paradas', COALESCE((
                    SELECT jsonb_agg(jsonb_build_object(
                        'amie', i.amie, 'nombre', i.nombre, 'latitud', i.latitud, 'longitud', i.longitud,
                        'fin_servicio_s', p.fin_servicio_s
                    ) ORDER BY p.orden)
                    FROM parada_ruta p JOIN institucion i ON i.id = p.institucion_id
                    WHERE p.ruta_id = r.id
                ), '[]'::jsonb)
            ) ORDER BY r.numero)
            FROM ruta_ejecucion r WHERE r.ejecucion_id = e.id
        ), '[]'::jsonb)
    )
    FROM ejecucion_ruteo e WHERE e.id = p_id;
$$;
