# Esquema de la base de datos

Scripts en [`../BD/`](../BD/), aplicados por las migraciones `ruteo/migrations/0001_esquema_inicial.py` y `0002_ejecuciones.py` con `python manage.py migrate`.

```mermaid
erDiagram
    canton ||--o{ parroquia : "agrupa"
    parroquia ||--o{ institucion : "ubica"
    sostenimiento ||--o{ institucion : "financia"
    ejecucion_ruteo ||--o{ ruta_ejecucion : "planifica"
    ejecucion_ruteo ||--o{ incumplimiento_ejecucion : "reporta"
    ruta_ejecucion ||--|{ parada_ruta : "visita"
    institucion ||--o{ parada_ruta : "atendida en"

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
        text clave UK "SHA-256 del perfil y los puntos en orden"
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
```

`matriz_osrm` es el caché de la matriz `table` de OSRM; no se relaciona con `institucion` porque guarda cualquier conjunto ordenado de puntos (el depósito primero).

Cada `POST /api/ruteo/ejecuciones/` guarda una fila en `ejecucion_ruteo` con sus rutas, paradas (en orden de visita) e incumplimientos; borrar una ejecución borra sus hijos en cascada.

## Funciones de acceso a datos

| Función | Uso |
|---|---|
| `fn_registrar_institucion(amie, nombre, canton, parroquia, sostenimiento, latitud, longitud)` | Inserta o actualiza por AMIE, creando cantón, parroquia y sostenimiento si no existen |
| `fn_listar_instituciones()` | Instituciones ordenadas por AMIE |
| `fn_buscar_matriz_osrm(clave)` | Matrices guardadas bajo la clave |
| `fn_guardar_matriz_osrm(clave, perfil, puntos, distancias_m, tiempos_s)` | Guarda o reemplaza las matrices de una clave |
| `fn_guardar_ejecucion_ruteo(ejecucion jsonb)` | Guarda una ejecución completa (parámetros, rutas, paradas por AMIE e incumplimientos) y devuelve su id |
| `fn_obtener_ejecucion_ruteo(id)` | La ejecución completa en JSON, o NULL si no existe |
