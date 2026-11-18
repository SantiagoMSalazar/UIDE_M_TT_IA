# Estado de vías del ECU 911 como restricción de ruteo

Rama `feat/estado-vias-ecu911`. El estado oficial de los corredores viales de Imbabura que publica el ECU 911 cambia las velocidades de sus tramos en el OSRM local: las rutas rodean los cierres y la matriz se recalcula antes de ejecutar.
Fuera de este corte: posponer automáticamente escuelas sin acceso, tráfico en tiempo real, otras provincias y Waze for Cities.

## Specs

- S1: "Vamos por el estado del 911, recuerda que es una restricción para elegir la mejor rut[a]".
- S2: "Bloquear tramos en OSRM (recomendado)": cada corredor de Imbabura se traza una vez con puntos de paso; `CERRADA` → velocidad 0 en sus tramos (OSRM los rodea); `PARCIALMENTE HABILITADA` y `HABILITADA CON RESTRICCIÓN VEHICULAR` → velocidad reducida configurable; `HABILITADA` → sin cambio. Se aplica con `osrm-customize --segment-speed-file` (el OSRM ya usa MLD) y se recalcula la matriz.
- S3: Fuente: `GET https://ecu911.gob.ec/Services/WSVias/ViasWeb.php?estado=A&limit=1000&start=0` (JSON sin documentar: `data[]` con `id`, `descripcion`, `Provincia`, `EstadoActual.nombre`, `observaciones`, `modified`). Se usa solo `EstadoActual.nombre`; `observaciones` es texto libre y a veces contradice al estado (L3). Cada consulta se guarda (fecha, respuesta resumida por corredor) para trazabilidad; si el servicio falla se usa la última consulta guardada y se informa su antigüedad.
- S4: Estado manual para pruebas y demostraciones: un administrador puede forzar el estado de un corredor (hoy los 16 de Imbabura están `HABILITADA`); el forzado se distingue del oficial y se puede quitar.
- S5: Cada ejecución guarda qué estado de vías usó (consulta y forzados); la caché de matrices distingue matrices con distintas velocidades.
- S6: Si un cierre deja escuelas sin ningún acceso, la ejecución no se cae: responde `409` con las escuelas sin acceso (AMIE y nombre) y los corredores cerrados vigentes (decisión L4).
- S7: API: `GET /api/ruteo/vias/` con cada corredor de Imbabura (id ECU 911, descripción, estado oficial, estado forzado, estado efectivo, observaciones, fecha de la consulta) y la operación de forzar/quitar estado; el frontend muestra los corredores en el mapa coloreados por estado efectivo y un panel con su estado.
- S8: Estilo del proyecto (DIRECTRICES): hexagonal, español, docstring/`/** */` encima de cada función sin comentarios dentro, 3FN con funciones almacenadas, atomic design, menos código es mejor.

## Tasks

| ID | Specs | Tarea | Ruta | Estado | Commit |
|---|---|---|---|---|---|
| T1 | S2, S3, S4, S7, S8 | Backend de datos: catálogo de los 16 corredores con puntos de paso (derivados de las parroquias de las escuelas) y sus tramos OSRM (`annotations=nodes`), consulta ECU 911 con historial, estado forzado, generación del archivo de velocidades, `GET /api/ruteo/vias/` y forzado | Worker | [x] | `c988bc5`, `1ed6c53`, `ce080dc`, `01f7a9a`, `e7dc17d`, docs (L7) |
| T2 | S2, S5, S6, S8 | Aplicar velocidades en OSRM: volumen compartido backend↔osrm, script que recustomiza y reinicia `osrm-routed` cuando cambia el archivo, espera de disponibilidad, clave de caché con versión de velocidades, ejecución que registra el estado usado y `409` por escuelas sin acceso | Worker tras T1 | [ ] | |
| T3 | S7, S8 | Frontend: capa de corredores por estado en el mapa y panel de estado de vías con forzado | Worker tras T1 | [ ] | |
| T4 | S1–S7 | Punta a punta: forzar el cierre de un corredor real, ejecutar y comprobar que las rutas lo rodean; capturas | Inline | [ ] | |

## Log

- L1 (usuario): "Vamos por el estado del 911, recuerda que es una restricción para elegir la mejor rut"
- L2 (usuario): eligió "Bloquear tramos en OSRM (recomendado)".
- L3: Consulta en vivo (2026-11-17): 498 vías; estados `HABILITADA` 452, `PARCIALMENTE HABILITADA` 40, `HABILITADA CON RESTRICCIÓN VEHICULAR` 3, `CERRADA` 3. Imbabura: 16 corredores, todos `HABILITADA`; sin coordenadas; algunas `observaciones` dicen "CERRADA POR MANIFESTACIONES" con estado `HABILITADA`. OSRM corre con `--algorithm mld` (preparar.sh hace extract/partition/customize).
- L4: Decisión del padre por la opción elegida: si un cierre aísla escuelas, `409` con la lista en vez de caerse; posponerlas queda como opción futura.
- L6 (usuario): sobre la confianza TLS en ecu911.gob.ec (el servidor omite el intermedio de Sectigo y Python rechaza la conexión), eligió "A) Incluir el intermedio público de Sectigo (recomendado)". El padre bajó el intermedio desde la URL del emisor (`http://crt.sectigo.com/SectigoPublicServerAuthenticationCADVR36.crt`, SHA-256 DER `8c54c334…e22e0`), comprobó que verifica `*.ecu911.gob.ec` y que sin él falla, y lo guardó en `ruteo/infraestructura/ecu911_sectigo_dv_r36.crt`; `contexto_tls_ecu911()` = certifi + intermedio, verificación y nombre de host activos. RED de la prueba nueva; GREEN.
- L7: T1 por worker y cierre del padre. 16 corredores trazados (21.466 pares de nodos); puntos manuales y lugares omitidos (Rumipamba, Chalguayaco, La Merced; Selva Alegre sin conexión vial en OSM) anotados en `corredores_imbabura.json` para revisión del usuario. Riesgo conocido: los corredores empiezan y terminan en centros urbanos, así que cerrar uno también cierra algunas calles de Ibarra, Otavalo, Cotacachi o Atuntaqui. `GET /api/ruteo/vias/` en vivo: 200, `actualizado: true`, 16 corredores `HABILITADA`; PUT/DELETE de forzado 200/400/404. 131 pruebas sin Docker y 145 en el contenedor. El padre separó `prueba_vias.py` en dominio, casos de uso y vistas para cortar commits ≤ 400 líneas: 392, 163, 292, 285, 297.
- L5: Riesgos: ítem 5 (cambia docker-compose y el servicio OSRM) e ítem 4 (recustomizar mientras se consulta OSRM); verificación independiente al cerrar.
