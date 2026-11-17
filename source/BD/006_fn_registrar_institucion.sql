-- Registra una institución con su cantón, parroquia y sostenimiento; si el AMIE existe, la actualiza.
CREATE OR REPLACE FUNCTION fn_registrar_institucion(
    p_amie text, p_nombre text, p_canton text, p_parroquia text, p_sostenimiento text,
    p_latitud double precision, p_longitud double precision
) RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_canton_id integer;
    v_parroquia_id integer;
    v_sostenimiento_id integer;
    v_id integer;
BEGIN
    INSERT INTO canton (nombre) VALUES (p_canton) ON CONFLICT (nombre) DO NOTHING;
    SELECT id INTO v_canton_id FROM canton WHERE nombre = p_canton;
    INSERT INTO parroquia (canton_id, nombre) VALUES (v_canton_id, p_parroquia)
        ON CONFLICT (canton_id, nombre) DO NOTHING;
    SELECT id INTO v_parroquia_id FROM parroquia WHERE canton_id = v_canton_id AND nombre = p_parroquia;
    INSERT INTO sostenimiento (nombre) VALUES (p_sostenimiento) ON CONFLICT (nombre) DO NOTHING;
    SELECT id INTO v_sostenimiento_id FROM sostenimiento WHERE nombre = p_sostenimiento;
    INSERT INTO institucion (amie, nombre, parroquia_id, sostenimiento_id, latitud, longitud)
        VALUES (p_amie, p_nombre, v_parroquia_id, v_sostenimiento_id, p_latitud, p_longitud)
        ON CONFLICT (amie) DO UPDATE SET
            nombre = EXCLUDED.nombre,
            parroquia_id = EXCLUDED.parroquia_id,
            sostenimiento_id = EXCLUDED.sostenimiento_id,
            latitud = EXCLUDED.latitud,
            longitud = EXCLUDED.longitud
        RETURNING id INTO v_id;
    RETURN v_id;
END;
$$;
