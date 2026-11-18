-- Lista los corredores ordenados por id del ECU 911 con el estado de la última consulta que los incluye y su estado forzado.
CREATE OR REPLACE FUNCTION fn_listar_corredores_viales()
RETURNS TABLE (
    id_ecu911 text, descripcion text, estado_oficial text, estado_forzado text,
    observaciones text, consultado_en timestamptz, geometria jsonb
)
LANGUAGE sql STABLE AS $$
    SELECT c.id_ecu911, c.descripcion, u.estado, f.nombre, u.observaciones, u.consultada_en, c.geometria
    FROM corredor_vial c
    LEFT JOIN estado_via f ON f.id = c.estado_forzado_id
    LEFT JOIN LATERAL (
        SELECT ev.nombre AS estado, ec.observaciones, cv.consultada_en
        FROM estado_corredor_consulta ec
        JOIN consulta_vias cv ON cv.id = ec.consulta_id
        JOIN estado_via ev ON ev.id = ec.estado_via_id
        WHERE ec.corredor_id = c.id
        ORDER BY cv.id DESC
        LIMIT 1
    ) u ON true
    ORDER BY c.id_ecu911;
$$;
