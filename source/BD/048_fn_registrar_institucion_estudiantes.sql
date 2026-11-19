-- Registra o actualiza la institución con fn_registrar_institucion y guarda sus estudiantes; devuelve su id.
CREATE OR REPLACE FUNCTION fn_registrar_institucion_estudiantes(
    p_amie text, p_nombre text, p_canton text, p_parroquia text, p_sostenimiento text,
    p_latitud double precision, p_longitud double precision, p_estudiantes integer
) RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer := fn_registrar_institucion(
        p_amie, p_nombre, p_canton, p_parroquia, p_sostenimiento, p_latitud, p_longitud
    );
BEGIN
    UPDATE institucion SET estudiantes = p_estudiantes WHERE id = v_id;
    RETURN v_id;
END;
$$;
