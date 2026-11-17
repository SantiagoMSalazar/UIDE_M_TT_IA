-- Lista las instituciones registradas ordenadas por AMIE.
CREATE OR REPLACE FUNCTION fn_listar_instituciones()
RETURNS TABLE (amie text, nombre text, latitud double precision, longitud double precision)
LANGUAGE sql STABLE AS $$
    SELECT i.amie, i.nombre, i.latitud, i.longitud FROM institucion i ORDER BY i.amie;
$$;
