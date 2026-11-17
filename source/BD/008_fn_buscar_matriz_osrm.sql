-- Devuelve las matrices de distancias y tiempos guardadas bajo una clave, si existen.
CREATE OR REPLACE FUNCTION fn_buscar_matriz_osrm(p_clave text)
RETURNS TABLE (distancias_m jsonb, tiempos_s jsonb)
LANGUAGE sql STABLE AS $$
    SELECT m.distancias_m, m.tiempos_s FROM matriz_osrm m WHERE m.clave = p_clave;
$$;
