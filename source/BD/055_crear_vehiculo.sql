CREATE TABLE vehiculo (
    id             integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id     integer NOT NULL REFERENCES auth_user (id) ON DELETE CASCADE,
    nombre         text NOT NULL CHECK (char_length(nombre) BETWEEN 1 AND 40),
    tipo           text NOT NULL CHECK (tipo IN ('Camión', 'Furgón', 'Camioneta')),
    placa          text NOT NULL CHECK (placa ~ '^[A-Z]{3}-[0-9]{3,4}$'),
    conductor      text NOT NULL CHECK (char_length(conductor) BETWEEN 1 AND 80),
    capacidad_kits integer NOT NULL CHECK (capacidad_kits BETWEEN 500 AND 50000),
    disponible     boolean NOT NULL DEFAULT true,
    CONSTRAINT vehiculo_nombre_unico UNIQUE (usuario_id, nombre),
    CONSTRAINT vehiculo_placa_unica UNIQUE (usuario_id, placa)
);
