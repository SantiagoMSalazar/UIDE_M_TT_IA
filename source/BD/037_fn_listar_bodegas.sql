-- Lista las bodegas del usuario ordenadas por id, de la más antigua a la más nueva.
CREATE OR REPLACE FUNCTION fn_listar_bodegas(p_usuario_id integer)
RETURNS TABLE (
    id integer, nombre text, latitud double precision, longitud double precision, hora_salida_s integer, principal boolean
)
LANGUAGE sql STABLE AS $$
    SELECT b.id, b.nombre, b.latitud, b.longitud, b.hora_salida_s, b.principal
    FROM bodega b WHERE b.usuario_id = p_usuario_id
    ORDER BY b.id;
$$;
