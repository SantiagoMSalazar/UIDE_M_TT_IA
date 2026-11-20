-- Crea el ciclo de entregas siguiente del usuario y lo devuelve; los anteriores no cambian.
CREATE OR REPLACE FUNCTION fn_iniciar_ciclo_entrega(p_usuario_id integer)
RETURNS TABLE (id integer, numero integer, iniciado_en timestamptz)
LANGUAGE sql AS $$
    INSERT INTO ciclo_entrega (usuario_id, numero)
        SELECT p_usuario_id, COALESCE(max(c.numero), 0) + 1 FROM ciclo_entrega c WHERE c.usuario_id = p_usuario_id
    RETURNING ciclo_entrega.id, ciclo_entrega.numero, ciclo_entrega.iniciado_en;
$$;
