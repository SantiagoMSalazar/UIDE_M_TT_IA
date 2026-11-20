-- Horario de visita usado por cada ejecución y hora de salida de cada ruta, en segundos desde las 00:00; NULL en las guardadas antes.
ALTER TABLE ejecucion_ruteo
    ADD COLUMN hora_inicio_visita_s integer CHECK (hora_inicio_visita_s >= 0 AND hora_inicio_visita_s < 86400),
    ADD COLUMN hora_fin_visita_s    integer CHECK (hora_fin_visita_s >= 0 AND hora_fin_visita_s < 86400),
    ADD CONSTRAINT ejecucion_ruteo_horario_check CHECK (
        (hora_inicio_visita_s IS NULL) = (hora_fin_visita_s IS NULL) AND hora_inicio_visita_s < hora_fin_visita_s
    );

ALTER TABLE ruta_ejecucion
    ADD COLUMN salida_s integer CHECK (salida_s >= 0);
