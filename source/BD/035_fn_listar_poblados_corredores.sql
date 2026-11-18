-- Lista los pueblos de paso de todos los corredores ordenados por id del ECU 911, latitud y longitud.
CREATE OR REPLACE FUNCTION fn_listar_poblados_corredores()
RETURNS TABLE (id_ecu911 text, latitud double precision, longitud double precision)
LANGUAGE sql STABLE AS $$
    SELECT c.id_ecu911, p.latitud, p.longitud
    FROM poblado_corredor p JOIN corredor_vial c ON c.id = p.corredor_id
    ORDER BY c.id_ecu911, p.latitud, p.longitud;
$$;
