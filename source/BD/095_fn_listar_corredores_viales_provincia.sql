-- Lista los corredores de fn_listar_corredores_viales con la provincia de cada uno, ordenados por id del ECU 911.
CREATE OR REPLACE FUNCTION fn_listar_corredores_viales_provincia()
RETURNS TABLE (
    id_ecu911 text, descripcion text, estado_oficial text, estado_forzado text,
    observaciones text, consultado_en timestamptz, geometria jsonb, provincia text
)
LANGUAGE sql STABLE AS $$
    SELECT l.id_ecu911, l.descripcion, l.estado_oficial, l.estado_forzado, l.observaciones, l.consultado_en, l.geometria, c.provincia
    FROM fn_listar_corredores_viales() l
    JOIN corredor_vial c ON c.id_ecu911 = l.id_ecu911
    ORDER BY l.id_ecu911;
$$;
