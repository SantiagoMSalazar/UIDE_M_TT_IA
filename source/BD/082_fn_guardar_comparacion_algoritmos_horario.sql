-- Guarda la comparación con fn_guardar_comparacion_algoritmos, su horario de visita y la salida de cada ruta por algoritmo, semilla y número; devuelve su id.
CREATE OR REPLACE FUNCTION fn_guardar_comparacion_algoritmos_horario(p_comparacion jsonb)
RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer := fn_guardar_comparacion_algoritmos(p_comparacion);
BEGIN
    UPDATE comparacion_algoritmos
        SET hora_inicio_visita_s = (p_comparacion->>'hora_inicio_visita_s')::integer,
            hora_fin_visita_s = (p_comparacion->>'hora_fin_visita_s')::integer
        WHERE id = v_id;
    UPDATE ruta_corrida rc SET salida_s = (r->>'salida_s')::integer
        FROM jsonb_array_elements(p_comparacion->'corridas') AS c
        CROSS JOIN LATERAL jsonb_array_elements(COALESCE(c->'programadas', '[]'::jsonb)) AS r
        JOIN corrida_comparacion co ON co.comparacion_id = v_id AND co.algoritmo = c->>'algoritmo'
            AND co.semilla IS NOT DISTINCT FROM (c->>'semilla')::integer
        WHERE rc.corrida_id = co.id AND rc.numero = (r->>'numero')::integer;
    RETURN v_id;
END;
$$;
