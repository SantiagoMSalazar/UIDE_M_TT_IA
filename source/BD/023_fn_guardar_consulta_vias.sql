-- Guarda una consulta al ECU 911 con el estado oficial y las observaciones de cada corredor registrado; ignora ids desconocidos.
CREATE OR REPLACE FUNCTION fn_guardar_consulta_vias(p_estados jsonb)
RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer;
BEGIN
    INSERT INTO estado_via (nombre)
        SELECT DISTINCT e->>'estado' FROM jsonb_array_elements(p_estados) AS e
        ON CONFLICT (nombre) DO NOTHING;
    INSERT INTO consulta_vias DEFAULT VALUES RETURNING id INTO v_id;
    INSERT INTO estado_corredor_consulta (consulta_id, corredor_id, estado_via_id, observaciones)
        SELECT v_id, c.id, ev.id, e->>'observaciones'
        FROM jsonb_array_elements(p_estados) AS e
        JOIN corredor_vial c ON c.id_ecu911 = e->>'id'
        JOIN estado_via ev ON ev.nombre = e->>'estado';
    RETURN v_id;
END;
$$;
