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
| `frontend` | 4200 | Angular (`ng serve`); reenvía `/api` al backend. Abre http://localhost:4200 |

El primer arranque tarda varios minutos por la descarga y el preprocesamiento. Los siguientes reutilizan el volumen `datos_osrm`.
Para actualizar el mapa: `docker compose down` y `docker volume rm pae-ruteo_datos_osrm`.

Comprobar que todo responde:

```bash
curl http://localhost:8000/api/salud/
```

Responde `200` con `"estado": "disponible"` cuando PostgreSQL y OSRM funcionan, o `503` indicando el componente caído.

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
  presentacion/       atomos/, moleculas/, paginas/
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
