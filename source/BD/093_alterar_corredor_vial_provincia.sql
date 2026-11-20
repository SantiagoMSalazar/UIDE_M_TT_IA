-- Provincia del ECU 911 de cada corredor: los ya registrados, que son los del catálogo de Imbabura o se vuelven a trazar, toman IMBABURA.
ALTER TABLE corredor_vial
    ADD COLUMN provincia text NOT NULL DEFAULT 'IMBABURA' CHECK (btrim(provincia) <> '');
