-- Devuelve el ciclo de entregas vigente del usuario (el de mayor número); si no tiene ninguno, crea el 1.
CREATE OR REPLACE FUNCTION fn_obtener_ciclo_vigente(p_usuario_id integer)
RETURNS TABLE (id integer, numero integer, iniciado_en timestamptz)
LANGUAGE sql AS $$
    INSERT INTO ciclo_entrega (usuario_id, numero) VALUES (p_usuario_id, 1) ON CONFLICT DO NOTHING;
    SELECT c.id, c.numero, c.iniciado_en FROM ciclo_entrega c
    WHERE c.usuario_id = p_usuario_id ORDER BY c.numero DESC LIMIT 1;
$$;
