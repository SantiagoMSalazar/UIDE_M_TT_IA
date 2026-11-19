-- Borra un vehículo del usuario.
CREATE OR REPLACE FUNCTION fn_eliminar_vehiculo(p_usuario_id integer, p_id integer)
RETURNS void
LANGUAGE sql AS $$
    DELETE FROM vehiculo WHERE id = p_id AND usuario_id = p_usuario_id;
$$;
