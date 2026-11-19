-- Deja una bodega del usuario como su única principal: primero desmarca las demás para respetar el índice único.
CREATE OR REPLACE FUNCTION fn_marcar_bodega_principal(p_usuario_id integer, p_id integer)
RETURNS void
LANGUAGE sql AS $$
    UPDATE bodega SET principal = false
        WHERE usuario_id = p_usuario_id AND principal AND id <> p_id
        AND EXISTS (SELECT 1 FROM bodega WHERE id = p_id AND usuario_id = p_usuario_id);
    UPDATE bodega SET principal = true WHERE id = p_id AND usuario_id = p_usuario_id;
$$;
