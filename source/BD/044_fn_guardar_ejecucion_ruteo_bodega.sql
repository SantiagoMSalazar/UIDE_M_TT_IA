-- Guarda la ejecución con fn_guardar_ejecucion_ruteo_vias, su dueño y, si la trae, la copia de la bodega usada; devuelve su id.
CREATE OR REPLACE FUNCTION fn_guardar_ejecucion_ruteo_bodega(p_ejecucion jsonb)
RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer := fn_guardar_ejecucion_ruteo_vias(p_ejecucion);
    v_bodega jsonb := p_ejecucion->'bodega';
BEGIN
    UPDATE ejecucion_ruteo SET usuario_id = (p_ejecucion->>'usuario_id')::integer WHERE id = v_id;
    IF jsonb_typeof(v_bodega) = 'object' THEN
        INSERT INTO bodega_ejecucion (ejecucion_id, bodega_id, nombre, latitud, longitud, hora_salida_s)
        VALUES (
            v_id, (v_bodega->>'id')::integer, v_bodega->>'nombre', (v_bodega->>'latitud')::double precision,
            (v_bodega->>'longitud')::double precision, (v_bodega->>'hora_salida_s')::integer
        );
    END IF;
    RETURN v_id;
END;
$$;
