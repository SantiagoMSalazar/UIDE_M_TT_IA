CREATE TABLE nodo_osm (
    id       bigint PRIMARY KEY,
    latitud  double precision NOT NULL CHECK (latitud BETWEEN -90 AND 90),
    longitud double precision NOT NULL CHECK (longitud BETWEEN -180 AND 180)
);
