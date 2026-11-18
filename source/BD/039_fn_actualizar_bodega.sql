-- Cambia nombre, coordenadas y hora de salida de una bodega del usuario sin tocar su marca de principal.
CREATE OR REPLACE FUNCTION fn_actualizar_bodega(
    p_usuario_id integer, p_id integer, p_nombre text, p_latitud double precision, p_longitud double precision,
    p_hora_salida_s integer
)
RETURNS void
LANGUAGE sql AS $$
    UPDATE bodega
        SET nombre = p_nombre, latitud = p_latitud, longitud = p_longitud, hora_salida_s = p_hora_salida_s
        WHERE id = p_id AND usuario_id = p_usuario_id;
$$;
