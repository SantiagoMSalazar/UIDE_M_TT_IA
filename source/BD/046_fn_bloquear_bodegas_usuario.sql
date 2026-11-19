-- Espera y toma, hasta el fin de la transacción, el cerrojo de las bodegas del usuario para que sus cambios simultáneos no se crucen.
CREATE OR REPLACE FUNCTION fn_bloquear_bodegas_usuario(p_usuario_id integer)
RETURNS void
LANGUAGE sql AS $$
    SELECT pg_advisory_xact_lock('bodega'::regclass::oid::integer, p_usuario_id);
$$;
