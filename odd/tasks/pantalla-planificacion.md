# Pantalla de planificación de rutas (frontend)

Rama `feat/pantalla-planificacion`. Primera pantalla del motor en Angular para hacer pruebas con usuarios: configurar y ejecutar ACO, y ver las rutas sobre un mapa siguiendo las calles.
Fuera de este corte: GWO y OR-Tools ("después nos preocupamos de implementar GWO solo si se puede y or tools"), login y perfiles, descargas de cronograma y despliegue.

## Specs

- S1: "Hagamos la pantalla en el frontend y para ir haciendo pruebas con el usuario".
- S2: Rutas en el mapa "Siguiendo las calles": Leaflet + teselas de OpenStreetMap; la geometría de cada ruta (depósito → escuelas en orden → depósito) sale del servicio `route` del OSRM local.
- S3: Contrato nuevo del backend: `GET /api/ruteo/ejecuciones/<id>/geometrias/` → `200` con `[{"numero": 1, "coordenadas": [[lat, lon], ...]}, ...]`, una entrada por ruta y en el orden de `numero`; `404` `{"detalle": "no existe la ejecución <id>"}`; `503` `{"detalle": "<mensaje>"}` si OSRM falla. Sin guardar en base de datos.
- S4: Pantalla `/rutas` (y `/rutas/:id` para abrir una ejecución guardada con `GET /api/ruteo/ejecuciones/<id>/`):
  - Formulario con los parámetros del `POST` (vehículos, días hábiles, máximo de escuelas por ruta, hormigas, iteraciones, semilla) y botón Ejecutar; mientras corre (~30 s) muestra que está calculando y bloquea un segundo envío; al terminar navega a `/rutas/<id>`.
  - Resumen: distancia total (km), rutas, días usados, factible o la lista de incumplimientos, tiempo de cálculo.
  - Mapa: depósito y escuelas como marcadores; cada ruta dibujada con su geometría y un color por vehículo; filtro por día (todos o uno).
  - Panel con las rutas del filtro (día, vehículo, km, número de escuelas); al elegir una ruta se resalta en el mapa y se listan sus paradas en orden (AMIE, nombre, fin de servicio).
  - Errores del backend (400 por campo, 409, 503, 404) visibles en español.
- S5: Estilo visual del diseño previo de `mockup.pen` (tokens `gm-`, pantallas P1–P3 y B4, estilo Google Maps): mapa a pantalla completa con panel flotante.
- S6: Directrices del frontend (`source/docs/DIRECTRICES.md`): arquitectura limpia con atomic design, cada componente con `.html` y `.ts` (`.spec.ts` cuando haga falta), estilos globales, todo en español, `/** */` encima de cada función sin comentarios dentro, menos código es mejor. Backend: hexagonal y docstring de una línea.

## Tasks

| ID | Specs | Tarea | Ruta | Estado | Commit |
|---|---|---|---|---|---|
| T1 | S2, S3, S6 | Backend: puerto y adaptador OSRM `route`, caso de uso y endpoint de geometrías, pruebas | Writer A (paralelo con T2) | [x] | `87280f6` |
| T2 | S1, S2, S4, S5, S6 | Frontend: Leaflet, dominio, puertos, adaptadores HTTP, página `/rutas` con átomos/moléculas/organismos, pruebas Vitest | Writer B (paralelo con T1) | [x] | `9866164`, `46b9001`, `5197a27`, `7cac715`, `f0ae629` |
| T3 | S1–S5 | Prueba de punta a punta en Docker con las 229 escuelas y capturas | Inline | [x] | `f0ae629` (arreglo de CSS) |

## Log

- L1 (usuario): "Hagamos la pantalla en el frontend y para ir haciendo pruebas con el usuario, después nos preocupamos de implementar GWO solo si se puede y or tools"
- L2 (usuario): eligió "Siguiendo las calles (recomendado)" para las rutas en el mapa.
- L3: Riesgo ítem 5: dependencia nueva `leaflet` en el frontend; se pide verificación independiente al cerrar.
- L4: T1 por writer A. RED por import; GREEN 84 sin Docker y 94 en el contenedor (9 nuevas). Real: `GET /api/ruteo/ejecuciones/1/geometrias/` → 200, 21 rutas, entre 201 y 14.131 puntos por ruta, ~1,1 s; 404 exacto. Una llamada a OSRM por ruta, sin guardar. El 503 con OSRM caído solo se probó con dobles. Agregado al README y a Postman.
- L5: T2 por writer B. Leaflet 1.9.4 (+ `@types/leaflet`), instalado desde npmmirror con URLs del lock reescritas a npmjs (hashes iguales). `/` redirige a `/rutas`; la salud pasó a `/salud`. Formularios con signal forms de Angular 22. Marcadores con `divIcon` CSS; depósito en la primera coordenada de las geometrías; si fallan las geometrías dibuja tramos rectos. Tokens `gm-` y marcos P1 y B3 de `mockup.pen` (B4 es "Usuarios y roles"). RED por compilación (módulos inexistentes) y luego selectores; GREEN 30 pruebas Vitest; build 492 kB (presupuesto 500 kB). El contenedor `frontend` del compose quedó detenido porque `npm ci` falló contra npmjs; sirve `pae-ruteo-frontend-espejo` (mismo puerto 4200, npmmirror). No hecho: precargar el formulario con los parámetros de una ejecución abierta por id.
- L6: T3: capturas con Chrome headless de `/rutas` y `/rutas/1`: mapa, rutas por las calles con color por vehículo, depósito, números de parada, resumen, filtro y panel. Defectos encontrados y corregidos en `styles.css`: campos y botón desbordaban el panel (`minmax(0, 1fr)`, `width: 100%`, `box-sizing`) y los chips partían "Día 1" (`white-space: nowrap`); captura repetida correcta. README actualizado (`/rutas`, `/salud`, organismos y plantillas). El flujo de Ejecutar desde la interfaz queda cubierto por Vitest y por el `POST` real del backend, no por un clic en navegador.
- L7: Commits: backend `87280f6`; frontend `9866164` (Leaflet), `46b9001` (modelo, puerto y adaptador), `5197a27` (componentes), `7cac715` (página, rutas, README y este documento; 415 líneas por incluir docs), `f0ae629` (estilos). Riesgo ítem 5 (Leaflet): assess con escalamiento pidió verificador independiente; gentle-ai-verify aprobó S1–S6 y el ítem 5 sin bloqueos (lock consistente y solo con paquetes nuevos, 30 pruebas Vitest, build 492 kB, 84/94 pruebas backend, geometrías reales 200 y 404 exacto, capturas coinciden con la API). Sin verificar: que npmjs responda hoy. Observaciones no bloqueantes: (1) `pagina-rutas.ts` no cancela la carga anterior al cambiar rápido de id ni la ejecución al salir de la página; (2) el respaldo en tramos rectos omite el depósito; (3) `/rutas/abc` muestra "Error inesperado del servidor (404)"; (4) "3.752,7 km" parte "km" en dos líneas; (5) el formulario no precarga los parámetros de la ejecución abierta.
