-- Registra el corredor con fn_registrar_corredor_vial_nodos y le fija su provincia del ECU 911; devuelve su id.
CREATE OR REPLACE FUNCTION fn_registrar_corredor_vial_provincia(
    p_id_ecu911 text, p_descripcion text, p_geometria jsonb, p_pares jsonb, p_nodos jsonb, p_poblados jsonb, p_provincia text
) RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer := fn_registrar_corredor_vial_nodos(p_id_ecu911, p_descripcion, p_geometria, p_pares, p_nodos, p_poblados);
BEGIN
    UPDATE corredor_vial SET provincia = p_provincia WHERE id = v_id;
    RETURN v_id;
END;
$$;
