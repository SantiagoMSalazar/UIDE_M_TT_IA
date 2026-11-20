-- Devuelve la comparación con su horario de visita, cada corrida (por algoritmo y semilla) y sus rutas con carga (suma de kits), salida y paradas en orden (horario y salida NULL en las anteriores), o NULL si no existe.
CREATE OR REPLACE FUNCTION fn_obtener_comparacion_algoritmos_horario(p_id integer)
RETURNS jsonb
LANGUAGE sql STABLE AS $$
    SELECT jsonb_build_object(
        'id', c.id, 'creada_en', c.creada_en, 'instituciones', c.instituciones, 'vehiculos', c.vehiculos,
        'capacidad_camion', c.capacidad_camion, 'dias_habiles', c.dias_habiles,
        'deposito_latitud', c.deposito_latitud, 'deposito_longitud', c.deposito_longitud,
        'hormigas', c.hormigas, 'iteraciones', c.iteraciones, 'alfa', c.alfa, 'beta', c.beta, 'rho', c.rho,
        'p_mejor', c.p_mejor, 'hora_inicio_visita_s', c.hora_inicio_visita_s, 'hora_fin_visita_s', c.hora_fin_visita_s,
        'corridas', COALESCE((
            SELECT jsonb_agg(jsonb_build_object(
                'algoritmo', co.algoritmo, 'semilla', co.semilla, 'distancia_m', co.distancia_m, 'rutas', co.rutas,
                'dias', co.dias, 'factible', co.factible, 'segundos', co.segundos, 'ventana_pct', co.ventana_pct,
                'programadas', COALESCE((
                    SELECT jsonb_agg(jsonb_build_object(
                        'numero', r.numero, 'dia', r.dia, 'vehiculo', r.vehiculo, 'distancia_m', r.distancia_m,
                        'carga', (SELECT sum(p.kits) FROM parada_corrida p WHERE p.ruta_id = r.id), 'salida_s', r.salida_s,
                        'paradas', COALESCE((
                            SELECT jsonb_agg(jsonb_build_object(
                                'amie', i.amie, 'nombre', i.nombre, 'latitud', i.latitud, 'longitud', i.longitud,
                                'fin_servicio_s', p.fin_servicio_s, 'kits', p.kits
                            ) ORDER BY p.orden)
                            FROM parada_corrida p JOIN institucion i ON i.id = p.institucion_id
                            WHERE p.ruta_id = r.id
                        ), '[]'::jsonb)
                    ) ORDER BY r.numero)
                    FROM ruta_corrida r WHERE r.corrida_id = co.id
                ), '[]'::jsonb)
            ) ORDER BY co.algoritmo, co.semilla NULLS FIRST)
            FROM corrida_comparacion co WHERE co.comparacion_id = c.id
        ), '[]'::jsonb)
    )
    FROM comparacion_algoritmos c WHERE c.id = p_id;
$$;
