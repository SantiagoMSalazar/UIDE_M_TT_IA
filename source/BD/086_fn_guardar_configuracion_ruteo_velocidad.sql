-- Guarda la configuración vigente con fn_guardar_configuracion_ruteo_horario y le fija la velocidad segura y el margen de contratiempos, en una sola sentencia.
CREATE OR REPLACE FUNCTION fn_guardar_configuracion_ruteo_velocidad(
    p_dias_habiles integer, p_hormigas integer, p_iteraciones integer, p_alfa double precision, p_beta double precision,
    p_rho double precision, p_p_mejor double precision, p_semilla integer, p_comparacion_id integer,
    p_hora_inicio_visita_s integer, p_hora_fin_visita_s integer, p_velocidad_segura_kmh integer, p_margen_contratiempos_pct integer
)
RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM fn_guardar_configuracion_ruteo_horario(
        p_dias_habiles, p_hormigas, p_iteraciones, p_alfa, p_beta, p_rho, p_p_mejor, p_semilla, p_comparacion_id,
        p_hora_inicio_visita_s, p_hora_fin_visita_s
    );
    UPDATE configuracion_ruteo
        SET velocidad_segura_kmh = p_velocidad_segura_kmh, margen_contratiempos_pct = p_margen_contratiempos_pct;
END;
$$;
