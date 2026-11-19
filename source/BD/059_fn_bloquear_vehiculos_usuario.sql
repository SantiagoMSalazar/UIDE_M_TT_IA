-- Espera y toma, hasta el fin de la transacción, el cerrojo de los vehículos del usuario para que sus cambios simultáneos no se crucen.
CREATE OR REPLACE FUNCTION fn_bloquear_vehiculos_usuario(p_usuario_id integer)
RETURNS void
LANGUAGE sql AS $$
    SELECT pg_advisory_xact_lock('vehiculo'::regclass::oid::integer, p_usuario_id);
$$;
