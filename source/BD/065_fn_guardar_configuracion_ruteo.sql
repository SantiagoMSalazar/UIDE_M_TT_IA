-- Guarda la configuración vigente: la crea si no existe o reemplaza todos los campos de la única fila.
CREATE OR REPLACE FUNCTION fn_guardar_configuracion_ruteo(
    p_dias_habiles integer, p_hormigas integer, p_iteraciones integer, p_alfa double precision, p_beta double precision,
    p_rho double precision, p_p_mejor double precision, p_semilla integer, p_comparacion_id integer
)
RETURNS void
LANGUAGE sql AS $$
    INSERT INTO configuracion_ruteo (dias_habiles, hormigas, iteraciones, alfa, beta, rho, p_mejor, semilla, comparacion_id)
    VALUES (p_dias_habiles, p_hormigas, p_iteraciones, p_alfa, p_beta, p_rho, p_p_mejor, p_semilla, p_comparacion_id)
    ON CONFLICT (id) DO UPDATE SET
        dias_habiles = EXCLUDED.dias_habiles, hormigas = EXCLUDED.hormigas, iteraciones = EXCLUDED.iteraciones,
        alfa = EXCLUDED.alfa, beta = EXCLUDED.beta, rho = EXCLUDED.rho, p_mejor = EXCLUDED.p_mejor,
        semilla = EXCLUDED.semilla, comparacion_id = EXCLUDED.comparacion_id;
$$;
