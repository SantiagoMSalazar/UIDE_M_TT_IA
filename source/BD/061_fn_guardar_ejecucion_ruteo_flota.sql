-- Guarda la ejecución con fn_guardar_ejecucion_ruteo_capacidad y la copia de cada vehículo de la flota usada (número, nombre, tipo, placa, conductor y capacidad); devuelve su id.
CREATE OR REPLACE FUNCTION fn_guardar_ejecucion_ruteo_flota(p_ejecucion jsonb)
RETURNS integer
LANGUAGE plpgsql AS $$
DECLARE
    v_id integer := fn_guardar_ejecucion_ruteo_capacidad(p_ejecucion);
BEGIN
    INSERT INTO vehiculo_ejecucion (ejecucion_id, numero, nombre, tipo, placa, conductor, capacidad_kits)
        SELECT v_id, (v->>'numero')::integer, v->>'nombre', v->>'tipo', v->>'placa', v->>'conductor',
               (v->>'capacidad_kits')::integer
        FROM jsonb_array_elements(COALESCE(p_ejecucion->'flota', '[]'::jsonb)) AS v;
    RETURN v_id;
END;
$$;
