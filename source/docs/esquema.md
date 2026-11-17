# Esquema de la base de datos

Scripts en [`../BD/`](../BD/), aplicados por la migración `ruteo/migrations/0001_esquema_inicial.py` con `python manage.py migrate`.

```mermaid
erDiagram
    canton ||--o{ parroquia : "agrupa"
    parroquia ||--o{ institucion : "ubica"
    sostenimiento ||--o{ institucion : "financia"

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
```

`matriz_osrm` es el caché de la matriz `table` de OSRM; no se relaciona con `institucion` porque guarda cualquier conjunto ordenado de puntos (el depósito primero).

## Funciones de acceso a datos

| Función | Uso |
|---|---|
| `fn_registrar_institucion(amie, nombre, canton, parroquia, sostenimiento, latitud, longitud)` | Inserta o actualiza por AMIE, creando cantón, parroquia y sostenimiento si no existen |
| `fn_listar_instituciones()` | Instituciones ordenadas por AMIE |
| `fn_buscar_matriz_osrm(clave)` | Matrices guardadas bajo la clave |
| `fn_guardar_matriz_osrm(clave, perfil, puntos, distancias_m, tiempos_s)` | Guarda o reemplaza las matrices de una clave |
