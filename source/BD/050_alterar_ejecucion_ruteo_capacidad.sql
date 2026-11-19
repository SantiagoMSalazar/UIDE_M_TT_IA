ALTER TABLE ejecucion_ruteo
    ALTER COLUMN max_escuelas_por_ruta DROP NOT NULL,
    ADD COLUMN capacidad_camion integer CHECK (capacidad_camion >= 1);
