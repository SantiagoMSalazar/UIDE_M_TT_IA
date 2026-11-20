-- Devuelve la configuración vigente guardada, o ninguna fila si nunca se guardó.
CREATE OR REPLACE FUNCTION fn_obtener_configuracion_ruteo()
RETURNS TABLE (
    dias_habiles integer, hormigas integer, iteraciones integer, alfa double precision, beta double precision,
    rho double precision, p_mejor double precision, semilla integer, comparacion_id integer
)
LANGUAGE sql STABLE AS $$
    SELECT c.dias_habiles, c.hormigas, c.iteraciones, c.alfa, c.beta, c.rho, c.p_mejor, c.semilla, c.comparacion_id
    FROM configuracion_ruteo c;
$$;
