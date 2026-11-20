-- Kits que el proveedor registró como entregados en una parada; volver a registrar reemplaza el valor.
CREATE TABLE entrega_parada (
    parada_id     integer PRIMARY KEY REFERENCES parada_ruta (id) ON DELETE CASCADE,
    kits          integer NOT NULL CHECK (kits >= 0),
    registrada_en timestamptz NOT NULL DEFAULT now()
);
