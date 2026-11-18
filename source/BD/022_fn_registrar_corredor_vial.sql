-- Registra o actualiza un corredor por su id del ECU 911 con su geometría y reemplaza sus pares de nodos OSM.
CREATE OR REPLACE FUNCTION fn_registrar_corredor_vial(
    p_id_ecu911 text, p_descripcion text, p_geometria jsonb, p_pares jsonb
) RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer;
BEGIN
    INSERT INTO corredor_vial (id_ecu911, descripcion, geometria)
        VALUES (p_id_ecu911, p_descripcion, p_geometria)
        ON CONFLICT (id_ecu911) DO UPDATE SET descripcion = EXCLUDED.descripcion, geometria = EXCLUDED.geometria
        RETURNING id INTO v_id;
    DELETE FROM tramo_corredor WHERE corredor_id = v_id;
    INSERT INTO tramo_corredor (corredor_id, nodo_desde, nodo_hasta)
        SELECT DISTINCT v_id, (par->>0)::bigint, (par->>1)::bigint FROM jsonb_array_elements(p_pares) AS par;
    RETURN v_id;
END;
$$;
