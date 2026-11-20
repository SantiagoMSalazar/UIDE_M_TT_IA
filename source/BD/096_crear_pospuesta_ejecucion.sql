-- Escuelas que una ejecución pospuso porque las vías cerradas las dejaron sin ruta con la bodega, con los kits que no se entregaron.
CREATE TABLE pospuesta_ejecucion (
    ejecucion_id   integer NOT NULL REFERENCES ejecucion_ruteo (id) ON DELETE CASCADE,
    institucion_id integer NOT NULL REFERENCES institucion (id),
    kits           integer NOT NULL CHECK (kits >= 0),
    PRIMARY KEY (ejecucion_id, institucion_id)
);
