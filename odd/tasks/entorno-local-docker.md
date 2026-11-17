# Entorno local con Docker para la plataforma de ruteo PAE

Rama `feat/entorno-local-docker`. Levanta en local, con Docker Compose, PostgreSQL, OSRM (Ecuador), el backend Django hexagonal y el frontend Angular.
El despliegue en AWS (Lightsail 4 GB, ~USD 26/mes) se decide después; este documento solo cubre el entorno local.

## Specs

- S1: "todo un backend con DJango, aquí va a vivir el motor, este backend va a ser limpio y publicado luego en AWS"
- S2: "la base de datos va a ser en postgresql" — DynamoDB descartada (ver Log L3).
- S3: "quiero que usemos OSRM para obtener las distancias" — OSRM propio en Docker con el extracto de Ecuador de Geofabrik.
- S4: "Toda la programación quiero que sea en español, con una arquitectura hexagonal"
- S5: "quiero que encima de cada función documentes el funcionamiento en breves palabras, tienes prohibido colocar comentario entre las funciones"
- S6: "finalmente un frontend en angular"
- S7: "Prepara entonces el entorno local, después vemos como desplegamos, de momento levanta todo usando docker"
- S8: "para el front quiero que tengas una hora html, una ts y las specs cuando se necesite, igual quiero que sea una arquitectura limpia con atomic design" y "recuerda que menos código es mejor, más limpio y más claro de analizar" (ver source/docs/DIRECTRICES.md, sección Frontend).

## Tasks

| ID | Specs | Tarea | Ruta | Estado | Commit |
|---|---|---|---|---|---|
| T1 | S1, S2, S4, S5 | Backend Django hexagonal: estructura, configuración por entorno, caso de uso de salud (base de datos y OSRM), pruebas | Inline | [x] | `1407a76` |
| T2 | S2, S3, S7 | Docker Compose: PostgreSQL, preparación y servicio de OSRM, backend; valores por defecto de desarrollo (sin `.env`, ver L8); README | Inline | [x] | `ddaab2f` |
| T3 | S6, S7, S8 | Frontend Angular en Docker con proxy a `/api` y pantalla que consume la salud | gentle-ai-worker (context backstop) | [x] | `0c720f0`, `97d36e5`, `7b581cd` |
| T4 | S7 | Levantar todo con `docker compose up` y verificar de punta a punta | Inline | [x] sin frontend (L11) | `ddaab2f` |

## Log

- L1 (usuario): "vamos a empezar a implementar la aplicación, para ello quiero que usemos OSRM para obtener las distancias, que realices una investigación de algun servicio Web o de dónde podamos obtener el estado de las vías, lo más cercano al tiempo real, una vez que generemos eso quiero que vayamos implementando el core, primero, todo un backend con DJango, aquí va a vivir el motor, este backend va a ser limpio y publicado luego en AWS, proyecta eso, la base de datos va a ser en postgresql, evaluemos si necesitamos una base de datos no relacional, poríamos ocupar DynamoDB, finalmente un frontend en angular. Toda la programación quiero que sea en español, con una arquitectura hexagonal, quiero que encima de cada función documentes el funcionamiento en breves palabras, tienes prohibido colocar comentario entre las funciones, como vamos a aplicar los principios SOLID no vamos a tener problema con ello."
- L2: Estado de vías: se reutiliza la investigación de `entregables/analisis_restricciones/analisis_restricciones_y_apis.ipynb` §10. Verificado el 2026-11-16 el endpoint JSON de ECU 911 `https://ecu911.gob.ec/Services/WSVias/ViasWeb.php?estado=A&limit=1000&start=0`: 507 vías, 16 en Imbabura, todas HABILITADA. Sin documentación ni coordenadas.
- L3: DynamoDB descartada: datos relacionales; la matriz 230×230 (~400 KB) roza el límite de 400 KB por ítem; PostgreSQL JSONB/bytea la cubre.
- L4 (usuario): "Vamos a usar docker" / "Calcula el valor mínimo, para tener un buen producto por prototipo, sin escalabilidad" → Lightsail 4 GB, ~USD 26/mes (precio verificado 0,03225 USD/h).
- L5 (usuario): "Prepara entonces el entorno local, después vemos como desplegamos, de momento levanta todo usando docker"
- L6: Docker Desktop 29.7.2 ya instalado en `C:\Users\santi\AppData\Local\Programs\DockerDesktop` (no estaba en el PATH de esta shell). `registry.npmjs.org` no responde desde esta red, tampoco desde contenedores; `registry.npmmirror.com` sí. Bloquea T3.
- L7: Interpretación de S5 en Python: docstring de una línea como primera línea de cada función; sin comentarios `#` dentro de los cuerpos. En TypeScript: bloque `/** */` encima de cada función.
- L8: La política de seguridad del agente bloquea crear o leer archivos `.env*`. Decisión: `docker-compose.yml` usa `${VAR:-valor}` con valores solo para desarrollo; quien quiera cambiarlos crea su propio `.env` (ignorado por Git).
- L9: La imagen `ghcr.io/project-osrm/osrm-backend:v26.11.0` no existe; se usa `v26.11.0-debian`.
- L11: T4 verificado el 2026-11-16: `docker compose up -d --build` levanta los 5 servicios (descarga 120 MB y preprocesamiento con pico de 706 MB de RAM). `GET /api/salud/` → 200 con PostgreSQL 17.12 y OSRM; con OSRM detenido → 503 que lo identifica; al reiniciarlo vuelve a 200. La matriz `table` real Ibarra–Atuntaqui–Otavalo devuelve `Ok`. `docker compose exec backend pytest` → 13 passed (incluye la integración con PostgreSQL).
- L12: Revisión nativa (RDD) del rango `4f1ab30..ddaab2f`, linaje `review-87212a1abb8517cc`: bloqueada por configuración, falta asignar un modelo a `review-risk` en el ruteo de agentes. Pronóstico: 3 ejecuciones de modelo (review-risk, review-resilience, review-reliability), transporte pi_host_relay.
- L10: T1 GREEN: `uv run pytest -m "not integracion"` → 12 passed; `manage.py check` sin problemas. RED observado antes (módulos inexistentes).
- L13 (usuario): "Crea una carpeta source, en esa carpeta quiero tener una carpeta BD para los scripts de creación de la base y los SPs, docs,para documentación, diagramas etc y code para el proeycto en geeral de backed, frontend, etc". Movidos backend/, osrm/ y docker-compose.yml a source/code/, DIRECTRICES.md a source/docs/; creado source/BD/. Verificado: salud 200, 13 pruebas en Docker, 12 sin Docker, OSRM reutiliza el volumen.
- L14 (usuario): "aprobado" — excepción al límite de 400 líneas para `763faf0` en `main` (borra routing_engine/, 3.259 líneas).
- L15 (usuario): "a" — excepción al límite de 400 líneas aprobada para `1407a76` (559 líneas sin uv.lock).
- L16 (usuario): "b" — el frontend se agrega en esta misma rama antes del merge. registry.npmjs.org vuelve a responder (200 desde Windows y Docker).
- L17: T3 hecho por gentle-ai-worker; el padre borró app.css, el README y .vscode generados por la CLI. Angular 22.2.7, Vitest: 8 pruebas pasan (adaptador 200/503/red/503 sin reporte; página: consultando, disponible, 503 como reporte, error). ng build OK. Docker: http://localhost:4200 → 200; /api/salud/ por el proxy → 200 con el JSON del backend; backend 13 pruebas. Commits de 290, 313 y 50 líneas (sin package-lock). Nombres en inglés que se conservan por ser de Angular: app.ts/App, app.config.ts, app.routes.ts, prefijo app-.
