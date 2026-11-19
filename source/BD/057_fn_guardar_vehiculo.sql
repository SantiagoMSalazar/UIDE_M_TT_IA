-- Da de alta el vehículo del usuario si p_id es NULL o reemplaza los datos del suyo con ese id; devuelve el id.
CREATE OR REPLACE FUNCTION fn_guardar_vehiculo(
    p_usuario_id integer, p_id integer, p_nombre text, p_tipo text, p_placa text, p_conductor text,
    p_capacidad_kits integer, p_disponible boolean
)
RETURNS integer
LANGUAGE plpgsql AS $$
BEGIN
    IF p_id IS NULL THEN
        INSERT INTO vehiculo (usuario_id, nombre, tipo, placa, conductor, capacidad_kits, disponible)
        VALUES (p_usuario_id, p_nombre, p_tipo, p_placa, p_conductor, p_capacidad_kits, p_disponible)
        RETURNING id INTO p_id;
    ELSE
        UPDATE vehiculo
            SET nombre = p_nombre, tipo = p_tipo, placa = p_placa, conductor = p_conductor,
                capacidad_kits = p_capacidad_kits, disponible = p_disponible
            WHERE id = p_id AND usuario_id = p_usuario_id;
    END IF;
    RETURN p_id;
END;
$$;
