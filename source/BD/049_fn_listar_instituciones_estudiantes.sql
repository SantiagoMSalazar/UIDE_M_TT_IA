-- Lista las instituciones registradas con sus estudiantes, ordenadas por AMIE.
CREATE OR REPLACE FUNCTION fn_listar_instituciones_estudiantes()
RETURNS TABLE (amie text, nombre text, latitud double precision, longitud double precision, estudiantes integer)
LANGUAGE sql STABLE AS $$
    SELECT i.amie, i.nombre, i.latitud, i.longitud, i.estudiantes FROM institucion i ORDER BY i.amie;
$$;
