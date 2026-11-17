-- Guarda las matrices de una consulta a OSRM; si la clave existe, las reemplaza.
CREATE OR REPLACE FUNCTION fn_guardar_matriz_osrm(
    p_clave text, p_perfil text, p_puntos jsonb, p_distancias_m jsonb, p_tiempos_s jsonb
) RETURNS void
LANGUAGE sql AS $$
    INSERT INTO matriz_osrm (clave, perfil, puntos, distancias_m, tiempos_s)
        VALUES (p_clave, p_perfil, p_puntos, p_distancias_m, p_tiempos_s)
        ON CONFLICT (clave) DO UPDATE SET
            perfil = EXCLUDED.perfil,
            puntos = EXCLUDED.puntos,
            distancias_m = EXCLUDED.distancias_m,
            tiempos_s = EXCLUDED.tiempos_s,
            creada_en = now();
$$;
