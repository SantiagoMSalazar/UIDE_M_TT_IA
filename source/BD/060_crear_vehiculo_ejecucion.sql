CREATE TABLE vehiculo_ejecucion (
    ejecucion_id   integer NOT NULL REFERENCES ejecucion_ruteo (id) ON DELETE CASCADE,
    numero         integer NOT NULL CHECK (numero >= 1),
    nombre         text NOT NULL CHECK (char_length(nombre) BETWEEN 1 AND 40),
    tipo           text NOT NULL CHECK (tipo IN ('Camión', 'Furgón', 'Camioneta')),
    placa          text NOT NULL CHECK (placa ~ '^[A-Z]{3}-[0-9]{3,4}$'),
    conductor      text NOT NULL CHECK (char_length(conductor) BETWEEN 1 AND 80),
    capacidad_kits integer NOT NULL CHECK (capacidad_kits >= 1),
    PRIMARY KEY (ejecucion_id, numero)
);
