-- Fija los kits entregados en la parada de ese orden de la ruta de ese número de la ejecución, reemplazando el registro anterior.
CREATE OR REPLACE FUNCTION fn_registrar_entrega_parada(p_ejecucion_id integer, p_numero integer, p_orden integer, p_kits integer)
RETURNS void
LANGUAGE sql AS $$
    INSERT INTO entrega_parada (parada_id, kits)
        SELECT p.id, p_kits FROM parada_ruta p JOIN ruta_ejecucion r ON r.id = p.ruta_id
        WHERE r.ejecucion_id = p_ejecucion_id AND r.numero = p_numero AND p.orden = p_orden
    ON CONFLICT (parada_id) DO UPDATE SET kits = EXCLUDED.kits, registrada_en = now();
$$;
