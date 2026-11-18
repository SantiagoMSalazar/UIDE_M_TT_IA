-- Devuelve la ejecución de fn_obtener_ejecucion_ruteo_vias con su dueño y la copia de su bodega (NULL en las anteriores), o NULL si no existe.
CREATE OR REPLACE FUNCTION fn_obtener_ejecucion_ruteo_bodega(p_id integer)
RETURNS jsonb
LANGUAGE sql STABLE AS $$
    SELECT fn_obtener_ejecucion_ruteo_vias(e.id) || jsonb_build_object(
        'usuario_id', e.usuario_id,
        'bodega', (
            SELECT jsonb_build_object(
                'id', b.bodega_id, 'nombre', b.nombre, 'latitud', b.latitud, 'longitud', b.longitud,
                'hora_salida_s', b.hora_salida_s
            )
            FROM bodega_ejecucion b WHERE b.ejecucion_id = e.id
        )
    )
    FROM ejecucion_ruteo e WHERE e.id = p_id;
$$;
