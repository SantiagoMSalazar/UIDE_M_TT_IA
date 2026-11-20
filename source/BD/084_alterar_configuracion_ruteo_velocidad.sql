-- Velocidad segura (km/h) y margen para contratiempos (%) de los viajes en la configuración vigente: la fila existente toma 60 km/h y 15 %.
ALTER TABLE configuracion_ruteo
    ADD COLUMN velocidad_segura_kmh     integer NOT NULL DEFAULT 60 CHECK (velocidad_segura_kmh BETWEEN 10 AND 120),
    ADD COLUMN margen_contratiempos_pct integer NOT NULL DEFAULT 15 CHECK (margen_contratiempos_pct BETWEEN 0 AND 100);
