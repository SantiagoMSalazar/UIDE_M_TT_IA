# Plataforma de ruteo PAE · Grupo 7

Optimización de rutas de entrega del Programa de Alimentación Escolar en Imbabura.

## Estructura

```
source/
  BD/     scripts de creación de la base de datos y procedimientos almacenados
  docs/   documentación y diagramas (incluye DIRECTRICES.md)
  code/   proyecto: backend, frontend, osrm, docker-compose.yml
```

Antes de contribuir, lee [`source/docs/DIRECTRICES.md`](source/docs/DIRECTRICES.md).

## Entorno local con Docker

Requisito: Docker Desktop. Todos los comandos se ejecutan desde `source/code`:

```bash
cd source/code
docker compose up -d --build
```

| Servicio | Puerto | Qué hace |
|---|---|---|
| `basedatos` | 5432 | PostgreSQL 17 |
| `osrm-descarga` | — | Descarga el extracto de Ecuador de Geofabrik (~120 MB) y termina |
| `osrm-preparacion` | — | Preprocesa la red vial (`osrm-extract`, `osrm-partition`, `osrm-customize`) y termina |
| `osrm` | 5000 | Servidor de ruteo OSRM (algoritmo MLD, matrices de hasta 500 puntos) |
| `backend` | 8000 | API Django; aplica las migraciones al iniciar |
| `frontend` | 4200 | Angular (`ng serve`); reenvía `/api` al backend. http://localhost:4200 abre la planificación de rutas (`/rutas`); la salud está en `/salud` |

El primer arranque tarda varios minutos por la descarga y el preprocesamiento. Los siguientes reutilizan el volumen `datos_osrm`.
Para actualizar el mapa: `docker compose down` y `docker volume rm pae-ruteo_datos_osrm`.

Comprobar que todo responde:

```bash
curl http://localhost:8000/api/salud/
```

Responde `200` con `"estado": "disponible"` cuando PostgreSQL y OSRM funcionan, o `503` indicando el componente caído.

### Motor de ruteo (ACO)

Para probarlo a mano hay una colección de Postman con sus pruebas en `source/docs/postman/pae-ruteo.postman_collection.json`.

Importar las 229 escuelas PAE de Imbabura (se puede repetir; actualiza por AMIE):

```bash
docker compose exec backend python manage.py importar_instituciones /bd/datos/instituciones_educativas_imbabura.xlsx
```

En Git Bash, anteponer `MSYS_NO_PATHCONV=1` para que no convierta la ruta `/bd/...`.

Ejecutar ACO (síncrono, unos 30 s con los valores por defecto):

```bash
curl -X POST http://localhost:8000/api/ruteo/ejecuciones/ -H "Content-Type: application/json" -d '{"semilla": 0}'
```

Campos opcionales: `vehiculos` (3), `dias_habiles` (10), `max_escuelas_por_ruta` (12), `hormigas` (20, máx. 100), `iteraciones` (150, máx. 1000) y `semilla` (0). Guarda la ejecución en PostgreSQL y responde `201`, con la cabecera `Location: /api/ruteo/ejecuciones/<id>/` y un JSON con `id`, `factible`, `incumplimientos`, `distancia_total_km`, `duracion_s`, `parametros` y cada ruta con `numero`, `dia`, `vehiculo`, `distancia_km` y sus `paradas` (`amie`, `nombre`, `latitud`, `longitud`, `fin_servicio`); `400` si un parámetro es inválido, `409` si no hay escuelas importadas y `503` si OSRM no entrega la matriz. La matriz se guarda en PostgreSQL y se reutiliza.

Consultar una ejecución guardada (mismo JSON que devolvió el `POST`; `404` con `{"detalle": "no existe la ejecución <id>"}` si no existe):

```bash
curl http://localhost:8000/api/ruteo/ejecuciones/1/
```

Geometría por calles de cada ruta de una ejecución, para dibujarla en el mapa (servicio `route` de OSRM, depósito → escuelas en orden → depósito; no se guarda). Responde `200` con `[{"numero": 1, "coordenadas": [[lat, lon], ...]}, ...]` en el orden de `numero`, `404` con `{"detalle": "no existe la ejecución <id>"}` y `503` con `{"detalle": "<mensaje>"}` si OSRM falla:

```bash
curl http://localhost:8000/api/ruteo/ejecuciones/1/geometrias/
```

Comparar ACO con Clarke-Wright + 2-opt sobre la misma matriz (unos 30 s por semilla; no guarda ejecuciones). La comparación de la tesis usa 30 corridas (semillas 0 a 29, unos 15 minutos) y guarda el CSV en `source/code/backend/resultados/`, que está en `.gitignore`:

```bash
docker compose exec backend python manage.py comparar_algoritmos --corridas 30 --csv /app/resultados/comparacion.csv
```

Imprime, por algoritmo y semilla, la distancia (km), las rutas, los días, la factibilidad y los segundos; después, de ACO, la mejor, la media y la mediana con su brecha frente a Clarke-Wright, `(aco − cw) / cw × 100`, la peor, la desviación estándar muestral, el IQR (Q3 − Q1) y el tiempo medio, y la prueba de Wilcoxon de una muestra (ACO < Clarke-Wright, α = 0,05) con su estadístico, su p y la conclusión. Si todas las corridas igualan a Clarke-Wright, indica que la prueba no aplica.

Opciones: `--semillas 0 1 2` elige las semillas (por defecto 0 a 4); `--corridas N` corre las semillas 0 a N − 1 y no se combina con `--semillas`; `--csv <ruta>` escribe en UTF-8 una fila por corrida con `algoritmo,semilla,distancia_km,rutas,dias,factible,segundos` (sin `--csv` no escribe nada).

### Variables de entorno

`docker-compose.yml` trae valores por defecto **solo para desarrollo**. Para cambiarlos, crea un archivo `.env` en `source/code` (está en `.gitignore`):

| Variable | Valor por defecto |
|---|---|
| `POSTGRES_DB` / `POSTGRES_USER` | `pae_ruteo` |
| `POSTGRES_PASSWORD` | `pae_ruteo_local` |
| `DJANGO_DEBUG` | `true` |
| `DJANGO_SECRET_KEY` | clave de desarrollo; obligatoria si `DJANGO_DEBUG=false` |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,backend` |
| `OSRM_URL_EXTRACTO` | extracto de Ecuador en Geofabrik |
| `RUTEO_DEPOSITO_LATITUD` / `RUTEO_DEPOSITO_LONGITUD` | `0.3517` / `-78.1222` (bodega hipotética en Ibarra) |

## Pruebas del backend

Dentro de Docker, incluidas las de integración con PostgreSQL:

```bash
docker compose exec backend pytest
```

Sin Docker, solo las unitarias (requiere [uv](https://docs.astral.sh/uv/)):

```bash
cd source/code/backend
uv run pytest -m "not integracion"
```

## Pruebas del frontend

Dentro de Docker:

```bash
docker compose exec frontend npx ng test --watch=false
```

Sin Docker (requiere Node 24):

```bash
cd source/code/frontend
npm ci
npx ng test --watch=false
```

## Arquitectura del frontend

Arquitectura limpia con atomic design; cada componente tiene un `.html` y un `.ts`, y los estilos van en `src/styles.css`:

```
source/code/frontend/src/app/
  dominio/            modelos de la vista
  aplicacion/         puertos
  infraestructura/    adaptadores HTTP
  presentacion/       atomos/, moleculas/, organismos/, plantillas/, paginas/
```

## Arquitectura del backend

Hexagonal, organizada por módulo de negocio:

```
source/code/backend/
  configuracion/        configuración de Django
  monitoreo/
    dominio/            entidades puras, sin Django
    aplicacion/         casos de uso y puertos (interfaces)
    infraestructura/    adaptadores (PostgreSQL, OSRM) y raíz de composición
    presentacion/       API REST (Django REST Framework)
  pruebas/
```

Convenciones: código en español; cada función lleva un docstring breve; no se escriben comentarios dentro de las funciones.
