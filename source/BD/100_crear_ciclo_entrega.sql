-- Ciclos de entregas de cada proveedor, numerados desde 1; el vigente es el de mayor número y los anteriores quedan como historial.
CREATE TABLE ciclo_entrega (
    id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id  integer NOT NULL REFERENCES auth_user (id) ON DELETE CASCADE,
    numero      integer NOT NULL CHECK (numero >= 1),
    iniciado_en timestamptz NOT NULL DEFAULT now(),
    UNIQUE (usuario_id, numero)
);
