-- Fija el estado forzado de un corredor o lo quita con NULL; devuelve false si el corredor no existe.
CREATE OR REPLACE FUNCTION fn_forzar_estado_corredor(p_id_ecu911 text, p_estado text)
RETURNS boolean
LANGUAGE plpgsql AS $$
BEGIN
    IF p_estado IS NOT NULL THEN
        INSERT INTO estado_via (nombre) VALUES (p_estado) ON CONFLICT (nombre) DO NOTHING;
    END IF;
    UPDATE corredor_vial
        SET estado_forzado_id = (SELECT id FROM estado_via WHERE nombre = p_estado)
        WHERE id_ecu911 = p_id_ecu911;
    RETURN FOUND;
END;
$$;
