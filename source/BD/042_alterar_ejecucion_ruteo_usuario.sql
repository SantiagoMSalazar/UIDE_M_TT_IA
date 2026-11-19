ALTER TABLE ejecucion_ruteo
    ADD COLUMN usuario_id integer REFERENCES auth_user (id) ON DELETE SET NULL;
