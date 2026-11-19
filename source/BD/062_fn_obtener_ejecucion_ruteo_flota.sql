-- Devuelve la ejecución de fn_obtener_ejecucion_ruteo_capacidad con la flota usada ordenada por número (vacía en las anteriores), o NULL si no existe.
CREATE OR REPLACE FUNCTION fn_obtener_ejecucion_ruteo_flota(p_id integer)
RETURNS jsonb
LANGUAGE sql STABLE AS $$
    SELECT fn_obtener_ejecucion_ruteo_capacidad(e.id) || jsonb_build_object(
        'flota', COALESCE((
            SELECT jsonb_agg(jsonb_build_object(
                'numero', v.numero, 'nombre', v.nombre, 'tipo', v.tipo, 'placa', v.placa,
                'conductor', v.conductor, 'capacidad_kits', v.capacidad_kits
            ) ORDER BY v.numero)
            FROM vehiculo_ejecucion v WHERE v.ejecucion_id = e.id
        ), '[]'::jsonb)
    )
    FROM ejecucion_ruteo e WHERE e.id = p_id;
$$;
