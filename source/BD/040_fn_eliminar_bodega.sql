-- Borra una bodega del usuario.
CREATE OR REPLACE FUNCTION fn_eliminar_bodega(p_usuario_id integer, p_id integer)
RETURNS void
LANGUAGE sql AS $$
    DELETE FROM bodega WHERE id = p_id AND usuario_id = p_usuario_id;
$$;
