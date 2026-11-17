-- Guarda una ejecución completa (parámetros, rutas, paradas por AMIE e incumplimientos) y devuelve su id.
CREATE OR REPLACE FUNCTION fn_guardar_ejecucion_ruteo(p_ejecucion jsonb)
RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer;
BEGIN
    INSERT INTO ejecucion_ruteo (
        vehiculos, dias_habiles, max_escuelas_por_ruta, hormigas, iteraciones, semilla,
        distancia_total_m, factible, duracion_s
    ) VALUES (
        (p_ejecucion->>'vehiculos')::integer, (p_ejecucion->>'dias_habiles')::integer,
        (p_ejecucion->>'max_escuelas_por_ruta')::integer, (p_ejecucion->>'hormigas')::integer,
        (p_ejecucion->>'iteraciones')::integer, (p_ejecucion->>'semilla')::bigint,
        (p_ejecucion->>'distancia_total_m')::double precision, (p_ejecucion->>'factible')::boolean,
        (p_ejecucion->>'duracion_s')::double precision
    ) RETURNING id INTO v_id;
    INSERT INTO incumplimiento_ejecucion (ejecucion_id, orden, mensaje)
        SELECT v_id, i.orden, i.mensaje
        FROM jsonb_array_elements_text(p_ejecucion->'incumplimientos') WITH ORDINALITY AS i (mensaje, orden);
    INSERT INTO ruta_ejecucion (ejecucion_id, numero, dia, vehiculo, distancia_m)
        SELECT v_id, (r->>'numero')::integer, (r->>'dia')::integer, (r->>'vehiculo')::integer,
            (r->>'distancia_m')::double precision
        FROM jsonb_array_elements(p_ejecucion->'rutas') AS r;
    INSERT INTO parada_ruta (ruta_id, orden, institucion_id, fin_servicio_s)
        SELECT re.id, pa.orden, (SELECT i.id FROM institucion i WHERE i.amie = pa.parada->>'amie'),
            (pa.parada->>'fin_servicio_s')::integer
        FROM jsonb_array_elements(p_ejecucion->'rutas') AS r
        JOIN ruta_ejecucion re ON re.ejecucion_id = v_id AND re.numero = (r->>'numero')::integer
        CROSS JOIN LATERAL jsonb_array_elements(r->'paradas') WITH ORDINALITY AS pa (parada, orden);
    RETURN v_id;
END;
$$;
