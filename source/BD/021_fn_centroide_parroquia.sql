-- Devuelve el promedio de latitud y longitud de las instituciones de la parroquia (NULL si no tiene).
CREATE OR REPLACE FUNCTION fn_centroide_parroquia(p_canton text, p_parroquia text)
RETURNS TABLE (latitud double precision, longitud double precision)
LANGUAGE sql STABLE AS $$
    SELECT avg(i.latitud), avg(i.longitud)
    FROM institucion i
    JOIN parroquia p ON p.id = i.parroquia_id
    JOIN canton c ON c.id = p.canton_id
    WHERE c.nombre = p_canton AND p.nombre = p_parroquia;
$$;
