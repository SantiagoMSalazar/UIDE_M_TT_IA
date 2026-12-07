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
| `basedatos` | 9001 | PostgreSQL 17 |
| `osrm-descarga` | — | Descarga el extracto de Ecuador de Geofabrik (~120 MB) y termina |
| `osrm-preparacion` | — | Preprocesa la red vial (`osrm-extract`, `osrm-partition`, `osrm-customize`) y termina |
| `osrm` | 9002 | Servidor de ruteo OSRM (algoritmo MLD, matrices de hasta 500 puntos); `servir.sh` recustomiza la red cuando el backend pide otras velocidades de vías |
| `backend` | 9003 | API Django; aplica las migraciones al iniciar |
| `frontend` | 9004 | Angular (`ng serve`); reenvía `/api` al backend. http://localhost:9004 pide iniciar sesión en `/ingresar` (ver [Uso del frontend](#uso-del-frontend)); la salud está en `/salud` |

El primer arranque tarda varios minutos por la descarga y el preprocesamiento. Los siguientes reutilizan el volumen `datos_osrm`.
Para actualizar el mapa: `docker compose down` y `docker volume rm pae-ruteo_datos_osrm`. El volumen `velocidades_osrm` guarda las velocidades por tramo que el backend pide a OSRM.

### Uso del frontend

1. Crea los primeros usuarios con `crear_usuario` (ver [Cuentas y sesión](#cuentas-y-sesión)); no hay registro desde la web.
2. Abre http://localhost:9004: sin sesión, toda página salvo `/salud` lleva a `/ingresar` (correo institucional o RUC y contraseña; "Mantener la sesión iniciada" la conserva 14 días).
3. Un proveedor sin bodegas entra a `/bodegas`: arrastra el pin rojo (o haz clic en el mapa) hasta tu bodega dentro de Imbabura y a menos de 500 m de una vía, pon nombre y hora de salida y confirma. Después `/bodegas` ("Mis bodegas" en el menú del avatar) permite agregar, editar, eliminar y marcar la principal.
4. En `/rutas` el proveedor elige la bodega de salida (la principal por defecto) y ejecuta; el formulario muestra "Ciclo de N días hábiles" con los días de la configuración vigente y no pide días ni parámetros de ACO. El especialista TI no ejecuta, pero abre cualquier ejecución en `/rutas/<id>`. El detalle de cada ruta y su tooltip en el mapa dicen "Sale HH:MM", la hora en que sale de la bodega (no aparece en las ejecuciones anteriores al horario de visita). El resumen lista las escuelas pospuestas por vías cerradas, y el panel de vías agrupa los corredores por provincia (Imbabura primero) con el conteo de habilitadas, parciales y cerradas.
5. Flujo diario del proveedor (ver [Entregas y ciclo](#entregas-y-ciclo)): tras el recorrido, abre la ejecución en `/rutas`, elige la ruta y escribe en cada parada los "Kits entregados" con **Guardar**. La siguiente ejecución planifica solo lo que falta a cada escuela. Cuando todas están completas, **Iniciar nuevo ciclo** (con confirmación) vuelve a poner la demanda completa.
6. En `/flota` el panel "Capacidad del ciclo" compara la capacidad diaria de la flota disponible con la demanda y avisa si los días mínimos superan los días hábiles vigentes.
7. En `/comparacion` (B1), "Configuración vigente" deja al especialista TI guardar juntos los días hábiles, el inicio y el fin del horario de visita, la "Velocidad segura (km/h)" y el "Margen para contratiempos (%)". Si el backend los rechaza, cada error aparece junto a su campo; la velocidad o el margen vacíos se envían como `null` y el backend los rechaza, así que nunca se guardan como 0.

Comprobar que todo responde:

```bash
curl http://localhost:9003/api/salud/
```

Responde `200` con `"estado": "disponible"` cuando PostgreSQL y OSRM funcionan, o `503` indicando el componente caído. Es el único endpoint público.

### Cuentas y sesión

La API usa la sesión de Django: cookie `sessionid` (HttpOnly) y protección CSRF con la cookie `csrftoken` y la cabecera `X-CSRFToken`. Hay dos perfiles, `proveedor` y `especialista_ti` (grupos de Django). Todo `/api/ruteo/` exige sesión: sin ella responde `401` con `{"detalle": "Inicia sesión para continuar."}`, y un perfil sin acceso a la sección, `403` con `{"detalle": "Tu perfil no tiene acceso a esta sección."}`.

Crear un usuario (`identificador` es el correo institucional o el RUC; la contraseña se pide dos veces sin eco, o se lee de `CREAR_USUARIO_CONTRASENA`, y debe pasar los validadores de Django; un identificador repetido termina con error sin crear nada):

```bash
docker compose exec backend python manage.py crear_usuario 1790012345001 --nombre "Alimentos del Norte" --rol proveedor
docker compose exec backend python manage.py crear_usuario ti@educacion.gob.ec --nombre "Ana Pérez" --rol especialista_ti
```

`/api/cuentas/sesion/`:

- `GET` → `200` con `{"identificador", "nombre", "rol"}` o `401`; siempre deja la cookie `csrftoken`.
- `POST` con `{"identificador", "contrasena", "recordar"}` → `200` con el usuario. `recordar` (opcional, `false` por defecto) mantiene la sesión 14 días; sin él vence al cerrar el navegador. Credenciales inválidas o usuario inactivo → `400` con `{"detalle": "Correo, RUC o contraseña incorrectos."}`; campos faltantes → `400` por campo; sin CSRF → `403`; más de 10 intentos por minuto desde la misma IP → `429` (la IP es la del socket; `X-Forwarded-For` solo cuenta con `DJANGO_NUM_PROXIES`).
- `DELETE` → `204` y la sesión deja de valer.

Con curl, guardando las cookies en `cookies.txt` (el token CSRF cambia al iniciar sesión, por eso se vuelve a leer):

```bash
curl -c cookies.txt http://localhost:9003/api/cuentas/sesion/
csrf() { awk '$6 == "csrftoken" {print $7}' cookies.txt; }
curl -b cookies.txt -c cookies.txt -X POST http://localhost:9003/api/cuentas/sesion/ -H "Content-Type: application/json" -H "X-CSRFToken: $(csrf)" -d '{"identificador": "1790012345001", "contrasena": "...", "recordar": true}'
curl -b cookies.txt http://localhost:9003/api/ruteo/vias/
curl -b cookies.txt -c cookies.txt -X DELETE http://localhost:9003/api/cuentas/sesion/ -H "X-CSRFToken: $(csrf)"
```

Los ejemplos de `/api/ruteo/` de las secciones siguientes necesitan esa sesión: agrega `-b cookies.txt` y, en `POST`, `PUT` y `DELETE`, `-H "X-CSRFToken: $(csrf)"`. Con `DJANGO_DEBUG=false` las cookies son `Secure` y solo viajan por HTTPS.

### Bodegas del proveedor

Cada proveedor registra una o varias bodegas, de donde salen sus ejecuciones. Solo el perfil `proveedor` usa `/api/ruteo/bodegas/` (otro perfil → `403`) y siempre sobre sus propias bodegas: una ajena o inexistente responde `404` con `{"detalle": "No existe la bodega <id>."}`. Cada bodega es `{"id", "nombre", "latitud", "longitud", "hora_salida", "principal"}`: nombre de 1 a 80 caracteres y único por proveedor (si no, `400` con `{"nombre": ["Ya tienes una bodega con ese nombre."]}`), hora de salida `HH:MM` con dos dígitos (`06:00`, no `6:00`) y anterior a las 16:00 (si no, `400` con `{"hora_salida": ["La hora de salida debe ser anterior a las 16:00."]}`) y exactamente una principal por proveedor con bodegas: la primera lo es y, si se borra la principal, pasa a serlo la más antigua que quede.

Al crear o mover una bodega se valida su ubicación: fuera de Imbabura responde `400` con `{"detalle": "La bodega debe estar dentro de Imbabura."}` y a más de 500 m de la red vial (servicio `nearest` de OSRM), `400` con `{"detalle": "El punto está a más de 500 m de una vía. Acércalo a una calle."}`; si OSRM no responde, `503`. "Dentro de Imbabura" es un rectángulo envolvente de la provincia (latitud 0,05 a 0,95; longitud −79,30 a −77,75, que cubre las 229 escuelas PAE, de González Suárez a Lita y de García Moreno a Pimampiro, con margen); como rectángulo incluye bordes de Carchi, Esmeraldas, Pichincha y Sucumbíos.

```bash
curl -b cookies.txt http://localhost:9003/api/ruteo/bodegas/
curl -b cookies.txt "http://localhost:9003/api/ruteo/bodegas/verificacion/?latitud=0.3517&longitud=-78.1222"
curl -b cookies.txt -X POST http://localhost:9003/api/ruteo/bodegas/ -H "Content-Type: application/json" -H "X-CSRFToken: $(csrf)" -d '{"nombre": "Bodega Ibarra", "latitud": 0.3517, "longitud": -78.1222, "hora_salida": "06:30"}'
curl -b cookies.txt -X PUT http://localhost:9003/api/ruteo/bodegas/1/ -H "Content-Type: application/json" -H "X-CSRFToken: $(csrf)" -d '{"nombre": "Matriz", "latitud": 0.3517, "longitud": -78.1222, "hora_salida": "06:00"}'
curl -b cookies.txt -X POST http://localhost:9003/api/ruteo/bodegas/1/principal/ -H "X-CSRFToken: $(csrf)"
curl -b cookies.txt -X DELETE http://localhost:9003/api/ruteo/bodegas/1/ -H "X-CSRFToken: $(csrf)"
```

`GET` lista las bodegas (`200`), `POST` crea (`201` con la bodega), `PUT` cambia todos los campos (`200` con la bodega; sin mover el punto no vuelve a consultar OSRM), `POST .../principal/` la marca como principal (`200` con la bodega) y `DELETE` la borra (`204`). La verificación en vivo responde `200` con `{"dentro_imbabura": true, "distancia_red_m": 19.9, "conectada": true}` (`conectada`: a 500 m o menos de una vía) o `400` por campo si faltan las coordenadas.

### Flota del proveedor

Cada proveedor registra sus vehículos; la flota puede ser mixta, con la capacidad en kits de cada vehículo. Solo el perfil `proveedor` usa `/api/ruteo/vehiculos/` (otro perfil → `403`, sin sesión → `401`) y siempre sobre sus propios vehículos: uno ajeno o inexistente responde `404` con `{"detalle": "No existe el vehículo <id>."}`. Cada vehículo es `{"id", "nombre", "tipo", "placa", "conductor", "capacidad_kits", "disponible"}`:

- `nombre`: 1 a 40 caracteres, único por proveedor (si no, `{"nombre": ["El nombre debe tener entre 1 y 40 caracteres."]}` o `{"nombre": ["Ya tienes un vehículo con ese nombre."]}`).
- `tipo`: `Camión`, `Furgón` o `Camioneta` (si no, `{"tipo": ["El tipo debe ser Camión, Furgón o Camioneta."]}`).
- `placa`: `ABC-1234` o `ABC-123`, guardada en mayúsculas (`ibx-123` → `IBX-123`) y única por proveedor sin importar mayúsculas (si no, `{"placa": ["La placa debe tener el formato ABC-1234 o ABC-123."]}` o `{"placa": ["Ya tienes un vehículo con esa placa."]}`). Otro proveedor puede repetir nombre y placa.
- `conductor`: 1 a 80 caracteres (si no, `{"conductor": ["El conductor debe tener entre 1 y 80 caracteres."]}`).
- `capacidad_kits`: entero de 500 a 50000 (si no, `{"capacidad_kits": ["La capacidad debe estar entre 500 y 50000 kits."]}`).
- `disponible`: booleano, `true` si no llega.

Los errores son `400` por campo, todos a la vez; un campo que falta o con un tipo que no corresponde responde `400` con el mensaje de DRF. Los cambios del mismo proveedor esperan su turno (cerrojo por proveedor), así que dos altas simultáneas con la misma placa dan `201` y `400`, nunca `500`.

```bash
curl -b cookies.txt http://localhost:9003/api/ruteo/vehiculos/
curl -b cookies.txt -X POST http://localhost:9003/api/ruteo/vehiculos/ -H "Content-Type: application/json" -H "X-CSRFToken: $(csrf)" -d '{"nombre": "Camión 1", "tipo": "Camión", "placa": "IBA-1234", "conductor": "Juan Pérez", "capacidad_kits": 15000}'
curl -b cookies.txt -X PUT http://localhost:9003/api/ruteo/vehiculos/1/ -H "Content-Type: application/json" -H "X-CSRFToken: $(csrf)" -d '{"nombre": "Camión 1", "tipo": "Camión", "placa": "IBA-1234", "conductor": "Ana Torres", "capacidad_kits": 9000, "disponible": false}'
curl -b cookies.txt -X DELETE http://localhost:9003/api/ruteo/vehiculos/1/ -H "X-CSRFToken: $(csrf)"
```

`GET` lista los vehículos ordenados por id (`200`), `POST` crea (`201` con el vehículo), `PUT` cambia todos los campos (`200` con el vehículo) y `DELETE` lo borra (`204`).

Demanda del ciclo, para comparar la capacidad diaria de la flota con lo pedido (la leen el `proveedor` y el `especialista_ti`; sin sesión → `401`). Responde `200` con las instituciones PAE registradas y la suma de sus estudiantes en kits, por ejemplo `{"instituciones": 229, "kits": 99933}`:

```bash
curl -b cookies.txt http://localhost:9003/api/ruteo/demanda/
```

### Configuración vigente

Los días hábiles del ciclo, el horario de visita a las escuelas, la velocidad segura con su margen para contratiempos y los parámetros de ACO son los mismos para todos los proveedores y los fija el especialista TI. Sin nada guardado rigen 15 días hábiles, el horario de 07:30 a 16:00, 60 km/h con 15 % de margen y los `ParametrosAco` del dominio con semilla 0. La leen el `proveedor` y el `especialista_ti` (sin sesión → `401`):

```bash
curl -b cookies.txt http://localhost:9003/api/ruteo/configuracion/
```

Responde `200` con `{"dias_habiles": 15, "hora_inicio_visita": "07:30", "hora_fin_visita": "16:00", "velocidad_segura_kmh": 60, "margen_contratiempos_pct": 15, "aco": {"hormigas": 20, "iteraciones": 150, "alfa": 1.0, "beta": 4.0, "rho": 0.05, "p_mejor": 0.05, "semilla": 0}, "comparacion": null}`; `comparacion` es el id de la comparación de la que se publicaron los parámetros de ACO (`null` si no se publicó ninguna).

Solo el `especialista_ti` cambia los días hábiles, el horario de visita, la velocidad segura y el margen (otro perfil → `403`). El cuerpo lleva cualquier combinación de `dias_habiles`, `hora_inicio_visita`, `hora_fin_visita`, `velocidad_segura_kmh` y `margen_contratiempos_pct`, con al menos uno; los que faltan conservan su valor y el resto del cuerpo se ignora. Cada visita a una escuela empieza a la hora de inicio o después y termina a la de fin o antes; si un vehículo llegaría antes del inicio, sale más tarde de la bodega (`source/docs/decisiones.md`, D4). Cada viaje entre dos puntos dura `max(duración de OSRM, distancia / velocidad_segura_kmh) × (1 + margen_contratiempos_pct / 100)`: el tope y el margen alargan los tiempos de todos los motores, y con ellos las horas de llegada y la factibilidad del horario; las distancias no cambian (D5):

```bash
curl -b cookies.txt -X PUT http://localhost:9003/api/ruteo/configuracion/ -H "Content-Type: application/json" -H "X-CSRFToken: $(csrf)" -d '{"dias_habiles": 20}'
curl -b cookies.txt -X PUT http://localhost:9003/api/ruteo/configuracion/ -H "Content-Type: application/json" -H "X-CSRFToken: $(csrf)" -d '{"hora_inicio_visita": "08:00", "hora_fin_visita": "15:30"}'
curl -b cookies.txt -X PUT http://localhost:9003/api/ruteo/configuracion/ -H "Content-Type: application/json" -H "X-CSRFToken: $(csrf)" -d '{"velocidad_segura_kmh": 50, "margen_contratiempos_pct": 20}'
```

Responde `200` con la configuración. Fuera de 1 a 60 responde `400` con `{"dias_habiles": ["Los días hábiles deben estar entre 1 y 60."]}`; si no es entero, o si no llega ninguno de los cinco campos, `400` en `dias_habiles` con el mensaje de DRF. Una hora que no es `HH:MM` responde `400` con `{"<campo>": ["Usa el formato HH:MM."]}` y un inicio igual o posterior al fin, `400` con `{"hora_fin_visita": ["El fin del horario debe ser posterior al inicio."]}`. Una velocidad que no es un entero de 10 a 120 (también `null`) responde `400` con `{"velocidad_segura_kmh": ["La velocidad segura debe ser un entero entre 10 y 120 km/h."]}` y un margen que no es un entero de 0 a 100 (también `null`), `400` con `{"margen_contratiempos_pct": ["El margen de contratiempos debe ser un entero entre 0 y 100 %."]}`. En todos los casos no guarda nada; si varios campos están fuera de rango, responde solo el primero (días, velocidad, margen). Los cambios simultáneos esperan su turno (cerrojo de la configuración) y no se pisan.

### Motor de ruteo (ACO)

Para probarlo a mano hay una colección de Postman con sus pruebas en `source/docs/postman/pae-ruteo.postman_collection.json`.

Importar las 229 escuelas PAE de Imbabura con sus estudiantes (se puede repetir; actualiza todos los datos por AMIE). Sin argumentos lee la hoja `Nodos` de `source/BD/datos/dataset_final.xlsx` y registra las filas con `tipo_nodo = institucion` y `atendida_pae` verdadero; las demás instituciones se cuentan como omitidas no PAE:

```bash
docker compose exec backend python manage.py importar_instituciones
```

Salida esperada: `Instituciones PAE registradas: 229 (Fiscal 212, Fiscomisional 15, Municipal 2)`, `Filas omitidas por no ser PAE: 81` y `Filas rechazadas: 0`. Para otro Excel con la misma hoja y columnas (`tipo_nodo`, `AMIE`, `nombre`, `canton`, `parroquia`, `sostenimiento`, `lat`, `lon`, `estudiantes`, `atendida_pae`), pasar su ruta dentro del contenedor, por ejemplo `/bd/datos/otro.xlsx`; en Git Bash, anteponer `MSYS_NO_PATHCONV=1` para que no convierta la ruta `/bd/...`.

Ejecutar ACO (síncrono, unos 30 s con los valores por defecto):

```bash
curl -b cookies.txt -X POST http://localhost:9003/api/ruteo/ejecuciones/ -H "Content-Type: application/json" -H "X-CSRFToken: $(csrf)" -d '{"bodega": 1}'
```

Solo el perfil `proveedor` ejecuta (otro perfil → `403`). Antes de calcular, consulta el estado de vías del ECU 911 (si no responde en `ECU911_TIEMPO_ESPERA_SEGUNDOS`, sigue con el último guardado) y planifica solo lo que le falta a cada escuela en el ciclo del proveedor (ver [Entregas y ciclo](#entregas-y-ciclo)). Sale de la bodega `bodega` (id) del proveedor o, sin ella, de su principal, a la hora de salida de esa bodega; sin bodegas responde `409` con `{"detalle": "Registra tu bodega antes de ejecutar."}` y con una bodega ajena o inexistente, `400` con `{"bodega": ["No existe la bodega <id>."]}`. Usa la flota del proveedor: sus vehículos `disponible`, numerados 1..K en orden de id, cada uno con su `capacidad_kits`; sin ninguno disponible responde `409` con `{"detalle": "Registra al menos un vehículo disponible antes de ejecutar."}` (si tampoco hay bodega, responde el `409` de la bodega). El único campo es `bodega`, opcional: los días hábiles y los parámetros de ACO (`hormigas`, `iteraciones`, `alfa`, `beta`, `rho`, `p_mejor` y `semilla`) salen de la [configuración vigente](#configuración-vigente); `dias_habiles`, `hormigas`, `iteraciones`, `semilla`, `vehiculos`, `capacidad_camion` y `max_escuelas_por_ruta` se ignoran si llegan. La demanda de cada escuela son sus estudiantes (1 kit por estudiante), menos lo ya entregado en el ciclo; las escuelas completas no entran. La que supera la capacidad mayor de la flota se divide en ⌈demanda / capacidad⌉ entregas, cada una en un vehículo distinto, y la carga de una ruta (suma de sus kits) nunca pasa de la capacidad del vehículo que la hace. Cada vehículo hace una ruta por día entre los días 1 y `dias_habiles`, y las rutas de mayor carga se programan primero (a igual carga, en el orden del algoritmo; ver `source/docs/decisiones.md`, D1); las entregas que no caben quedan como pendientes por escuela, sin ser un incumplimiento. Guarda la ejecución en PostgreSQL con su dueño, una copia de la bodega usada y una copia de la flota (editar o borrar después un vehículo no la cambia) y responde `201`, con la cabecera `Location: /api/ruteo/ejecuciones/<id>/` y un JSON con `id`, `factible`, `incumplimientos`, `distancia_total_km` (de las rutas programadas), `duracion_s`, `parametros` (`vehiculos` = K, `dias_habiles`, `capacidad_camion` = `null`, `hormigas`, `iteraciones`, `semilla`, `hora_inicio_visita`, `hora_fin_visita`, `velocidad_segura_kmh`, `margen_contratiempos_pct`: los valores usados, tomados de la configuración vigente; el horario es `null` en las ejecuciones anteriores a él, y la velocidad y el margen en las anteriores a ellos), `flota` (`[{"numero", "nombre", "tipo", "placa", "conductor", "capacidad_kits"}]`), cada ruta con `numero`, `dia`, `vehiculo` (el `numero` de la flota), `salida` (`HH:MM` en que sale de la bodega, que puede ser posterior a la hora de la bodega para no llegar a la primera escuela antes del inicio del horario; `null` en las ejecuciones anteriores), `distancia_km`, `carga` (kits) y sus `paradas` (`amie`, `nombre`, `latitud`, `longitud`, `fin_servicio`, `kits`, `entregados`: los kits registrados en la parada, `null` sin registro; una escuela dividida aparece en varias rutas, cada una con sus kits), `pendientes` (`[{"amie", "nombre", "kits_pendientes"}]` ordenado por AMIE, `[]` si se entregó todo), `pospuestas` (`[{"amie", "nombre", "kits", "corredores": [{"id", "descripcion"}]}]` ordenado por AMIE: las escuelas sin ruta desde la bodega por vías cerradas, con `kits` igual a lo que les falta en el ciclo y los corredores cerrados. No se planifican, no cuentan como pendientes ni como incumplimientos y entran en la próxima replanificación. Vale `[]` si todas tuvieron ruta y en las ejecuciones anteriores), `ciclo` (id del ciclo de entregas de la ejecución; las ejecuciones anteriores de cada proveedor quedaron en su ciclo 1 y las que no tienen dueño, en `null`), `version_velocidades` (SHA-256 de las velocidades de vías aplicadas; vacía con las velocidades base), `vias`, el estado efectivo de cada corredor usado (`id`, `descripcion`, `estado`), y `bodega`, la bodega de salida tal como era al ejecutar (`id`, `nombre`, `latitud`, `longitud`, `hora_salida`; `null` en las ejecuciones anteriores a las bodegas, que salían de `RUTEO_DEPOSITO_*`); `400` si `bodega` no es un entero, `409` si no hay escuelas importadas o si las vías cerradas dejan sin acceso a todas las escuelas (o a la bodega), `409` con `{"detalle": "Todas las escuelas tienen sus kits entregados en el ciclo; inicia un nuevo ciclo para volver a planificar."}` si no le falta nada a ninguna escuela, y `503` si OSRM no entrega la matriz o no aplica las velocidades a tiempo. La matriz se guarda en PostgreSQL y se reutiliza mientras no cambien los puntos ni las velocidades.

Consultar una ejecución guardada (mismo JSON que devolvió el `POST`; las anteriores a la flota responden `flota: []` y conservan `vehiculos` y `capacidad_camion`; las anteriores a la capacidad del camión responden `capacidad_camion`, `carga` y `kits` en `null` y `pendientes: []`). La ve su dueño o un `especialista_ti`; las de otro proveedor y las anteriores a las bodegas (sin dueño) responden a un proveedor como si no existieran, `404` con `{"detalle": "no existe la ejecución <id>"}`:

```bash
curl http://localhost:9003/api/ruteo/ejecuciones/1/
```

Geometría por calles de cada ruta de una ejecución, para dibujarla en el mapa (servicio `route` de OSRM, bodega guardada → escuelas en orden → bodega, o el depósito de `RUTEO_DEPOSITO_*` en las ejecuciones sin bodega; no se guarda; mismos permisos que la consulta). Se traza con las velocidades del estado de vías guardado en la ejecución (base si no tiene), que se vuelven a aplicar en OSRM bajo el mismo cerrojo, así que la primera consulta tras otro estado tarda unos 10 s más. Responde `200` con `[{"numero": 1, "coordenadas": [[lat, lon], ...]}, ...]` en el orden de `numero`, `404` con `{"detalle": "no existe la ejecución <id>"}` y `503` con `{"detalle": "<mensaje>"}` si OSRM falla:

```bash
curl http://localhost:9003/api/ruteo/ejecuciones/1/geometrias/
```

Estado de vías del ECU 911. Se leen las vías de las provincias de `RUTEO_PROVINCIAS_VIAS` (por defecto `IMBABURA,CARCHI,ESMERALDAS,PICHINCHA,SUCUMBIOS`: Imbabura y sus vecinas, porque una ruta puede pasar por otra provincia). Los 16 corredores de Imbabura están en `source/BD/datos/corredores_imbabura.json`, cada uno con sus lugares en orden (parroquia → centro de sus escuelas PAE, o coordenadas marcadas `manual`; `poblado` dice si el lugar es un pueblo o un punto sobre la vía; `nota` explica cada decisión). Los de las provincias vecinas están en `source/BD/datos/corredores_vecinas.json`, con su `provincia` y lugares con coordenadas (fuera de Imbabura no hay escuelas para promediar): de las 76 vías se trazaron 64, y las 12 que no se pudieron ubicar quedan en `sin_ubicar` con su motivo. Trazarlos una vez con OSRM (se puede repetir y hay que repetirlo tras cambiar el catálogo o migrar; guarda la geometría, los pares de nodos OSM con la coordenada de cada nodo, los pueblos y la provincia de cada corredor). Sin argumentos traza los dos catálogos; también acepta una o varias rutas de catálogo. Ojo: traza con las velocidades que OSRM tenga cargadas en ese momento, así que conviene correrlo sin vías cerradas ni parciales aplicadas:

```bash
docker compose exec backend python manage.py trazar_corredores
```

Consultar el estado (consulta el ECU 911 en cada llamada y guarda la consulta; si el servicio falla responde con la última guardada, `actualizado: false`, el `aviso` y su `antiguedad_s`):

```bash
curl http://localhost:9003/api/ruteo/vias/
```

Responde `200` con `actualizado`, `aviso`, `antiguedad_s` y `corredores`, cada uno con `id` (del ECU 911), `descripcion`, `provincia` (`IMBABURA`, `CARCHI`, `ESMERALDAS`, `PICHINCHA` o `SUCUMBIOS`), `estado_oficial`, `estado_forzado`, `estado_efectivo` (el forzado si existe; si no, el oficial), `observaciones`, `consultado_en` y `geometria` (`[[lat, lon], ...]`). Forzar un estado para pruebas o demostraciones (`CERRADA`, `PARCIALMENTE HABILITADA`, `HABILITADA CON RESTRICCIÓN VEHICULAR` o `HABILITADA`) y quitarlo; ambos responden `200` con el corredor, `400` si el estado es inválido y `404` si el corredor no existe, con `{"detalle": "..."}`:

```bash
curl -X PUT http://localhost:9003/api/ruteo/vias/<id>/forzado/ -H "Content-Type: application/json" -d '{"estado": "CERRADA"}'
curl -X DELETE http://localhost:9003/api/ruteo/vias/<id>/forzado/
```

Para OSRM, `CERRADA` vale 0 km/h en los tramos del corredor, `PARCIALMENTE HABILITADA` y `HABILITADA CON RESTRICCIÓN VEHICULAR` valen `RUTEO_VELOCIDAD_PARCIAL_KMH` (10 por defecto) y `HABILITADA` no cambia nada. El estado no se aplica a los tramos con sus dos nodos a `RUTEO_RADIO_POBLADO_KM` (1,5 km por defecto) o menos de un pueblo del corredor (`poblado: true`): solo afecta la carretera entre pueblos; los puntos sobre la vía no recortan. Variables del backend: `ECU911_URL` (`https://ecu911.gob.ec`), `ECU911_TIEMPO_ESPERA_SEGUNDOS` (`10`), `RUTEO_PROVINCIAS_VIAS` (`IMBABURA,CARCHI,ESMERALDAS,PICHINCHA,SUCUMBIOS`), `RUTEO_VELOCIDAD_PARCIAL_KMH` (`10`) y `RUTEO_RADIO_POBLADO_KM` (`1.5`).

Cada `POST /api/ruteo/ejecuciones/` (y `comparar_algoritmos`) aplica el estado efectivo guardado antes de pedir la matriz: el backend escribe `velocidades.csv` y `version` en el volumen compartido `/velocidades`, y el servicio `osrm` (`source/code/osrm/servir.sh`, que revisa cada 2 s) restaura la geometría base, corre `osrm-customize --segment-speed-file` (sin archivo si no hay restricciones, para volver a las velocidades base), reinicia `osrm-routed` y anota la versión aplicada en `/datos/velocidades_aplicadas` (con una copia de su archivo en `/datos/velocidades_aplicadas.csv`). Si `osrm-customize` falla, lo registra en el log, vuelve a las últimas velocidades aplicadas, reinicia `osrm-routed` y no reintenta esa versión ni la marca como aplicada (el backend responde `503` al agotar la espera); si `osrm-routed` deja de correr, lo vuelve a arrancar. El backend espera esa versión y que OSRM responda; la primera ejecución tras un cambio tarda unos 10 s más (recustomizar Ecuador tarda unos 5 s) y, sin cambios, no espera. Un cerrojo de PostgreSQL impide que dos ejecuciones apliquen velocidades a la vez. Si un cierre deja escuelas sin ruta desde la bodega, la ejecución las pospone (`pospuestas`) y planifica las demás con la matriz pedida otra vez sin ellas; solo si no queda ninguna alcanzable responde `409`:

```json
{"detalle": "las vías cerradas dejan sin acceso por carretera a 1 escuela(s)", "escuelas_sin_acceso": [{"amie": "10H00046", "nombre": "..."}], "corredores_cerrados": [{"id": "...", "descripcion": "..."}]}
```

Por el recorte urbano, cerrar un corredor no cierra las calles cercanas a sus pueblos; una escuela solo queda sin acceso si la carretera cerrada entre pueblos es su único camino. El flujo completo de decisión ante vías cerradas o parciales, con sus limitaciones, está en `source/docs/decisiones.md`, D5.

Comparar ACO y GWO con Clarke-Wright + 2-opt y con OR-Tools sobre la misma matriz (no guarda ejecuciones; con `--guardar` guarda la comparación). El escenario es fijo: las escuelas registradas, 3 camiones de 15000 kits, los días hábiles de la [configuración vigente](#configuración-vigente) y el depósito de `RUTEO_DEPOSITO_*`. Clarke-Wright y OR-Tools corren una vez (OR-Tools primero, con su límite de `ORTOOLS_LIMITE_SEGUNDOS`, 60 s por defecto); ACO (unos 30 s) y GWO (unos 35 s) corren una vez por semilla, así que la corrida por defecto de 5 semillas tarda unos 6 minutos. La comparación de la tesis usa 30 corridas (semillas 0 a 29, unos 35 minutos) y guarda el CSV en `source/code/backend/resultados/`, que está en `.gitignore`:

```bash
docker compose exec backend python manage.py comparar_algoritmos --corridas 30 --csv /app/resultados/comparacion_completa.csv
```

Imprime, por algoritmo y semilla, la distancia (km), las rutas, los días, la factibilidad, los segundos y la ventana (porcentaje de paradas programadas cuyo servicio termina a lo sumo a las 16:00); después, de ACO y de GWO, la mejor, la media y la mediana con su brecha frente a Clarke-Wright y frente a OR-Tools, `(algoritmo − referencia) / referencia × 100`, la peor, la desviación estándar muestral, el IQR (Q3 − Q1) y el tiempo medio. Luego, con α = 0,05: la prueba de Wilcoxon de una muestra de ACO contra el valor de Clarke-Wright y contra el de OR-Tools (alternativa: ACO menor), con su estadístico, su p y la conclusión; y la U de Mann-Whitney bilateral de ACO frente a GWO con su p, la conclusión y la A12 de Vargha-Delaney, la probabilidad de que una corrida de ACO sea más corta que una de GWO (los empates cuentan la mitad; 0,5 es empate). Por último, Friedman de los cuatro algoritmos con las distancias pareadas por semilla (Clarke-Wright y OR-Tools repiten su valor en cada una), con su χ², su p y la conclusión; no aplica con menos de 2 semillas o si todas las distancias son iguales. Wilcoxon no aplica si todas las corridas de ACO igualan a la referencia y Mann-Whitney no aplica si todas las corridas de ACO y GWO tienen la misma distancia. Si OR-Tools no encuentra solución, el comando termina con ese error.

Opciones: `--semillas 0 1 2` elige las semillas de ACO y GWO (por defecto 0 a 4, sin repetir); `--corridas N` corre las semillas 0 a N − 1 y no se combina con `--semillas`; `--csv <ruta>` escribe en UTF-8 una fila por corrida de los cuatro algoritmos con `algoritmo,semilla,distancia_km,rutas,dias,factible,segundos,ventana_pct` (sin `--csv` no escribe nada); `--hormigas`, `--iteraciones`, `--alfa`, `--beta`, `--rho` y `--p-mejor` fijan los parámetros de ACO (por defecto los de `ParametrosAco`: 20, 150, 1,0, 4,0, 0,05 y 0,05), con los mismos rangos que la configuración vigente (hormigas e iteraciones al menos 1, alfa y beta al menos 0, rho mayor que 0 y a lo sumo 1, p_mejor entre 0 y 1 sin incluirlos; fuera de rango termina con el error, por ejemplo `rho debe ser mayor que 0 y a lo sumo 1`); `--guardar` guarda en PostgreSQL la comparación (escenario, horario de visita, velocidad segura y margen, que siempre son los de la configuración vigente, depósito, parámetros de ACO), cada corrida y las rutas de la mejor corrida de cada algoritmo, e imprime al final `Comparación guardada con id N.`:

```bash
docker compose exec backend python manage.py comparar_algoritmos --guardar --corridas 5 --hormigas 20 --iteraciones 150
```

### Entregas y ciclo

**Entregas y ciclo.** Tras cada recorrido, el proveedor abre la ejecución en `/rutas`, elige la ruta y registra en cada parada los kits que entregó (puede ser parcial; volver a guardar corrige el valor y 0 marca la parada como visitada sin entrega). La siguiente ejecución planifica solo lo que falta a cada escuela en su ciclo y omite las completas; las pospuestas por vías cerradas llevan también lo que falta. Antes de calcular, la ejecución consulta el estado de vías del ECU 911 (si no responde, usa el último guardado). Con todas las escuelas completas, la ejecución responde 409 hasta pulsar **Iniciar nuevo ciclo**, que vuelve a poner la demanda completa y conserva las entregas anteriores como historial.

Cada proveedor tiene su propio ciclo y descuenta solo sus entregas. Solo el perfil `proveedor` usa estos endpoints (otro perfil → `403`; sin sesión → `401`). Una escuela está completa si tiene alguna entrega registrada en el ciclo y no le falta nada.

```bash
curl -b cookies.txt http://localhost:9003/api/ruteo/ciclo/
curl -b cookies.txt -X POST http://localhost:9003/api/ruteo/ciclo/ -H "X-CSRFToken: $(csrf)"
```

`GET` responde `200` con el ciclo vigente (si el proveedor no tenía ninguno, crea el primero) y `POST` inicia uno nuevo y responde `201`. Los dos devuelven `{"id", "numero", "iniciado_en" (ISO 8601), "kits_total", "kits_entregados", "escuelas_total", "escuelas_completas", "escuelas": [{"amie", "nombre", "demanda", "entregados", "faltan", "completa"}]}`. `kits_entregados` no cuenta lo que pase de la demanda de cada escuela.

```bash
curl -b cookies.txt -X PUT http://localhost:9003/api/ruteo/ejecuciones/1/rutas/2/paradas/3/entrega/ -H "Content-Type: application/json" -H "X-CSRFToken: $(csrf)" -d '{"kits": 120}'
```

Registra los kits entregados en la parada `<orden>` (desde 1) de la ruta `<n>` de la ejecución y reemplaza el valor anterior. Responde `200` con `{"entregados": 120, "ciclo": {...}}`, con el ciclo en la forma de `GET /api/ruteo/ciclo/`. Errores, sin guardar nada:

- `kits` faltante, `null`, no entero o negativo → `400` con `{"kits": ["Los kits entregados deben ser un entero de 0 en adelante."]}`.
- Más de lo que le falta a la escuela en el ciclo, sin contar lo que ya tenía esa parada → `400` con `{"kits": ["Los kits entregados no pueden superar los <N> que le faltan a la escuela en el ciclo."]}`.
- Una ejecución inexistente o de otro proveedor → `404` con `{"detalle": "no existe la ejecución <id>"}`; una parada inexistente → `404` con `{"detalle": "no existe la parada <orden> de la ruta <n>"}`.
- Una ejecución de un ciclo anterior (o sin ciclo) → `409` con `{"detalle": "La ejecución es de un ciclo anterior; sus entregas ya no se pueden cambiar."}`.

Los registros y el inicio de ciclo de un mismo proveedor esperan su turno (cerrojo por proveedor).

### Comparaciones guardadas

Solo el `especialista_ti` las consulta y publica (otro perfil → `403`; sin sesión → `401`). Un id inexistente responde `404` con `{"detalle": "No existe la comparación <id>."}`.

```bash
curl -b cookies.txt http://localhost:9003/api/ruteo/comparaciones/
```

Responde `200` con la lista de la más nueva a la más vieja: `[{"id", "creada" (ISO 8601 con zona), "corridas" (por algoritmo), "instituciones", "vehiculos", "capacidad_camion", "dias_habiles", "aco": {"hormigas", "iteraciones", "alfa", "beta", "rho", "p_mejor", "semilla"}, "publicada"}]`; `publicada` es `true` en la comparación de la que salió el ACO de la configuración vigente.

```bash
curl -b cookies.txt http://localhost:9003/api/ruteo/comparaciones/1/
```

El detalle repite esos campos y agrega `hora_inicio_visita` y `hora_fin_visita` (`HH:MM`; `null` en las comparaciones anteriores al horario), `velocidad_segura_kmh` y `margen_contratiempos_pct` (`null` en las anteriores a ellos), `deposito` (`{"latitud", "longitud"}`), `algoritmos` y `estadistica`. `algoritmos` trae `aco`, `gwo`, `clarke_wright` y `ortools` ordenados por distancia media, cada uno con `algoritmo`, `nombre` (`ACO`, `GWO`, `Clarke-Wright`, `OR-Tools`), `distancia_media_km`, `desviacion_km` (desviación muestral; `null` en los deterministas), `mejor_km`, `peor_km`, `ventana_pct` y `computo_s` (medias), `brecha_pct` (frente a la menor distancia media), `mejor` (`true` en el de menor distancia media), `corridas` (`[{"semilla", "distancia_km", "ventana_pct", "segundos", "factible"}]`, con `semilla` `null` en los deterministas) y `rutas` de su mejor corrida con la forma de las de una ejecución. `estadistica` es `{"friedman": {"chi2", "p"} | null, "wilcoxon": [{"contra", "p", "mejor"}], "mann_whitney": {"u", "p", "a12"} | null}`: Wilcoxon unilateral (alternativa: ACO menor, como en el comando) de ACO pareado por semilla con `gwo` y de una muestra frente a `clarke_wright` y `ortools`, con `p` `null` si no hay diferencias y `mejor` `"aco"` si ACO es significativamente menor (p < 0,05) o `null` (ver `source/docs/decisiones.md`, D2); Friedman es `null` con menos de 2 semillas o sin diferencias y Mann-Whitney (ACO frente a GWO), si todas las distancias son iguales.

```bash
curl -b cookies.txt -O -J http://localhost:9003/api/ruteo/comparaciones/1/csv/
```

Descarga `comparacion-<id>.csv` (`text/csv`) con las columnas del CSV del comando: `algoritmo,semilla,distancia_km,rutas,dias,factible,segundos,ventana_pct`.

```bash
curl -b cookies.txt "http://localhost:9003/api/ruteo/comparaciones/1/geometrias/?algoritmo=aco"
```

Geometría por calles de la mejor corrida del algoritmo (`aco`, `gwo`, `clarke_wright` u `ortools`), con la forma de las geometrías de una ejecución, desde el depósito de la comparación y con las velocidades de vías vigentes; otro algoritmo o ninguno responde `400` con `{"algoritmo": ["Elige aco, gwo, clarke_wright u ortools."]}` y si OSRM falla, `503`.

```bash
curl -b cookies.txt -X POST http://localhost:9003/api/ruteo/comparaciones/1/publicar/ -H "X-CSRFToken: $(csrf)"
```

Publica `hormigas`, `iteraciones`, `alfa`, `beta`, `rho` y `p_mejor` de la comparación como configuración vigente, con semilla 0 y sin tocar los días hábiles, y responde `200` con la [configuración vigente](#configuración-vigente).

### Variables de entorno

`docker-compose.yml` trae valores por defecto **solo para desarrollo**. Para cambiarlos, crea un archivo `.env` en `source/code` (está en `.gitignore`):

| Variable | Valor por defecto |
|---|---|
| `POSTGRES_DB` / `POSTGRES_USER` | `pae_ruteo` |
| `POSTGRES_PASSWORD` | `pae_ruteo_local` |
| `DJANGO_DEBUG` | `true` |
| `DJANGO_SECRET_KEY` | clave de desarrollo; obligatoria si `DJANGO_DEBUG=false` |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,backend` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `http://localhost:9004,http://127.0.0.1:9004` (orígenes del frontend aceptados en peticiones con CSRF) |
| `DJANGO_NUM_PROXIES` | `0` (el límite de intentos de inicio de sesión cuenta por la IP del socket e ignora `X-Forwarded-For`; súbelo solo detrás de ese número de proxies de confianza que reescriban la cabecera) |
| `OSRM_URL_EXTRACTO` | extracto de Ecuador en Geofabrik |
| `RUTEO_DEPOSITO_LATITUD` / `RUTEO_DEPOSITO_LONGITUD` | `0.3517` / `-78.1222` (bodega hipotética en Ibarra; la usan `comparar_algoritmos` y las geometrías de las ejecuciones sin bodega) |
| `RUTEO_IMBABURA_LATITUD_MIN` / `_MAX` | `0.05` / `0.95` (rectángulo de Imbabura para validar las bodegas) |
| `RUTEO_IMBABURA_LONGITUD_MIN` / `_MAX` | `-79.30` / `-77.75` |
| `RUTEO_BODEGA_DISTANCIA_MAXIMA_RED_M` | `500` (distancia máxima de una bodega a la red vial; el mensaje de error la usa) |
| `ORTOOLS_LIMITE_SEGUNDOS` | `60` (tiempo de búsqueda de OR-Tools en `comparar_algoritmos`) |
| `RUTEO_VELOCIDADES_ESPERA_SEGUNDOS` | `300` (espera máxima a que OSRM aplique las velocidades de vías; después responde `503`) |

El backend también lee `RUTEO_VELOCIDADES_DIRECTORIO` (`/velocidades`) y `RUTEO_VELOCIDADES_APLICADAS` (`/osrm/velocidades_aplicadas`), fijadas por `docker-compose.yml`.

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
  cuentas/              usuarios, perfiles y sesión (sistema de autenticación de Django)
  monitoreo/
    dominio/            entidades puras, sin Django
    aplicacion/         casos de uso y puertos (interfaces)
    infraestructura/    adaptadores (PostgreSQL, OSRM) y raíz de composición
    presentacion/       API REST (Django REST Framework)
  pruebas/
```

Convenciones: código en español; cada función lleva un docstring breve; no se escriben comentarios dentro de las funciones.
