-- Horario de visita de cada comparación y hora de salida de cada ruta guardada, en segundos desde las 00:00; NULL en las guardadas antes.
ALTER TABLE comparacion_algoritmos
    ADD COLUMN hora_inicio_visita_s integer CHECK (hora_inicio_visita_s >= 0 AND hora_inicio_visita_s < 86400),
    ADD COLUMN hora_fin_visita_s    integer CHECK (hora_fin_visita_s >= 0 AND hora_fin_visita_s < 86400),
    ADD CONSTRAINT comparacion_algoritmos_horario_check CHECK (
        (hora_inicio_visita_s IS NULL) = (hora_fin_visita_s IS NULL) AND hora_inicio_visita_s < hora_fin_visita_s
    );

ALTER TABLE ruta_corrida
    ADD COLUMN salida_s integer CHECK (salida_s >= 0);
