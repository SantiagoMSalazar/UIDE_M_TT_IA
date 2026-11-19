-- Espera y toma, hasta el fin de la transacción, el cerrojo de la configuración vigente para que sus cambios simultáneos no se pisen.
CREATE OR REPLACE FUNCTION fn_bloquear_configuracion_ruteo()
RETURNS void
LANGUAGE sql AS $$
    SELECT pg_advisory_xact_lock('configuracion_ruteo'::regclass::oid::integer, 0);
$$;
