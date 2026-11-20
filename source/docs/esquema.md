# Esquema de la base de datos

Scripts en [`../BD/`](../BD/), aplicados por las migraciones `ruteo/migrations/0001_esquema_inicial.py`, `0002_ejecuciones.py`, `0003_vias.py`, `0004_vias_ejecucion.py`, `0005_recorte_poblados.py`, `0006_bodegas.py`, `0007_cerrojo_bodegas.py`, `0008_estudiantes_institucion.py`, `0009_capacidad_camion.py`, `0010_vehiculos.py`, `0011_flota_ejecucion.py`, `0012_configuracion.py`, `0013_comparaciones.py`, `0014_horario_visita.py`, `0015_velocidad_segura.py`, `0016_provincia_corredor.py`, `0017_pospuestas.py` y `0018_ciclo_entregas.py` con `python manage.py migrate`.

Los usuarios, sus perfiles y las sesiones usan las tablas del sistema de autenticación de Django (`auth_user`, `auth_group` con los grupos `proveedor` y `especialista_ti`, `auth_user_groups` y `django_session`), creadas por sus propias migraciones; en el diagrama solo aparece `auth_user`, con su clave, porque `bodega`, `vehiculo`, `ciclo_entrega` y `ejecucion_ruteo` la referencian.

```mermaid
erDiagram
    canton ||--o{ parroquia : "agrupa"
    parroquia ||--o{ institucion : "ubica"
    sostenimiento ||--o{ institucion : "financia"
    ejecucion_ruteo ||--o{ ruta_ejecucion : "planifica"
    ejecucion_ruteo ||--o{ incumplimiento_ejecucion : "reporta"
    ruta_ejecucion ||--|{ parada_ruta : "visita"
    institucion ||--o{ parada_ruta : "atendida en"
    corredor_vial ||--o{ tramo_corredor : "recorre"
    corredor_vial ||--o{ poblado_corredor : "pasa por"
    consulta_vias ||--o{ estado_corredor_consulta : "informa"
    corredor_vial ||--o{ estado_corredor_consulta : "tiene"
    estado_via ||--o{ estado_corredor_consulta : "oficial"
    estado_via |o--o{ corredor_vial : "forzado"
    ejecucion_ruteo ||--o{ via_ejecucion : "usó"
    corredor_vial ||--o{ via_ejecucion : "en"
    estado_via |o--o{ via_ejecucion : "efectivo"
    auth_user ||--o{ bodega : "tiene"
    auth_user ||--o{ vehiculo : "tiene"
    auth_user |o--o{ ejecucion_ruteo : "ejecutó"
    auth_user ||--o{ ciclo_entrega : "entrega en"
    ciclo_entrega |o--o{ ejecucion_ruteo : "planificada en"
    parada_ruta ||--o| entrega_parada : "entregó"
    ejecucion_ruteo ||--o| bodega_ejecucion : "salió de"
    ejecucion_ruteo ||--o{ pendiente_ejecucion : "deja pendiente"
    institucion ||--o{ pendiente_ejecucion : "pendiente en"
    ejecucion_ruteo ||--o{ pospuesta_ejecucion : "pospone"
    institucion ||--o{ pospuesta_ejecucion : "pospuesta en"
    pospuesta_ejecucion ||--|{ corredor_pospuesta : "aislada por"
    via_ejecucion ||--o{ corredor_pospuesta : "cerrada en"
    ejecucion_ruteo ||--o{ vehiculo_ejecucion : "usó la flota"
    comparacion_algoritmos ||--|{ corrida_comparacion : "corre"
    corrida_comparacion ||--o{ ruta_corrida : "programa"
    ruta_corrida ||--|{ parada_corrida : "visita"
    institucion ||--o{ parada_corrida : "atendida en"
    comparacion_algoritmos |o--o| configuracion_ruteo : "publicada en"

    auth_user {
        integer id PK
    }
    bodega {
        integer id PK
        integer usuario_id FK "NOT NULL, borra en cascada"
        text nombre "NOT NULL, 1 a 80 caracteres, UNIQUE con usuario_id"
        double latitud "NOT NULL, CHECK -90 a 90"
        double longitud "NOT NULL, CHECK -180 a 180"
        integer hora_salida_s "NOT NULL, segundos desde las 00:00, CHECK 0 a 86399"
        boolean principal "NOT NULL, una sola true por usuario_id (índice único parcial)"
    }
    vehiculo {
        integer id PK
        integer usuario_id FK "NOT NULL, borra en cascada"
        text nombre "NOT NULL, 1 a 40 caracteres, UNIQUE con usuario_id"
        text tipo "NOT NULL, CHECK Camión, Furgón o Camioneta"
        text placa "NOT NULL, CHECK ABC-1234 o ABC-123 en mayúsculas, UNIQUE con usuario_id"
        text conductor "NOT NULL, 1 a 80 caracteres"
        integer capacidad_kits "NOT NULL, CHECK 500 a 50000"
        boolean disponible "NOT NULL, DEFAULT true"
    }
    ciclo_entrega {
        integer id PK
        integer usuario_id FK "NOT NULL, borra en cascada"
        integer numero "NOT NULL, CHECK >= 1, UNIQUE con usuario_id; el vigente es el mayor"
        timestamptz iniciado_en "NOT NULL, DEFAULT now()"
    }
    entrega_parada {
        integer parada_id PK, FK "borra en cascada"
        integer kits "NOT NULL, CHECK >= 0"
        timestamptz registrada_en "NOT NULL, DEFAULT now(); se renueva al corregir"
    }
    bodega_ejecucion {
        integer ejecucion_id PK, FK
        integer bodega_id "NOT NULL, sin FK: copia"
        text nombre "NOT NULL, 1 a 80 caracteres"
        double latitud "NOT NULL, CHECK -90 a 90"
        double longitud "NOT NULL, CHECK -180 a 180"
        integer hora_salida_s "NOT NULL, CHECK 0 a 86399"
    }

    canton {
        integer id PK
        text nombre UK "NOT NULL"
    }
    parroquia {
        integer id PK
        integer canton_id FK "NOT NULL"
        text nombre "NOT NULL, UNIQUE con canton_id"
    }
    sostenimiento {
        integer id PK
        text nombre UK "NOT NULL"
    }
    institucion {
        integer id PK
        text amie UK "NOT NULL"
        text nombre "NOT NULL"
        integer parroquia_id FK "NOT NULL"
        integer sostenimiento_id FK "NOT NULL"
        double latitud "NOT NULL, CHECK -90 a 90"
        double longitud "NOT NULL, CHECK -180 a 180"
        integer estudiantes "NOT NULL, DEFAULT 0, CHECK >= 0"
    }
    matriz_osrm {
        integer id PK
        text clave UK "SHA-256 del perfil, los puntos en orden y la versión de velocidades si no es la base"
        text perfil "NOT NULL"
        jsonb puntos "NOT NULL, [[latitud, longitud], ...]"
        jsonb distancias_m "NOT NULL, metros"
        jsonb tiempos_s "NOT NULL, segundos"
        timestamptz creada_en "NOT NULL"
    }
    ejecucion_ruteo {
        integer id PK
        timestamptz creada_en "NOT NULL"
        integer vehiculos "NOT NULL, CHECK >= 1"
        integer dias_habiles "NOT NULL, CHECK >= 1"
        integer max_escuelas_por_ruta "NULL desde la 0009, CHECK >= 1; solo en las anteriores"
        integer capacidad_camion "kits, CHECK >= 1; NULL antes de la 0009; desde la 0011, la capacidad mayor de la flota"
        integer hormigas "NOT NULL, CHECK >= 1"
        integer iteraciones "NOT NULL, CHECK >= 1"
        bigint semilla "NOT NULL, CHECK >= 0"
        double distancia_total_m "NOT NULL, metros, CHECK >= 0"
        boolean factible "NOT NULL"
        double duracion_s "NOT NULL, segundos, CHECK >= 0"
        text version_velocidades "NOT NULL, SHA-256 o vacía (base)"
        integer usuario_id FK "NULL en las anteriores a las bodegas o si se borra el usuario"
        integer hora_inicio_visita_s "CHECK 0 a 86399 y < hora_fin_visita_s; NULL en las anteriores a la 0014"
        integer hora_fin_visita_s "CHECK 0 a 86399; NULL junto con el inicio"
        integer velocidad_segura_kmh "CHECK 10 a 120; NULL en las anteriores a la 0015"
        integer margen_contratiempos_pct "CHECK 0 a 100; NULL junto con la velocidad"
        integer ciclo_id FK "NULL sin dueño o si se borra el usuario; índice"
    }
    ruta_ejecucion {
        integer id PK
        integer ejecucion_id FK "NOT NULL"
        integer numero "NOT NULL, UNIQUE con ejecucion_id"
        integer dia "NOT NULL, CHECK >= 1"
        integer vehiculo "NOT NULL, CHECK >= 1"
        double distancia_m "NOT NULL, CHECK >= 0"
        integer salida_s "segundos desde las 00:00, CHECK >= 0; NULL en las anteriores a la 0014"
    }
    parada_ruta {
        integer id PK
        integer ruta_id FK "NOT NULL"
        integer orden "NOT NULL, UNIQUE con ruta_id"
        integer institucion_id FK "NOT NULL"
        integer fin_servicio_s "NOT NULL, segundos desde las 00:00"
        integer kits "CHECK >= 0; NULL en las anteriores a la 0009"
    }
    pendiente_ejecucion {
        integer ejecucion_id PK, FK "borra en cascada"
        integer institucion_id PK, FK
        integer kits_pendientes "NOT NULL, CHECK > 0"
    }
    pospuesta_ejecucion {
        integer ejecucion_id PK, FK "borra en cascada"
        integer institucion_id PK, FK
        integer kits "NOT NULL, CHECK >= 0"
    }
    corredor_pospuesta {
        integer ejecucion_id PK, FK "a pospuesta_ejecucion y a via_ejecucion, borra en cascada"
        integer institucion_id PK, FK "a pospuesta_ejecucion"
        integer corredor_id PK, FK "a via_ejecucion"
    }
    vehiculo_ejecucion {
        integer ejecucion_id PK, FK "borra en cascada"
        integer numero PK "CHECK >= 1; 1..K por id del vehículo"
        text nombre "NOT NULL, 1 a 40 caracteres"
        text tipo "NOT NULL, CHECK Camión, Furgón o Camioneta"
        text placa "NOT NULL, CHECK ABC-1234 o ABC-123"
        text conductor "NOT NULL, 1 a 80 caracteres"
        integer capacidad_kits "NOT NULL, CHECK >= 1"
    }
    configuracion_ruteo {
        boolean id PK "DEFAULT true, CHECK id: una sola fila"
        integer dias_habiles "NOT NULL, CHECK 1 a 60"
        integer hormigas "NOT NULL, CHECK >= 1"
        integer iteraciones "NOT NULL, CHECK >= 1"
        double alfa "NOT NULL, CHECK >= 0"
        double beta "NOT NULL, CHECK >= 0"
        double rho "NOT NULL, CHECK > 0 y <= 1"
        double p_mejor "NOT NULL, CHECK > 0 y < 1"
        integer semilla "NOT NULL, CHECK >= 0"
        integer comparacion_id FK "NULL si no se publicó ninguna"
        integer hora_inicio_visita_s "NOT NULL, DEFAULT 27000 (07:30), CHECK 0 a 86399 y < hora_fin_visita_s"
        integer hora_fin_visita_s "NOT NULL, DEFAULT 57600 (16:00), CHECK 0 a 86399"
        integer velocidad_segura_kmh "NOT NULL, DEFAULT 60, CHECK 10 a 120"
        integer margen_contratiempos_pct "NOT NULL, DEFAULT 15, CHECK 0 a 100"
    }
    comparacion_algoritmos {
        integer id PK
        timestamptz creada_en "NOT NULL, DEFAULT now()"
        integer instituciones "NOT NULL, CHECK >= 1"
        integer vehiculos "NOT NULL, CHECK >= 1"
        integer capacidad_camion "NOT NULL, CHECK >= 1"
        integer dias_habiles "NOT NULL, CHECK >= 1"
        double deposito_latitud "NOT NULL, CHECK -90 a 90"
        double deposito_longitud "NOT NULL, CHECK -180 a 180"
        integer hormigas "NOT NULL, CHECK >= 1"
        integer iteraciones "NOT NULL, CHECK >= 1"
        double alfa "NOT NULL, CHECK >= 0"
        double beta "NOT NULL, CHECK >= 0"
        double rho "NOT NULL, CHECK > 0 y <= 1"
        double p_mejor "NOT NULL, CHECK > 0 y < 1"
        integer hora_inicio_visita_s "CHECK 0 a 86399 y < hora_fin_visita_s; NULL en las anteriores a la 0014"
        integer hora_fin_visita_s "CHECK 0 a 86399; NULL junto con el inicio"
        integer velocidad_segura_kmh "CHECK 10 a 120; NULL en las anteriores a la 0015"
        integer margen_contratiempos_pct "CHECK 0 a 100; NULL junto con la velocidad"
    }
    corrida_comparacion {
        integer id PK
        integer comparacion_id FK "NOT NULL, borra en cascada"
        text algoritmo "NOT NULL, CHECK aco, gwo, clarke_wright u ortools"
        integer semilla "CHECK >= 0; NOT NULL solo en aco y gwo; UNIQUE NULLS NOT DISTINCT con comparacion_id y algoritmo"
        double distancia_m "NOT NULL, CHECK >= 0"
        integer rutas "NOT NULL, CHECK >= 0"
        integer dias "NOT NULL, CHECK >= 0"
        boolean factible "NOT NULL"
        double segundos "NOT NULL, CHECK >= 0"
        double ventana_pct "NOT NULL, CHECK 0 a 100"
    }
    ruta_corrida {
        integer id PK
        integer corrida_id FK "NOT NULL, borra en cascada"
        integer numero "NOT NULL, CHECK >= 1, UNIQUE con corrida_id"
        integer dia "NOT NULL, CHECK >= 1"
        integer vehiculo "NOT NULL, CHECK >= 1"
        double distancia_m "NOT NULL, CHECK >= 0"
        integer salida_s "segundos desde las 00:00, CHECK >= 0; NULL en las anteriores a la 0014"
    }
    parada_corrida {
        integer id PK
        integer ruta_id FK "NOT NULL, borra en cascada"
        integer orden "NOT NULL, CHECK >= 1, UNIQUE con ruta_id"
        integer institucion_id FK "NOT NULL"
        integer fin_servicio_s "NOT NULL, CHECK >= 0"
        integer kits "NOT NULL, CHECK >= 0"
    }
    incumplimiento_ejecucion {
        integer id PK
        integer ejecucion_id FK "NOT NULL"
        integer orden "NOT NULL, UNIQUE con ejecucion_id"
        text mensaje "NOT NULL"
    }
    estado_via {
        integer id PK
        text nombre UK "NOT NULL"
    }
    corredor_vial {
        integer id PK
        text id_ecu911 UK "NOT NULL"
        text descripcion "NOT NULL"
        jsonb geometria "NOT NULL, [[latitud, longitud], ...]"
        integer estado_forzado_id FK "NULL si no está forzado"
        text provincia "NOT NULL, IMBABURA por defecto"
    }
    tramo_corredor {
        integer corredor_id PK, FK
        bigint nodo_desde PK "nodo OSM"
        bigint nodo_hasta PK "nodo OSM, CHECK <> nodo_desde"
    }
    nodo_osm {
        bigint id PK "nodo OSM"
        double latitud "NOT NULL"
        double longitud "NOT NULL"
    }
    poblado_corredor {
        integer corredor_id PK, FK
        double latitud PK
        double longitud PK
    }
    consulta_vias {
        integer id PK
        timestamptz consultada_en "NOT NULL"
    }
    estado_corredor_consulta {
        integer consulta_id PK, FK
        integer corredor_id PK, FK
        integer estado_via_id FK "NOT NULL"
        text observaciones "NOT NULL"
    }
    via_ejecucion {
        integer ejecucion_id PK, FK
        integer corredor_id PK, FK
        integer estado_via_id FK "NULL si el corredor no tenía estado"
    }
```

`institucion` guarda las escuelas atendidas por el PAE que `manage.py importar_instituciones` lee de la hoja `Nodos` de `../BD/datos/dataset_final.xlsx` (filas con `tipo_nodo = institucion` y `atendida_pae` verdadero). `estudiantes` es el número de estudiantes de la institución y depende solo de ella, lo que mantiene la tercera forma normal; el motor lo usa como demanda en kits (1 kit por estudiante). Las instituciones registradas antes de la migración `0008` quedan con 0 hasta reimportarlas.

`matriz_osrm` es el caché de la matriz `table` de OSRM; no se relaciona con `institucion` porque guarda cualquier conjunto ordenado de puntos (el depósito primero).

Cada `POST /api/ruteo/ejecuciones/` guarda una fila en `ejecucion_ruteo` con sus rutas, paradas (en orden de visita) e incumplimientos; borrar una ejecución borra sus hijos en cascada.

Desde la migración `0009`, cada ejecución guarda `capacidad_camion` y cada parada sus `kits`; una escuela dividida tiene una parada en cada ruta que la atiende. La carga de una ruta no se guarda: es la suma de los kits de sus paradas, así que se deriva al leer y no rompe la tercera forma normal. `pendiente_ejecucion` guarda, por ejecución e institución, los kits que no cupieron en `vehiculos × dias_habiles` rutas (solo mayores que 0). Las ejecuciones anteriores conservan su fila sin cambios: `max_escuelas_por_ruta` con su valor, `capacidad_camion` y `kits` en NULL y sin pendientes; las nuevas dejan `max_escuelas_por_ruta` en NULL.

`corredor_vial` es el catálogo de corredores de Imbabura del ECU 911, trazado por `manage.py trazar_corredores` desde `../BD/datos/corredores_imbabura.json` (cada lugar se ubica en el centro de las escuelas de su parroquia o con coordenadas `manual`; `nota` documenta cada corredor). `tramo_corredor` guarda los pares consecutivos de nodos OSM de la ruta en ambos sentidos, que alimentan el archivo de velocidades de OSRM; `nodo_osm` guarda la coordenada de cada nodo (sin clave foránea desde `tramo_corredor`: un par sin coordenada nunca se recorta) y `poblado_corredor` los lugares del corredor marcados `poblado`. Al calcular las velocidades, el estado de un corredor no se aplica a los pares con sus dos nodos a `RUTEO_RADIO_POBLADO_KM` o menos de uno de sus pueblos, así que cambiar el radio no requiere volver a trazar. Cada `GET /api/ruteo/vias/` que logra consultar al ECU 911 guarda una `consulta_vias` con el estado oficial y las observaciones de cada corredor; el estado forzado es aparte (`corredor_vial.estado_forzado_id`) y el efectivo es el forzado si existe o, si no, el oficial de la última consulta. Cada ejecución guarda en `ejecucion_ruteo.version_velocidades` la versión de velocidades aplicada en OSRM y en `via_ejecucion` el estado efectivo de cada corredor en ese momento.

`bodega` guarda las bodegas de cada proveedor (`auth_user`); borrar el usuario borra sus bodegas. Las reglas (la primera es la principal, al borrar la principal pasa a serlo la de menor id, hora anterior a las 16:00, dentro de Imbabura y a 500 m o menos de una vía) viven en `ruteo/dominio/bodegas.py`; el esquema solo garantiza el nombre único por proveedor y una principal como máximo.

`vehiculo` guarda la flota de cada proveedor (`auth_user`), que puede ser mixta: cada vehículo tiene su capacidad en kits. Borrar el usuario borra sus vehículos. Las reglas (nombre de 1 a 40 caracteres, tipo, placa `ABC-1234` o `ABC-123` guardada en mayúsculas, conductor de 1 a 80 caracteres, capacidad de 500 a 50000 kits, nombre y placa únicos por proveedor) viven en `ruteo/dominio/vehiculos.py`; el esquema las repite con `CHECK` y `UNIQUE (usuario_id, nombre)` y `UNIQUE (usuario_id, placa)`, cuyas violaciones el repositorio traduce a los mensajes del dominio. El tipo es uno de tres valores fijos y depende solo del vehículo, así que un `CHECK` basta y mantiene la tercera forma normal sin una tabla de catálogo.

Desde la migración `0011`, cada ejecución guarda en `vehiculo_ejecucion` una copia de la flota usada: los vehículos disponibles del proveedor numerados 1..K en orden de id, con nombre, tipo, placa, conductor y capacidad tal como eran al ejecutar. `ruta_ejecucion.vehiculo` es ese `numero`. Es una copia sin clave foránea a `vehiculo`, como `bodega_ejecucion`, porque el vehículo se puede editar o borrar después; sus datos dependen de la ejecución y del número, lo que mantiene la tercera forma normal. `ejecucion_ruteo.vehiculos` guarda K y `capacidad_camion` la capacidad mayor de la flota, que es la que se usa para dividir las escuelas cuya demanda la supera. La API la devuelve `null` en las ejecuciones con flota, porque ya no hay una sola capacidad, y se obtiene como el máximo de `capacidad_kits` de `vehiculo_ejecucion`. Así, la columna significa cosas distintas según la época de la ejecución: antes de la `0009` es NULL; entre la `0009` y la `0011` es la capacidad de cada uno de los camiones, que eran todos iguales; desde la `0011` es la del vehículo más grande de la flota. Para saber de qué época es una fila, hay que ver si tiene filas en `vehiculo_ejecucion`. Las ejecuciones anteriores no tienen filas y conservan sus parámetros.

Desde la migración `0012`, `configuracion_ruteo` guarda la configuración vigente única de la planificación, la misma para todos los proveedores: los días hábiles del ciclo que fija el especialista TI, los parámetros de ACO publicados (`hormigas`, `iteraciones`, `alfa`, `beta`, `rho`, `p_mejor`) con la `semilla` de producción y la comparación de la que salieron. La clave `id` es un booleano que solo admite `true`, así que la tabla tiene a lo sumo una fila; sin fila rige la configuración por defecto del dominio (`ruteo/dominio/configuracion.py`): 15 días hábiles, los `ParametrosAco` y ninguna comparación. Las reglas viven en el dominio y el esquema las repite con `CHECK`. Cada `POST /api/ruteo/ejecuciones/` lee esta configuración; la ejecución sigue guardando sus propios `dias_habiles`, `hormigas`, `iteraciones` y `semilla`, así que cambiar la configuración no altera las ejecuciones guardadas. Todas las columnas dependen solo de la configuración única, lo que mantiene la tercera forma normal.

Desde la migración `0013`, `manage.py comparar_algoritmos --guardar` guarda en `comparacion_algoritmos` el escenario fijo de la comparación (instituciones, vehículos, capacidad y días hábiles vigentes), el depósito y los parámetros de ACO; en `corrida_comparacion` una fila por algoritmo y semilla (Clarke-Wright y OR-Tools sin semilla) con distancia, rutas, días, factibilidad, segundos y ventana (porcentaje de paradas programadas que terminan a lo sumo a la hora límite de servicio); y en `ruta_corrida` y `parada_corrida` solo las rutas de la mejor corrida de cada algoritmo (la de menor distancia; ante empate, la primera semilla). Las semillas no se guardan aparte: son las de las corridas de ACO y GWO, y el número de corridas por algoritmo se cuenta al leer. La carga de una ruta se deriva de los kits de sus paradas, como en las ejecuciones. Las estadísticas (Friedman, Wilcoxon, Mann-Whitney, brechas y medias) no se guardan: se calculan al leer desde las corridas, lo que mantiene la tercera forma normal. `configuracion_ruteo.comparacion_id` pasa a ser clave foránea a `comparacion_algoritmos`; la migración la deja en NULL antes de crearla porque antes no había comparaciones guardadas.

Desde la migración `0014`, `configuracion_ruteo` guarda también el horario de visita a las escuelas que fija el especialista TI (`hora_inicio_visita_s` y `hora_fin_visita_s`, en segundos desde las 00:00); la fila que ya existía toma 07:30 y 16:00, los mismos valores por defecto del dominio. Cada ejecución y cada comparación guardan el horario con que se calcularon en sus propias columnas, y cada ruta (`ruta_ejecucion.salida_s` y `ruta_corrida.salida_s`) la hora a la que sale de la bodega, que puede ser posterior a la de la bodega para llegar a la primera escuela a la hora de inicio o después (`source/docs/decisiones.md`, D4). Las filas guardadas antes quedan en NULL y la API las devuelve `null`; el esquema exige que el inicio y el fin sean ambos NULL o ambos no nulos, con el inicio antes del fin. La salida depende de la ruta y el horario de la ejecución o comparación, lo que mantiene la tercera forma normal.

Desde la migración `0015`, `configuracion_ruteo` guarda también la velocidad segura (`velocidad_segura_kmh`, de 10 a 120) y el margen para contratiempos (`margen_contratiempos_pct`, de 0 a 100) que fija el especialista TI; la fila que ya existía toma 60 km/h y 15 %, los mismos valores por defecto del dominio. Al armar la instancia, cada viaje entre dos puntos dura `max(duración de OSRM, distancia / velocidad segura) × (1 + margen / 100)`: se aplica una sola vez a la matriz de tiempos, común a todos los motores, y las distancias no cambian (`source/docs/decisiones.md`, D5). Cada ejecución y cada comparación guardan los dos valores con que se calcularon en sus propias columnas; las filas guardadas antes quedan en NULL y la API las devuelve `null`. El esquema exige que ambos sean NULL o ambos no nulos. Los dos dependen solo de la configuración, la ejecución o la comparación, lo que mantiene la tercera forma normal.

Desde la migración `0016`, `corredor_vial.provincia` guarda la provincia del ECU 911 de cada corredor (IMBABURA, CARCHI, ESMERALDAS, PICHINCHA o SUCUMBIOS). `trazar_corredores` la toma del campo `provincia` de cada corredor del catálogo (`../BD/datos/corredores_vecinas.json`); `corredores_imbabura.json` no lo trae y sus corredores quedan en IMBABURA, el valor por defecto que también toman los corredores que ya existían al migrar. Los de las provincias vecinas reciben la suya al volver a trazarlos. La API de vías devuelve la provincia en cada corredor y el panel de vías agrupa por ella. La provincia depende solo del corredor, lo que mantiene la tercera forma normal.

Desde la migración `0017`, una ejecución cuyas vías cerradas dejan escuelas sin ninguna ruta con la bodega ya no se aborta: planifica las alcanzables y guarda en `pospuesta_ejecucion`, por escuela, los kits que no se entregaron (su demanda), y en `corredor_pospuesta` los corredores cerrados que la aíslan (hoy, todos los cerrados de la ejecución, los mismos que listaba el 409 anterior). Cada corredor de `corredor_pospuesta` es clave foránea a `via_ejecucion` de la misma ejecución, así que su descripción y su estado no se repiten. Las pospuestas no son pendientes (`pendiente_ejecucion` sigue siendo lo que no cupo en la flota) ni incumplimientos. Las ejecuciones anteriores no tienen filas y la API devuelve `pospuestas: []`: antes de la `0017` una escuela sin acceso abortaba la ejecución con 409, así que ninguna guardada pudo tener pospuestas. Si ninguna escuela tiene ruta (o la bodega queda aislada) se sigue respondiendo 409 sin guardar nada. Los kits dependen de la ejecución y la escuela, y la relación con los corredores va en su propia tabla, lo que mantiene la tercera forma normal.

Desde la migración `0018`, cada proveedor tiene sus ciclos de entregas en `ciclo_entrega`, numerados desde 1; el vigente es el de mayor número y se crea el 1 la primera vez que se pide. Cada ejecución guarda en `ejecucion_ruteo.ciclo_id` el ciclo vigente de su dueño al ejecutarse; al migrar, las ejecuciones que ya tenían dueño quedan en un ciclo 1 por proveedor que empieza con la primera de ellas, y las que no tienen dueño quedan sin ciclo. `entrega_parada` guarda, por parada, los kits que el proveedor registró como entregados; volver a registrar la misma parada reemplaza el valor (no suma), así se corrige un error. Lo entregado a una escuela en un ciclo es la suma de sus paradas en las ejecuciones de ese ciclo, y la siguiente ejecución del proveedor planifica por escuela lo que falta (demanda − entregado) y omite las que tienen registro y no les falta nada; las pospuestas guardan también lo que falta. "Iniciar nuevo ciclo" agrega otra fila con el número siguiente: la demanda vuelve a ser completa y las entregas de los ciclos anteriores se conservan como historial, sin poder cambiarse. Las reglas (los kits, de 0 hasta lo que le falta a la escuela en el ciclo sin contar lo que ya tenía la parada, y quién registra) viven en `ruteo/dominio/ciclo.py` y `ruteo/aplicacion/ciclo.py`; el esquema solo exige kits de 0 o más. El usuario del ciclo no se repite en la entrega ni el ciclo en la parada: se llega a ellos por la ruta y la ejecución, lo que mantiene la tercera forma normal.

Cada ejecución guarda su dueño en `ejecucion_ruteo.usuario_id` y en `bodega_ejecucion` una copia de la bodega de salida (id, nombre, coordenadas y hora) tal como era al ejecutar. Es una copia y no una clave foránea a `bodega` porque la bodega se puede mover, renombrar o borrar después, y la ejecución debe seguir mostrando y trazando sus rutas desde donde realmente salió; por eso `bodega_id` no referencia `bodega` y los demás campos dependen de la ejecución, no de `bodega_id` (la misma bodega puede aparecer con datos distintos en dos ejecuciones), lo que mantiene la tercera forma normal. La relación es 1 a 0..1 en tabla aparte para no dejar en `ejecucion_ruteo` cinco columnas nulas a la vez: las ejecuciones anteriores a las bodegas no tienen fila ni dueño y se trazan desde `RUTEO_DEPOSITO_*`.

## Funciones de acceso a datos

| Función | Uso |
|---|---|
| `fn_registrar_institucion(amie, nombre, canton, parroquia, sostenimiento, latitud, longitud)` | Inserta o actualiza por AMIE, creando cantón, parroquia y sostenimiento si no existen |
| `fn_listar_instituciones()` | Instituciones ordenadas por AMIE |
| `fn_registrar_institucion_estudiantes(amie, nombre, canton, parroquia, sostenimiento, latitud, longitud, estudiantes)` | Registra o actualiza con `fn_registrar_institucion` y guarda sus estudiantes |
| `fn_listar_instituciones_estudiantes()` | Instituciones con sus estudiantes, ordenadas por AMIE |
| `fn_buscar_matriz_osrm(clave)` | Matrices guardadas bajo la clave |
| `fn_guardar_matriz_osrm(clave, perfil, puntos, distancias_m, tiempos_s)` | Guarda o reemplaza las matrices de una clave |
| `fn_guardar_ejecucion_ruteo(ejecucion jsonb)` | Guarda una ejecución completa (parámetros, rutas, paradas por AMIE e incumplimientos) y devuelve su id |
| `fn_obtener_ejecucion_ruteo(id)` | La ejecución completa en JSON, o NULL si no existe |
| `fn_centroide_parroquia(canton, parroquia)` | Promedio de latitud y longitud de las instituciones de la parroquia (NULL si no tiene) |
| `fn_registrar_corredor_vial(id_ecu911, descripcion, geometria, pares)` | Inserta o actualiza el corredor y reemplaza sus pares de nodos |
| `fn_guardar_consulta_vias(estados jsonb)` | Guarda una consulta con el estado oficial y las observaciones por corredor; ignora ids desconocidos |
| `fn_listar_corredores_viales()` | Corredores con el estado de su última consulta, el forzado y la geometría, ordenados por id del ECU 911 |
| `fn_forzar_estado_corredor(id_ecu911, estado)` | Fija el estado forzado o lo quita con NULL; false si el corredor no existe |
| `fn_listar_tramos_corredores()` | Pares de nodos (id del ECU 911, desde, hasta) de todos los corredores |
| `fn_registrar_corredor_vial_nodos(id_ecu911, descripcion, geometria, pares, nodos, poblados)` | Registra con `fn_registrar_corredor_vial`, guarda o actualiza la coordenada de cada nodo y reemplaza los pueblos del corredor |
| `fn_listar_tramos_corredores_coordenadas()` | Los pares de `fn_listar_tramos_corredores` con la latitud y longitud de cada nodo (NULL si no se conoce) |
| `fn_listar_poblados_corredores()` | Pueblos de paso (id del ECU 911, latitud, longitud) de todos los corredores |
| `fn_guardar_ejecucion_ruteo_vias(ejecucion jsonb)` | Guarda la ejecución con `fn_guardar_ejecucion_ruteo`, su versión de velocidades y el estado de cada corredor; ignora ids desconocidos y devuelve su id |
| `fn_obtener_ejecucion_ruteo_vias(id)` | La ejecución de `fn_obtener_ejecucion_ruteo` con `version_velocidades` y `vias` (id, descripción y estado por corredor), o NULL si no existe |
| `fn_listar_bodegas(usuario_id)` | Bodegas del usuario ordenadas por id |
| `fn_crear_bodega(usuario_id, nombre, latitud, longitud, hora_salida_s, principal)` | Guarda una bodega y devuelve su id |
| `fn_actualizar_bodega(usuario_id, id, nombre, latitud, longitud, hora_salida_s)` | Cambia una bodega del usuario sin tocar su marca de principal |
| `fn_eliminar_bodega(usuario_id, id)` | Borra una bodega del usuario |
| `fn_marcar_bodega_principal(usuario_id, id)` | Deja esa bodega del usuario como su única principal |
| `fn_bloquear_bodegas_usuario(usuario_id)` | Toma hasta el fin de la transacción el cerrojo consultivo de las bodegas del usuario (`pg_advisory_xact_lock`); cada alta, cambio, baja o marca de principal lo toma primero para que dos peticiones simultáneas del mismo proveedor no se crucen |
| `fn_listar_vehiculos(usuario_id)` | Vehículos del usuario ordenados por id |
| `fn_guardar_vehiculo(usuario_id, id, nombre, tipo, placa, conductor, capacidad_kits, disponible)` | Con `id` NULL da de alta el vehículo; si no, reemplaza los datos del vehículo del usuario con ese id. Devuelve el id |
| `fn_eliminar_vehiculo(usuario_id, id)` | Borra un vehículo del usuario |
| `fn_bloquear_vehiculos_usuario(usuario_id)` | Toma hasta el fin de la transacción el cerrojo consultivo de los vehículos del usuario (`pg_advisory_xact_lock`); cada alta, cambio o baja lo toma antes de leer la flota para que dos peticiones simultáneas del mismo proveedor no se crucen |
| `fn_guardar_ejecucion_ruteo_bodega(ejecucion jsonb)` | Guarda la ejecución con `fn_guardar_ejecucion_ruteo_vias`, su `usuario_id` y, si trae `bodega`, su copia; devuelve su id |
| `fn_obtener_ejecucion_ruteo_bodega(id)` | La ejecución de `fn_obtener_ejecucion_ruteo_vias` con `usuario_id` y `bodega` (NULL si no tiene), o NULL si no existe |
| `fn_guardar_ejecucion_ruteo_capacidad(ejecucion jsonb)` | Guarda la ejecución con `fn_guardar_ejecucion_ruteo_bodega`, su `capacidad_camion`, los `kits` de cada parada y los `pendientes` (AMIE y kits); devuelve su id |
| `fn_obtener_ejecucion_ruteo_capacidad(id)` | La ejecución de `fn_obtener_ejecucion_ruteo_bodega` con `capacidad_camion`, cada ruta con `carga` (suma de kits) y paradas con `kits` (NULL en las anteriores) y `pendientes` por AMIE, o NULL si no existe |
| `fn_guardar_ejecucion_ruteo_flota(ejecucion jsonb)` | Guarda la ejecución con `fn_guardar_ejecucion_ruteo_capacidad` y la copia de cada vehículo de `flota`; devuelve su id |
| `fn_obtener_ejecucion_ruteo_flota(id)` | La ejecución de `fn_obtener_ejecucion_ruteo_capacidad` con `flota` ordenada por número (`[]` en las anteriores), o NULL si no existe |
| `fn_obtener_configuracion_ruteo()` | La configuración vigente (días hábiles, parámetros de ACO, semilla y comparación), o ninguna fila si nunca se guardó |
| `fn_guardar_configuracion_ruteo(dias_habiles, hormigas, iteraciones, alfa, beta, rho, p_mejor, semilla, comparacion_id)` | Crea la única fila de la configuración o reemplaza todos sus campos |
| `fn_guardar_comparacion_algoritmos(comparacion jsonb)` | Guarda la comparación, cada corrida y las rutas que traiga con sus paradas por AMIE (orden, fin de servicio y kits); devuelve su id |
| `fn_listar_comparaciones_algoritmos()` | Comparaciones de la más nueva a la más vieja con su escenario, ACO y corridas por algoritmo |
| `fn_obtener_comparacion_algoritmos(id)` | La comparación en JSON con sus corridas por algoritmo y semilla y sus rutas con `carga` y paradas, o NULL si no existe |
| `fn_bloquear_configuracion_ruteo()` | Toma hasta el fin de la transacción el cerrojo consultivo de la configuración (`pg_advisory_xact_lock`); cambiar los días o el horario y publicar ACO lo toman antes de leerla para que dos cambios simultáneos no se pisen |
| `fn_obtener_configuracion_ruteo_horario()` | La configuración vigente de `fn_obtener_configuracion_ruteo` con `hora_inicio_visita_s` y `hora_fin_visita_s`, o ninguna fila si nunca se guardó |
| `fn_guardar_configuracion_ruteo_horario(dias_habiles, hormigas, iteraciones, alfa, beta, rho, p_mejor, semilla, comparacion_id, hora_inicio_visita_s, hora_fin_visita_s)` | Guarda con `fn_guardar_configuracion_ruteo` y le fija el horario de visita |
| `fn_guardar_ejecucion_ruteo_horario(ejecucion jsonb)` | Guarda la ejecución con `fn_guardar_ejecucion_ruteo_flota`, su horario de visita y la `salida_s` de cada ruta; devuelve su id |
| `fn_obtener_ejecucion_ruteo_horario(id)` | La ejecución de `fn_obtener_ejecucion_ruteo_flota` con `hora_inicio_visita_s`, `hora_fin_visita_s` y la `salida_s` de cada ruta (NULL en las anteriores), o NULL si no existe |
| `fn_guardar_comparacion_algoritmos_horario(comparacion jsonb)` | Guarda la comparación con `fn_guardar_comparacion_algoritmos`, su horario de visita y la `salida_s` de cada ruta; devuelve su id |
| `fn_obtener_comparacion_algoritmos_horario(id)` | La comparación de `fn_obtener_comparacion_algoritmos` con `hora_inicio_visita_s`, `hora_fin_visita_s` y la `salida_s` de cada ruta (NULL en las anteriores), o NULL si no existe |
| `fn_obtener_configuracion_ruteo_velocidad()` | La configuración vigente de `fn_obtener_configuracion_ruteo_horario` con `velocidad_segura_kmh` y `margen_contratiempos_pct`, o ninguna fila si nunca se guardó |
| `fn_guardar_configuracion_ruteo_velocidad(dias_habiles, hormigas, iteraciones, alfa, beta, rho, p_mejor, semilla, comparacion_id, hora_inicio_visita_s, hora_fin_visita_s, velocidad_segura_kmh, margen_contratiempos_pct)` | Guarda con `fn_guardar_configuracion_ruteo_horario` y le fija la velocidad segura y el margen |
| `fn_guardar_ejecucion_ruteo_velocidad(ejecucion jsonb)` | Guarda la ejecución con `fn_guardar_ejecucion_ruteo_horario`, su velocidad segura y su margen; devuelve su id |
| `fn_obtener_ejecucion_ruteo_velocidad(id)` | La ejecución de `fn_obtener_ejecucion_ruteo_horario` con `velocidad_segura_kmh` y `margen_contratiempos_pct` (NULL en las anteriores), o NULL si no existe |
| `fn_guardar_comparacion_algoritmos_velocidad(comparacion jsonb)` | Guarda la comparación con `fn_guardar_comparacion_algoritmos_horario`, su velocidad segura y su margen; devuelve su id |
| `fn_obtener_comparacion_algoritmos_velocidad(id)` | La comparación de `fn_obtener_comparacion_algoritmos_horario` con `velocidad_segura_kmh` y `margen_contratiempos_pct` (NULL en las anteriores), o NULL si no existe |
| `fn_registrar_corredor_vial_provincia(id_ecu911, descripcion, geometria, pares, nodos, poblados, provincia)` | Registra con `fn_registrar_corredor_vial_nodos` y le fija la provincia al corredor; devuelve su id |
| `fn_listar_corredores_viales_provincia()` | Los corredores de `fn_listar_corredores_viales` con la provincia de cada uno, ordenados por id del ECU 911 |
| `fn_guardar_ejecucion_ruteo_pospuestas(ejecucion jsonb)` | Guarda la ejecución con `fn_guardar_ejecucion_ruteo_velocidad` y las `pospuestas` (AMIE, kits e ids de los corredores cerrados que la aíslan); devuelve su id |
| `fn_obtener_ejecucion_ruteo_pospuestas(id)` | La ejecución de `fn_obtener_ejecucion_ruteo_velocidad` con las `pospuestas` por AMIE, cada una con sus kits y sus corredores (id, descripción y estado en la ejecución); `[]` en las anteriores, o NULL si no existe |
| `fn_bloquear_ciclo_usuario(usuario_id)` | Toma hasta el fin de la transacción el cerrojo del ciclo de entregas del usuario |
| `fn_obtener_ciclo_vigente(usuario_id)` | El ciclo vigente del usuario (id, número e inicio); si no tiene ninguno, crea el 1 |
| `fn_iniciar_ciclo_entrega(usuario_id)` | Crea y devuelve el ciclo siguiente del usuario |
| `fn_listar_entregas_ciclo(ciclo_id)` | Kits entregados por AMIE en las paradas de las ejecuciones del ciclo, solo las escuelas con algún registro |
| `fn_registrar_entrega_parada(ejecucion_id, numero, orden, kits)` | Fija los kits entregados en la parada de ese orden de esa ruta, reemplazando el registro anterior |
| `fn_guardar_ejecucion_ruteo_ciclo(ejecucion jsonb)` | Guarda la ejecución con `fn_guardar_ejecucion_ruteo_pospuestas` y su `ciclo_id`; devuelve su id |
| `fn_obtener_ejecucion_ruteo_ciclo(id)` | La ejecución de `fn_obtener_ejecucion_ruteo_pospuestas` con su `ciclo_id` y las `entregas` registradas (número de ruta, orden y kits); `[]` sin registros, o NULL si no existe |
