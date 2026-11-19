-- Lista los vehículos del usuario ordenados por id, del más antiguo al más nuevo.
CREATE OR REPLACE FUNCTION fn_listar_vehiculos(p_usuario_id integer)
RETURNS TABLE (
    id integer, nombre text, tipo text, placa text, conductor text, capacidad_kits integer, disponible boolean
)
LANGUAGE sql STABLE AS $$
    SELECT v.id, v.nombre, v.tipo, v.placa, v.conductor, v.capacidad_kits, v.disponible
    FROM vehiculo v WHERE v.usuario_id = p_usuario_id
    ORDER BY v.id;
$$;
