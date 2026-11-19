-- Guarda la comparación, cada corrida y las rutas que traiga con sus paradas por AMIE (orden, fin de servicio y kits); devuelve su id.
CREATE OR REPLACE FUNCTION fn_guardar_comparacion_algoritmos(p_comparacion jsonb)
RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id      integer;
    v_corrida integer;
    v_ruta    integer;
    c         jsonb;
    r         jsonb;
BEGIN
    INSERT INTO comparacion_algoritmos (
        instituciones, vehiculos, capacidad_camion, dias_habiles, deposito_latitud, deposito_longitud,
        hormigas, iteraciones, alfa, beta, rho, p_mejor
    ) VALUES (
        (p_comparacion->>'instituciones')::integer, (p_comparacion->>'vehiculos')::integer,
        (p_comparacion->>'capacidad_camion')::integer, (p_comparacion->>'dias_habiles')::integer,
        (p_comparacion->>'deposito_latitud')::double precision, (p_comparacion->>'deposito_longitud')::double precision,
        (p_comparacion->>'hormigas')::integer, (p_comparacion->>'iteraciones')::integer,
        (p_comparacion->>'alfa')::double precision, (p_comparacion->>'beta')::double precision,
        (p_comparacion->>'rho')::double precision, (p_comparacion->>'p_mejor')::double precision
    ) RETURNING id INTO v_id;
    FOR c IN SELECT value FROM jsonb_array_elements(p_comparacion->'corridas') LOOP
        INSERT INTO corrida_comparacion (
            comparacion_id, algoritmo, semilla, distancia_m, rutas, dias, factible, segundos, ventana_pct
        ) VALUES (
            v_id, c->>'algoritmo', (c->>'semilla')::integer, (c->>'distancia_m')::double precision,
            (c->>'rutas')::integer, (c->>'dias')::integer, (c->>'factible')::boolean,
            (c->>'segundos')::double precision, (c->>'ventana_pct')::double precision
        ) RETURNING id INTO v_corrida;
        FOR r IN SELECT value FROM jsonb_array_elements(COALESCE(c->'programadas', '[]'::jsonb)) LOOP
            INSERT INTO ruta_corrida (corrida_id, numero, dia, vehiculo, distancia_m)
            VALUES (v_corrida, (r->>'numero')::integer, (r->>'dia')::integer, (r->>'vehiculo')::integer,
                    (r->>'distancia_m')::double precision)
            RETURNING id INTO v_ruta;
            INSERT INTO parada_corrida (ruta_id, orden, institucion_id, fin_servicio_s, kits)
                SELECT v_ruta, pa.orden, (SELECT i.id FROM institucion i WHERE i.amie = pa.parada->>'amie'),
                       (pa.parada->>'fin_servicio_s')::integer, (pa.parada->>'kits')::integer
                FROM jsonb_array_elements(r->'paradas') WITH ORDINALITY AS pa (parada, orden);
        END LOOP;
    END LOOP;
    RETURN v_id;
END;
$$;
