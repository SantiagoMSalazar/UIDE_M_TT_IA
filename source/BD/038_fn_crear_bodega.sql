-- Guarda una bodega del usuario con su marca de principal y devuelve su id.
CREATE OR REPLACE FUNCTION fn_crear_bodega(
    p_usuario_id integer, p_nombre text, p_latitud double precision, p_longitud double precision,
    p_hora_salida_s integer, p_principal boolean
)
RETURNS integer
LANGUAGE sql AS $$
    INSERT INTO bodega (usuario_id, nombre, latitud, longitud, hora_salida_s, principal)
    VALUES (p_usuario_id, p_nombre, p_latitud, p_longitud, p_hora_salida_s, p_principal)
    RETURNING id;
$$;
