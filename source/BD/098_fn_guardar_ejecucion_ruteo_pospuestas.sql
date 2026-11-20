-- Guarda la ejecución con fn_guardar_ejecucion_ruteo_velocidad y las escuelas pospuestas por AMIE con sus kits y los corredores cerrados que las aíslan; devuelve su id.
CREATE OR REPLACE FUNCTION fn_guardar_ejecucion_ruteo_pospuestas(p_ejecucion jsonb)
RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer := fn_guardar_ejecucion_ruteo_velocidad(p_ejecucion);
BEGIN
    INSERT INTO pospuesta_ejecucion (ejecucion_id, institucion_id, kits)
        SELECT v_id, (SELECT i.id FROM institucion i WHERE i.amie = po->>'amie'), (po->>'kits')::integer
        FROM jsonb_array_elements(p_ejecucion->'pospuestas') AS po;
    INSERT INTO corredor_pospuesta (ejecucion_id, institucion_id, corredor_id)
        SELECT v_id, i.id, c.id
        FROM jsonb_array_elements(p_ejecucion->'pospuestas') AS po
        JOIN institucion i ON i.amie = po->>'amie'
        CROSS JOIN LATERAL jsonb_array_elements_text(po->'corredores') AS co (id_ecu911)
        JOIN corredor_vial c ON c.id_ecu911 = co.id_ecu911;
    RETURN v_id;
END;
$$;
