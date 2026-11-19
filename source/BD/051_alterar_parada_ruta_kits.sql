ALTER TABLE parada_ruta
    ADD COLUMN kits integer CHECK (kits >= 0);
