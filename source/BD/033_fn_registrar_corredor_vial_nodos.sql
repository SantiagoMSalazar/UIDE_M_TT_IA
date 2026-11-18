-- Registra el corredor con fn_registrar_corredor_vial, guarda o actualiza la coordenada de cada nodo OSM y reemplaza sus pueblos de paso.
CREATE OR REPLACE FUNCTION fn_registrar_corredor_vial_nodos(
    p_id_ecu911 text, p_descripcion text, p_geometria jsonb, p_pares jsonb, p_nodos jsonb, p_poblados jsonb
) RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer := fn_registrar_corredor_vial(p_id_ecu911, p_descripcion, p_geometria, p_pares);
BEGIN
    INSERT INTO nodo_osm (id, latitud, longitud)
        SELECT (n->>0)::bigint, (n->>1)::double precision, (n->>2)::double precision FROM jsonb_array_elements(p_nodos) AS n
        ON CONFLICT (id) DO UPDATE SET latitud = EXCLUDED.latitud, longitud = EXCLUDED.longitud;
    DELETE FROM poblado_corredor WHERE corredor_id = v_id;
    INSERT INTO poblado_corredor (corredor_id, latitud, longitud)
        SELECT DISTINCT v_id, (p->>0)::double precision, (p->>1)::double precision FROM jsonb_array_elements(p_poblados) AS p;
    RETURN v_id;
END;
$$;
