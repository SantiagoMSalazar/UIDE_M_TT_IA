ALTER TABLE institucion
    ADD COLUMN estudiantes integer NOT NULL DEFAULT 0 CHECK (estudiantes >= 0);
