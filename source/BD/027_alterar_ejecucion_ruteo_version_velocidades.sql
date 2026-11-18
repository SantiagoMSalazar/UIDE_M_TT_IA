ALTER TABLE ejecucion_ruteo
    ADD COLUMN version_velocidades text NOT NULL DEFAULT '' CHECK (version_velocidades ~ '^([0-9a-f]{64})?$');
