# Esquema de la base de datos

Scripts en [`../BD/`](../BD/), aplicados por las migraciones `ruteo/migrations/0001_esquema_inicial.py`, `0002_ejecuciones.py`, `0003_vias.py`, `0004_vias_ejecucion.py` y `0005_recorte_poblados.py` con `python manage.py migrate`.

Los usuarios, sus perfiles y las sesiones usan las tablas del sistema de autenticación de Django (`auth_user`, `auth_group` con los grupos `proveedor` y `especialista_ti`, `auth_user_groups` y `django_session`), creadas por sus propias migraciones; no aparecen en el diagrama.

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
        integer max_escuelas_por_ruta "NOT NULL, CHECK >= 1"
        integer hormigas "NOT NULL, CHECK >= 1"
        integer iteraciones "NOT NULL, CHECK >= 1"
        bigint semilla "NOT NULL, CHECK >= 0"
        double distancia_total_m "NOT NULL, metros, CHECK >= 0"
        boolean factible "NOT NULL"
        double duracion_s "NOT NULL, segundos, CHECK >= 0"
        text version_velocidades "NOT NULL, SHA-256 o vacía (base)"
    }
    ruta_ejecucion {
        integer id PK
        integer ejecucion_id FK "NOT NULL"
        integer numero "NOT NULL, UNIQUE con ejecucion_id"
        integer dia "NOT NULL, CHECK >= 1"
        integer vehiculo "NOT NULL, CHECK >= 1"
        double distancia_m "NOT NULL, CHECK >= 0"
    }
    parada_ruta {
        integer id PK
        integer ruta_id FK "NOT NULL"
        integer orden "NOT NULL, UNIQUE con ruta_id"
        integer institucion_id FK "NOT NULL"
        integer fin_servicio_s "NOT NULL, segundos desde las 00:00"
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

`matriz_osrm` es el caché de la matriz `table` de OSRM; no se relaciona con `institucion` porque guarda cualquier conjunto ordenado de puntos (el depósito primero).

Cada `POST /api/ruteo/ejecuciones/` guarda una fila en `ejecucion_ruteo` con sus rutas, paradas (en orden de visita) e incumplimientos; borrar una ejecución borra sus hijos en cascada.

`corredor_vial` es el catálogo de corredores de Imbabura del ECU 911, trazado por `manage.py trazar_corredores` desde `../BD/datos/corredores_imbabura.json` (cada lugar se ubica en el centro de las escuelas de su parroquia o con coordenadas `manual`; `nota` documenta cada corredor). `tramo_corredor` guarda los pares consecutivos de nodos OSM de la ruta en ambos sentidos, que alimentan el archivo de velocidades de OSRM; `nodo_osm` guarda la coordenada de cada nodo (sin clave foránea desde `tramo_corredor`: un par sin coordenada nunca se recorta) y `poblado_corredor` los lugares del corredor marcados `poblado`. Al calcular las velocidades, el estado de un corredor no se aplica a los pares con sus dos nodos a `RUTEO_RADIO_POBLADO_KM` o menos de uno de sus pueblos, así que cambiar el radio no requiere volver a trazar. Cada `GET /api/ruteo/vias/` que logra consultar al ECU 911 guarda una `consulta_vias` con el estado oficial y las observaciones de cada corredor; el estado forzado es aparte (`corredor_vial.estado_forzado_id`) y el efectivo es el forzado si existe o, si no, el oficial de la última consulta. Cada ejecución guarda en `ejecucion_ruteo.version_velocidades` la versión de velocidades aplicada en OSRM y en `via_ejecucion` el estado efectivo de cada corredor en ese momento.

## Funciones de acceso a datos

| Función | Uso |
|---|---|
| `fn_registrar_institucion(amie, nombre, canton, parroquia, sostenimiento, latitud, longitud)` | Inserta o actualiza por AMIE, creando cantón, parroquia y sostenimiento si no existen |
| `fn_listar_instituciones()` | Instituciones ordenadas por AMIE |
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
