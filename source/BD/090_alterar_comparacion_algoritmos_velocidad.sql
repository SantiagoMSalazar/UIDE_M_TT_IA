-- Velocidad segura (km/h) y margen para contratiempos (%) de cada comparación; NULL en las guardadas antes.
ALTER TABLE comparacion_algoritmos
    ADD COLUMN velocidad_segura_kmh     integer CHECK (velocidad_segura_kmh BETWEEN 10 AND 120),
    ADD COLUMN margen_contratiempos_pct integer CHECK (margen_contratiempos_pct BETWEEN 0 AND 100),
    ADD CONSTRAINT comparacion_algoritmos_velocidad_check CHECK ((velocidad_segura_kmh IS NULL) = (margen_contratiempos_pct IS NULL));
