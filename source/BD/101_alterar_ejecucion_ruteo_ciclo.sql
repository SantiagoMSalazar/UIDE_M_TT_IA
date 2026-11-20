-- Ciclo de entregas en el que se planificó cada ejecución; las ejecuciones previas de cada proveedor quedan en su ciclo 1, que empieza con la primera de ellas.
ALTER TABLE ejecucion_ruteo
    ADD COLUMN ciclo_id integer REFERENCES ciclo_entrega (id) ON DELETE SET NULL;
CREATE INDEX ejecucion_ruteo_ciclo ON ejecucion_ruteo (ciclo_id);
INSERT INTO ciclo_entrega (usuario_id, numero, iniciado_en)
    SELECT usuario_id, 1, min(creada_en) FROM ejecucion_ruteo WHERE usuario_id IS NOT NULL GROUP BY usuario_id;
UPDATE ejecucion_ruteo e SET ciclo_id = c.id
    FROM ciclo_entrega c WHERE c.usuario_id = e.usuario_id AND c.numero = 1;
