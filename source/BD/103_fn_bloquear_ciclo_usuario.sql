-- Espera y toma, hasta el fin de la transacción, el cerrojo del ciclo de entregas del usuario para que sus registros y su nuevo ciclo no se crucen.
CREATE OR REPLACE FUNCTION fn_bloquear_ciclo_usuario(p_usuario_id integer)
RETURNS void
LANGUAGE sql AS $$
    SELECT pg_advisory_xact_lock('ciclo_entrega'::regclass::oid::integer, p_usuario_id);
$$;
