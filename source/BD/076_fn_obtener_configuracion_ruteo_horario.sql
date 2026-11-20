-- Devuelve la configuración vigente guardada con el horario de visita, o ninguna fila si nunca se guardó.
CREATE OR REPLACE FUNCTION fn_obtener_configuracion_ruteo_horario()
RETURNS TABLE (
    dias_habiles integer, hormigas integer, iteraciones integer, alfa double precision, beta double precision,
    rho double precision, p_mejor double precision, semilla integer, comparacion_id integer,
    hora_inicio_visita_s integer, hora_fin_visita_s integer
)
LANGUAGE sql STABLE AS $$
    SELECT c.dias_habiles, c.hormigas, c.iteraciones, c.alfa, c.beta, c.rho, c.p_mejor, c.semilla, c.comparacion_id,
           c.hora_inicio_visita_s, c.hora_fin_visita_s
    FROM configuracion_ruteo c;
$$;
