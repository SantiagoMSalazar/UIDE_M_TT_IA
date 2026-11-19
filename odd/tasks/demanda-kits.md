# Capacidad del camión y demanda en kits (reemplaza el máximo de escuelas por ruta)

Rama `feat/demanda-kits`. El proveedor deja de fijar "Máx. escuelas por ruta" y pasa a indicar la capacidad del camión en kits. La demanda de cada escuela es su número de estudiantes. Si una escuela no cabe en un camión, la atienden varios; lo que la flota no alcanza a entregar dentro de los días hábiles queda anotado como pendiente.
Fuera de este corte: arrastrar los pendientes a otra ejecución, tiempos de servicio según la carga, y los pesos de la función objetivo y los tipos de acceso del Excel.

## Specs

- S1: "el proveedor no debe definir un máximo de escuelas a visitar, sino que debe ser un máximo de capacidad del camión para relacionar con el número de estudiantes y eso es la capacidad de lo que debe entres, por lo tanto esa restricción se debe quitar, y agregar la de indicar la capacidad del camión". Se quita `max_escuelas_por_ruta` del formulario, la API, el dominio, los motores y la evaluación. Se agrega `capacidad_camion`: entero ≥ 1, en kits, 15000 por defecto (hoja Parametros del Excel). Unidad: "Kits: 1 kit por estudiante (recomendado)". La demanda de una escuela es igual a sus estudiantes. La carga de una ruta, que es la suma de los kits que entrega, nunca supera `capacidad_camion`.
- S2: "dado el caso de que un camión no pueda reaizar la entrega solo por capacidad máxima, deben llegar los vehículos que sean necesarios a entregar". Una escuela cuya demanda supera la capacidad se divide en ⌈demanda / capacidad⌉ entregas, cada una de a lo sumo `capacidad_camion` kits y cada una en un camión (ruta) distinto. Las entregas de una misma escuela suman exactamente su demanda. Una forma posible, como en `entregables/analisis_restricciones/preparar_datos.py:156-164`: duplicar el nodo en paradas virtuales `AMIE-1..k` que comparten la fila de la matriz; en la salida se identifican por el AMIE real.
- S3: "dado el caso que no haya suficiente unidades para el número de entregas que debe hacer entonces se debe dejar anotado que esa institución hay que considerarla para el resto de días hasta que se logre cumplir con la entrega total". Respuesta del usuario: "Dentro de la misma planificación (recomendado)". Cada vehículo hace a lo sumo una ruta por día, en los días 1 a `dias_habiles`. Lo que no entra en un día pasa al día siguiente. Las entregas que no entran en `vehiculos × dias_habiles` rutas quedan **pendientes**. La ejecución guarda y devuelve, por escuela, los kits pendientes. Un día asignado nunca supera `dias_habiles`. Ya no es un incumplimiento que falten rutas; las escuelas se reportan como pendientes. Las escuelas inalcanzables antes del límite de servicio conservan el comportamiento actual.
- S4: "Todos (recomendado)". ACO (producción), la búsqueda local, el split del GWO, Clarke-Wright, OR-Tools (con una dimensión de carga de capacidad `capacidad_camion` en lugar del conteo de escuelas) y `evaluar` pasan a capacidad. `comparar_algoritmos` sigue comparando los cuatro motores sobre la misma instancia con demanda.
- S5: Respuesta del usuario sobre el origen de los estudiantes: "C:\Users\santi\Dev\DataAI\Titulacion 2026 IA Aplicada G7\Dataset Final.xlsx , de hecho actualiza todos los datos de las instituciones a este dataset".
  - La importación lee la hoja `Nodos` y toma las filas con `tipo_nodo = institucion`. Usa `AMIE`, `nombre`, `canton`, `parroquia`, `sostenimiento`, `lat`, `lon` y `estudiantes`.
  - Se registran como PAE las filas con `atendida_pae = True` (hoy 229 de 310). El resto cuenta como omitidas no PAE.
  - Se actualizan todos los datos de las instituciones existentes y se guarda `estudiantes` (entero ≥ 0) en la base, en 3FN.
  - El archivo pasa a `source/BD/datos/` como fuente versionada de la importación.
- S6: Contrato de la API, fijado para el backend y el frontend:
  - `POST /api/ruteo/ejecuciones/` acepta `capacidad_camion` (entero ≥ 1, opcional, 15000 por defecto) e ignora `max_escuelas_por_ruta` si llega.
  - Los `parametros` de la ejecución son `{"vehiculos", "dias_habiles", "capacidad_camion"}`.
  - Cada ruta agrega `"carga"` (kits) y cada parada agrega `"kits"`. Una escuela dividida aparece como parada en varias rutas, cada una con sus kits.
  - La ejecución agrega `"pendientes": [{"amie", "nombre", "kits_pendientes"}]` ordenado por `amie` (`[]` si se entregó todo).
  - Las ejecuciones anteriores a este corte devuelven `capacidad_camion: null`, `carga: null`, `kits: null` y `pendientes: []`. Sus datos guardados no se borran ni se reescriben.
- S7: Frontend en `/rutas`:
  - El campo "Máx. escuelas por ruta" se reemplaza por "Capacidad del camión (kits)", con mínimo 1 y 15000 por defecto.
  - El detalle de la ruta muestra su carga ("Carga: N kits") y los kits de cada parada.
  - Si hay pendientes, el resumen muestra "Pendientes: N escuelas (K kits)" y una lista con nombre, AMIE y kits pendientes, bajo el aviso "Considérala en los próximos días hasta completar la entrega".
- S8: Estilo del proyecto (`source/docs/DIRECTRICES.md`): hexagonal; español; docstring o `/** */` encima de cada función, sin comentarios dentro; 3FN con funciones almacenadas en `source/BD/`, siguiendo con SQL `047_` y la migración de ruteo `0008_`. Hay que actualizar `source/docs/esquema.md`, `README.md` y la colección Postman. Pruebas primero, commits de 400 líneas o menos y atomic design en el frontend.

## Tasks

| ID | Specs | Tarea | Ruta | Estado | Commit |
|---|---|---|---|---|---|
| T1 | S5, S8 | Datos: Excel en `source/BD/datos/`, columna `estudiantes` y funciones en SQL, migración, importador desde la hoja `Nodos` con `atendida_pae`, reimportación, repositorio de escuelas que expone los estudiantes | Worker en paralelo con T2 | [x] | `82ceaad` |
| T2 | S1–S4, S8 | Dominio y motores: `Escenario.capacidad_camion`, demanda en `Escuela`, división en entregas, ACO, búsqueda local, split, Clarke-Wright, OR-Tools, `evaluar`, cronograma con tope de días y pendientes | Worker en paralelo con T1 | [x] | `41ec249`, `5fe747b` |
| T3 | S1, S3, S6, S8 | Backend de la ejecución: unir estudiantes → demanda en `ejecutar_ruteo`; SQL y migración para `capacidad_camion`, kits, carga y pendientes (historia intacta); serializador y vista; esquema.md, README, Postman | Worker (T4 después, L9) | [x] | `b045d3c`, `7fe1eef` |
| T4 | S6, S7, S8 | Frontend: modelo, formulario, detalle de ruta y paradas con kits, pendientes en el resumen; pruebas Vitest | Worker tras T3 (L9) | [x] | `4f7aab8` |
| T5 | S1–S7 | Punta a punta en el stack real: reimportar, ejecutar con capacidad holgada, ajustada (división de escuelas) y escasa (pendientes), capturas | Worker | [x] | ver L15 (sin código) |
| T6 | S1–S6 | Verificación independiente (riesgo ítem 1: migraciones 0008/0009 sobre tablas con datos y reimportación de instituciones) | gentle-ai-verify | [x] | ver L17 |

## Log

- L1 (usuario): "Listo, neesito que resuelvas el problema de que el proveedor no debe definir un máximo de escuelas a visitar, sino que debe ser un máximo de capacidad del camión para relacionar con el número de estudiantes y eso es la capacidad de lo que debe entres, por lo tanto esa restricción se debe quitar, y agregar la de indicar la capacidad del camión. dado el caso de que un camión no pueda reaizar la entrega solo por capacidad máxima, deben llegar los vehículos que sean necesarios a entregar, y dado el caso que no haya suficiente unidades para el número de entregas que debe hacer entonces se debe dejar anotado que esa institución hay que considerarla para el resto de días hasta que se logre cumplir con la entrega total"
- L2 (usuario): Unidad "Kits: 1 kit por estudiante (recomendado)"; estudiantes desde "Dataset Final.xlsx , de hecho actualiza todos los datos de las instituciones a este dataset"; pendientes "Dentro de la misma planificación (recomendado)"; motores "Todos (recomendado)".
- L3: Mapa del explorador (`mwngwdcj-1-b7bz`):
  - El límite actual se aplica en `dominio/aco.py:66`, `busqueda_local.py:42`, `split.py:10`, `clarke_wright.py:30`, `resolvedor_ortools.py:32,46` y `evaluacion.py:83-85`. Va por el serializador (`serializadores.py:18,113`), la vista (`vistas.py:42`), la columna `ejecucion_ruteo.max_escuelas_por_ruta` (SQL 010, 014, 015, 029/030, 044/045) y el repositorio (`repositorio_ejecuciones.py:24,74`).
  - `planificar_cronograma` (`evaluacion.py:63-68`) no topa los días.
  - `institucion` no tiene estudiantes.
  - Hay un prototipo con capacidad en `entregables/analisis_restricciones/`.
  - Siguientes números: SQL 047, migración 0008.
- L4: El padre leyó el Excel. La hoja `Nodos` tiene 310 instituciones más 1 bodega. Ninguna tiene `estudiantes` vacío; el máximo es 4127. 229 tienen `atendida_pae = True`, que coincide con el filtro actual por sostenimiento. Parametros indica capacidad del vehículo 15000 paquetes, 1 paquete por estudiante por día y 5 días por entrega. Por L2 (1 kit por estudiante), la demanda es igual a los estudiantes, sin los factores de días.
- L5: Supuestos del padre, revisables:
  - Cada vehículo hace una ruta por día.
  - Los textos de S7 los propuso el padre.
  - La historia de ejecuciones se conserva: la columna vieja queda anulable y no se borra.
  - Engram no está disponible en esta sesión, así que no hay espejo `odd/demanda-kits/tasks`.
- L7: T1 terminado por el worker, salvo lo que necesita Docker.
  - Cambios: SQL 047 (columna `estudiantes`), 048 y 049 (funciones envoltorio), migración `0008_estudiantes_institucion`. El Excel se copió a `source/BD/datos/dataset_final.xlsx` y el importador toma ese archivo por defecto. `Institucion.estudiantes` vale 0 por defecto.
  - Pruebas: RED 8, GREEN 8. Suite sin Docker: 219 pasan, exit 0.
  - Corrida en memoria con el dataset real: 229 registradas (Fiscal 212, Fiscomisional 15, Municipal 2), 81 omitidas no PAE, 0 problemas, 99933 estudiantes. Los 229 AMIE son los mismos de antes.
  - Sin correr porque Docker no está en el PATH del shell: `prueba_importacion_bd` (4), `prueba_repositorio` (3), la migración 0008 en PostgreSQL y la reimportación.
  - Siguen apuntando al Excel viejo: `source/docs/postman/pae-ruteo.postman_collection.json:4` y `source/BD/README.md:9`. Se corrigen en T3.
- L8: T2 terminado por el worker.
  - Dominio nuevo en `dominio/entregas.py`:
    - `dividir_entregas(instancia)` divide la demanda en camiones llenos más un resto (35000 con Q 15000 da 15000, 15000 y 5000); como dos partes suman más de Q, nunca comparten ruta.
    - `programar(instancia, rutas)` devuelve `Programacion(rutas: RutaPlanificada(numero, dia, vehiculo, distancia_m, carga, entregas: Entrega(escuela, kits, fin_servicio_s)), pendientes: Pendiente(escuela, kits_pendientes))`.
    - `Instancia.kits`. Error nuevo de `evaluar`: "la ruta N lleva C kits y la capacidad es Q".
  - Motores: OR-Tools usa una dimensión `carga` en lugar de `conteo`.
  - Pruebas: RED 41 fallos; GREEN 82. El padre volvió a correr los 10 archivos: 90 pasan.
  - Fallan, como se esperaba, el serializador, las vistas y `ejecutar_ruteo`: 11 fallos y 4 archivos que no cargan, todos de T3.
  - Abiertos:
    - OR-Tools lanza un error en lugar de dejar pendientes; queda como limitación porque se usa solo en la comparación.
    - Un pendiente puede tener 0 kits; T3 lo omite.
    - La comparación no muestra los pendientes.
    - El diff de T2 tiene unas 600 líneas, así que va en dos commits.
- L9: T3 lanzado (worker `mwnhu5jq-4-1whc`). El runtime rechazó T4 en paralelo porque toma el glob `source/BD/05[0-9]_*.sql` de T3 como superpuesto con todo; T4 se lanza cuando termine T3.
- L10: Docker está en `C:\Users\santi\AppData\Local\Programs\DockerDesktop\resources\{bin,cli-plugins}` (usar `docker-compose` desde `source/code/`). El padre levantó el stack.
  - En el contenedor pasan 15 pruebas: `prueba_importacion_bd`, `prueba_repositorio` y `prueba_importacion`.
  - Migraciones 0008 y 0009 aplicadas en la base de desarrollo.
  - `importar_instituciones` registró 229 (Fiscal 212, Fiscomisional 15, Municipal 2), omitió 81 y rechazó 0. En la base: 229 instituciones, 99933 estudiantes, ninguna con 0. T1 queda completo.
- L11: T3 terminado por el worker.
  - Base de datos: SQL 050–054 y migración `0009_capacidad_camion`. `carga` no se guarda: se calcula como la suma de los kits. Las ejecuciones viejas se marcan con `con_capacidad=False` y devuelven `null`. `distancia_total_m` cuenta solo las rutas programadas.
  - `parametros` conserva `hormigas`, `iteraciones` y `semilla` porque el frontend los lee; el padre lo acepta como lectura de S6.
  - Pruebas sin Docker: 248 pasan. El padre corrió la suite completa en el contenedor: 296 pasan y 2 se omiten. Las 62 ejecuciones viejas quedaron intactas.
- L12: Corte del backend en 5 commits sobre `main`, cada uno de 400 líneas o menos: `82ceaad` (367), `41ec249` (358), `5fe747b` (262), `b045d3c` (366), `7fe1eef` (67).
  - Los commits intermedios no son verdes por sí solos, porque `puertos.py` y `modelo.py` mezclan cambios de varias tareas; la suite pasa en `7fe1eef`.
  - Límite de tramo para la revisión: hasta `7fe1eef` es el tramo del backend (unas 1420 líneas). El frontend (T4) y el cierre van en un segundo tramo, que se puede entregar como PR encadenado.
- L13: T4 terminado por el worker `mwnie0uo-5-cb0a`.
  - Contenido: "Capacidad del camión (kits)", "Carga: N kits", kits por parada y el bloque de pendientes con el aviso de S7; los valores `null` no se muestran.
  - Pruebas: RED 7 fallos; GREEN 49/49 en los dos archivos de pruebas tocados.
  - Suite completa: `npx ng test` en el host sale con exit 1 por falta de memoria de los workers de Vitest (16 workers, Docker prendido). Por grupos pasan las 139.
  - `ng build` OK; bundle inicial de 303,11 kB. Diff: +204/−11.
- L14: El padre corrió la suite del frontend dentro del contenedor (`docker-compose exec -T frontend npx ng test --watch=false`): 15 archivos y 139 pruebas pasan, exit 0. Commit `4f7aab8` (+204/−11). Segundo tramo de revisión: de `7fe1eef` a `4f7aab8` más el cierre.
- L15: T5 por el worker `mwnke0r7-6-dz63`, con Chromium y Playwright por el proxy 4200, usuario `proveedor2@ejemplo.ec`, bodega "Bog Otavalo".
  - Ejecución 64 (holgada, 15000/3/10): 13 rutas en 5 días; carga máxima 14741; 99933 kits entregados y 0 pendientes.
  - Ejecución 65 (ajustada, 2000/3/10): 30 rutas; 6 escuelas repartidas en 2 rutas cada una; 55714 entregados + 44219 pendientes en 81 escuelas = 99933. Las 9 escuelas de más de 2000 estudiantes cuadran contra la base.
  - Ejecución 66 (escasa, 2000/1/1): 1 ruta, solo el día 1; 1851 entregados + 98082 pendientes en 224 escuelas.
  - Validación: capacidad 0 → "Mínimo 1" en el formulario y 400 por campo en la API, sin crear ejecución.
  - Históricas: las ejecuciones 62 y 61 se ven sin carga, kits ni pendientes, y la API devuelve `null`.
  - Veredicto: S1, S2, S3, S6 y S7 cumplidos. S4 y S5 solo comprobados por fuera: la comparación de algoritmos y la reimportación no corrieron en vivo; los cubren las pruebas y L10.
  - Capturas y scripts en `tmp/capturas/demanda-kits/`. Datos de prueba que quedan en la base: ejecuciones 64–66.
  - Observación: cuando una escuela se divide, el resto chico sale primero y los camiones llenos después; con flota escasa quedan pendientes los camiones llenos (por ejemplo, 10H00120: 127 entregados y 4000 pendientes).
- L16: Assess nativo sobre `main..HEAD` (1635 líneas, 61 rutas), con escalado ítem 1. Resultado: riesgo alto, `reviewDue: false` (under_budget); pide verificador independiente (T6) y no revisión nativa.
- L17: T6 por gentle-ai-verify (`mwnkq0ra-7-nv1f`) sobre `4f7aab8`: S1–S6 y el ítem 1 cumplidos, sin bloqueos.
  - Pruebas en el contenedor: 296 pasan y 2 se omiten.
  - Base de prueba `verif_t6` (creada y borrada): migró 0001→0007, guardó una ejecución con el formato viejo y después migró →0009. Las filas viejas quedaron idénticas (md5) y se leen con `null`.
  - Importar dos veces da el mismo resultado (md5 idéntico), y los ids se conservan por AMIE.
  - 45 combinaciones de motor y caso OK; OR-Tools lanza error cuando la flota es corta.
  - Avisos:
    - A1: OR-Tools no deja pendientes.
    - A2: con capacidades muy chicas la matriz explota: capacidad 10 son unas 10095 paradas y capacidad 1 cuelga o se queda sin memoria.
    - A3: instituciones que ya no están en el dataset, o que dejaron de ser PAE, no se borran y quedan con 0 estudiantes (hoy no pasa).
    - A4: el esquema no exige capacidad ni kits en filas nuevas.
    - A5: el orden de la división (L15).
  - Propuso una prueba de invariantes; no se agregó.
- L6: El padre agregó `demanda: int = 0` a `Escuela` (`dominio/modelo.py`) como contrato común de T1 y T2. T1 (worker `mwnhgaz5-2-z2p3`) y T2 (worker `mwnhgaze-3-a4pf`) se lanzaron en paralelo, sin commits.
