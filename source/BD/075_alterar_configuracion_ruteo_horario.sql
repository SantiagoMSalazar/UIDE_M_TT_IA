-- Horario de visita a las escuelas en la configuración vigente, en segundos desde las 00:00: la fila existente toma 07:30 y 16:00.
ALTER TABLE configuracion_ruteo
    ADD COLUMN hora_inicio_visita_s integer NOT NULL DEFAULT 27000 CHECK (hora_inicio_visita_s >= 0 AND hora_inicio_visita_s < 86400),
    ADD COLUMN hora_fin_visita_s    integer NOT NULL DEFAULT 57600 CHECK (hora_fin_visita_s >= 0 AND hora_fin_visita_s < 86400),
    ADD CONSTRAINT configuracion_ruteo_horario_check CHECK (hora_inicio_visita_s < hora_fin_visita_s);
