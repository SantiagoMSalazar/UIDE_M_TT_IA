-- Guarda la ejecución con fn_guardar_ejecucion_ruteo_flota, el horario de visita usado y la salida de cada ruta por número; devuelve su id.
CREATE OR REPLACE FUNCTION fn_guardar_ejecucion_ruteo_horario(p_ejecucion jsonb)
RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer := fn_guardar_ejecucion_ruteo_flota(p_ejecucion);
BEGIN
    UPDATE ejecucion_ruteo
        SET hora_inicio_visita_s = (p_ejecucion->>'hora_inicio_visita_s')::integer,
            hora_fin_visita_s = (p_ejecucion->>'hora_fin_visita_s')::integer
        WHERE id = v_id;
    UPDATE ruta_ejecucion re SET salida_s = (r->>'salida_s')::integer
        FROM jsonb_array_elements(p_ejecucion->'rutas') AS r
        WHERE re.ejecucion_id = v_id AND re.numero = (r->>'numero')::integer;
    RETURN v_id;
END;
$$;
