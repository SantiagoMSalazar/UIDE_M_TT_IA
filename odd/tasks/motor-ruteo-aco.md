# Motor de ruteo ACO en el backend

Rama `feat/motor-ruteo-aco`. Primer corte del motor dentro del backend Django hexagonal: instituciones PAE de Imbabura en PostgreSQL, matriz de OSRM, ACO (MMAS + 2-opt), evaluador de factibilidad, cronograma y API REST.
Fuera de este corte: Clarke-Wright, GWO, OR-Tools, estadística comparativa, frontend del motor y estado de vías de ECU 911.

## Specs

- S1: "vamos con el motor de ruteo en el backend" y "está bien solo ACO para iniciar".
- S2: "todo un backend con DJango, aquí va a vivir el motor, este backend va a ser limpio" — módulo `ruteo` con `dominio/`, `aplicacion/`, `infraestructura/` y `presentacion/` según `source/docs/DIRECTRICES.md`. Dominio y aplicación sin imports de Django.
- S3: "quiero que usemos OSRM para obtener las distancias" — matriz `table` del OSRM local (perfil auto), asimétrica, distancias en metros y tiempos en segundos, guardada en PostgreSQL para no recalcularla.
- S4: "la base de datos va a ser en postgresql" — esquema en 3FN y acceso mediante funciones o procedimientos almacenados en `source/BD/`, numerados (DIRECTRICES, sección Base de datos).
- S5: "Toda la programación quiero que sea en español, con una arquitectura hexagonal, quiero que encima de cada función documentes el funcionamiento en breves palabras, tienes prohibido colocar comentario entre las funciones" (interpretación en L7 del documento `entorno-local-docker.md`).
- S6: Restricciones del escenario base (pliego RE-SERCOP-2024-0142 y supuestos de `pae-algorithm-comparison.md`), todas configurables:
  - Universo: sostenimiento Fiscal, Fiscomisional o Municipal en `instituciones_educativas_imbabura_coordenadas ajustado.xlsx` (229 esperadas).
  - Depósito: bodega central hipotética en Ibarra, (0.3517, -78.1222).
  - Cada escuela se visita exactamente una vez en el horizonte; las rutas salen y vuelven al depósito.
  - Vehículos K = 3, días hábiles D = 10, como máximo K × D rutas y K rutas por día.
  - Máximo Q = 12 escuelas por ruta.
  - Servicio de 20 min por escuela; salida a las 07:00; el servicio de cada escuela termina a más tardar a las 16:00 (el regreso puede terminar después).
  - Objetivo: minimizar la distancia total por carretera (km).
- S7: El evaluador valida toda solución y reporta cada incumplimiento, nunca lo oculta.
- S8: ACO reproducible con semilla; parámetros (hormigas, iteraciones, α, β, ρ) configurables.
- S9: "podemos commiter y continua" sobre el siguiente paso propuesto: búsqueda local entre rutas (relocate y swap) para bajar la distancia de ACO en la instancia real (3.752,684 km con semilla 0), sin romper Q, la hora límite ni la reproducibilidad, y sin superar unos 30 s con los valores por defecto.

## Tasks

| ID | Specs | Tarea | Ruta | Estado | Commit |
|---|---|---|---|---|---|
| T1 | S2, S5, S6, S7 | Dominio: `Escuela`, `Escenario`, `Instancia`, evaluador de factibilidad y cronograma por días; pruebas | Inline (define los contratos) | [x] | `43c8302` |
| T2 | S2, S5, S6, S8 | ACO MMAS + 2-opt en el dominio, construcción factible por Q y ventana; pruebas | Writer A (paralelo con T3) | [x] | `26e4f4e` |
| T3 | S3, S4, S5, S6 | Esquema y funciones en `source/BD/`, importación de instituciones desde Excel, adaptador OSRM `table` con caché en PostgreSQL; pruebas | Writer B (paralelo con T2) | [x] | `a8c669a`, `9314642`, `c5b7a5a` |
| T4 | S1, S2, S7 | Caso de uso de ejecución, `POST /api/ruteo/ejecuciones/` síncrono y corrida real con las 229 escuelas en Docker | Inline | [x] | `a69b3a0` |
| T6 | S6, S8, S9 | Búsqueda local entre rutas (relocate y swap) en el dominio, aplicada a la mejor hormiga de cada iteración; medición en la instancia real | gentle-ai-worker (context backstop) | [x] | ver L14 |
| T5 | S1, S4 | Guardar cada ejecución (rutas y paradas) en PostgreSQL y consultarla con `GET /api/ruteo/ejecuciones/<id>/` | gentle-ai-worker (context backstop) | [x] | ver L12 |

## Log

- L1 (usuario): "vamos con el motor de ruteo en el backend, Django no se ajusta a la arquitectura hexgonal?"
- L2 (usuario): "Dale, arranquemos, está bien solo ACO para iniciar"
- L3: Decisión: la ejecución es síncrona en este corte (POST que corre ACO con un presupuesto de iteraciones acotado y guarda el resultado). Una cola asíncrona se evalúa si el tiempo de respuesta lo exige.
- L4: Memoria Engram no disponible en esta sesión; el espejo `odd/motor-ruteo-aco/tasks` no se crea.
- L5: T1 GREEN: RED por módulo inexistente; `uv run pytest -m "not integracion"` → 21 passed (9 nuevas). Contratos: `ruteo/dominio/modelo.py` (`Punto`, `Escuela`, `Escenario`, `Instancia`, `Ruta`; nodo 0 = depósito, nodo i = `escuelas[i-1]`) y `ruteo/dominio/evaluacion.py` (`evaluar`, `distancia_ruta_m`, `fines_de_servicio_s`, `planificar_cronograma`). Dependencias `numpy` y `openpyxl` agregadas para T2 y T3; los writers no tocan `pyproject.toml` ni `uv.lock`.
- L6: T2 por writer A. RED por módulo inexistente; GREEN 6 pruebas nuevas (factible, Q y hora límite, semilla reproducible, óptimo por fuerza bruta en 5 escuelas, escuela inservible sola). Valores por defecto: 20 hormigas, 150 iteraciones, α=1, β=4, ρ=0,05, p_mejor=0,05. Instancia sintética de 229 escuelas: 15 s, 2.670,6 km, 20 rutas, factible. El padre revisó el código y agregó la validación K, D, Q ≥ 1 en `Escenario` (con Q = 0 la construcción no terminaba); RED 3 fallos, GREEN 30 pasan.
- L7: Cortes: commits de 382 (`43c8302`) y 205 (`26e4f4e`) líneas, cada uno dentro del límite de 400 por commit de DIRECTRICES; la rama acumula varios commits y se mergea al cerrar T4. Límite conocido: 2-opt solo reordena dentro de cada ruta, no mueve escuelas entre rutas.
- L8: T3 por writer B, parcial: código y 11 pruebas unitarias en verde (41 en total sin Docker); Excel real leído sin base: 229 PAE (212 Fiscal, 15 Fiscomisional, 2 Municipal), 81 particulares omitidas, 0 problemas. Sin verificar: Docker Desktop detenido; ni el writer ni el padre (`docker desktop start`, 4 min) lograron iniciarlo desde la shell. `osrm-routed` ya corre con `--max-table-size 500`. Pendiente de corte en 3 commits (SQL + migración + docs / puertos + importación / OSRM + caché) tras verificar.
- L9: Para no superar 400 líneas, T4 queda en el `POST` síncrono y guardar/consultar ejecuciones pasa a T5. T4 RED por módulos inexistentes; GREEN 48 pasan sin Docker (7 nuevas: caso de uso, 200, 400, 409, 503 y ruta). `ErrorFuenteMatriz` en los puertos para que la vista no dependa de OSRM.
- L10 (usuario): "dale" (abrió Docker Desktop). T3 verificado en Docker: migración aplicada (un `migrate` manual chocó con el que corre el contenedor al arrancar; no es defecto), 56 pruebas en el contenedor incluidas las de integración; importación dos veces → 229 registradas (212/15/2), 81 omitidas, 0 rechazadas, 229 filas en `institucion` (idempotente); matriz OSRM 230 × 230 en 0,93 s, 0 nulos, 2 negativos (mín. -0,5 m) recortados, 1 fila en `matriz_osrm`. Commits: esquema 185 líneas, OSRM + caché + repositorio 358, importación 376. `c5b7a5a` se enmendó porque `fabrica.py` quedó en Latin-1 al prepararlo; ahora es UTF-8.
- L11: T4 corrida real, dos `POST` con valores por defecto: 200, factible, 0 incumplimientos, 3.752,684 km, 21 rutas en 7 días, máximo 12 paradas, último servicio 15:51, 229 paradas con 229 AMIE únicos, ~28 s de cálculo y ~30 s de pared; las dos ejecuciones dan rutas idénticas. Hallazgo: Clarke-Wright + 2-opt del trabajo cancelado dio 3.474 km con 21 rutas (matriz del OSRM público, no idéntica); ACO queda ~8 % peor. Mejora candidata: búsqueda local entre rutas (relocate/swap). README documenta importación, `POST` y variables `RUTEO_DEPOSITO_*`, que ahora pasan por docker-compose.
- L12: T5 por gentle-ai-worker. RED por import (`Ejecucion` inexistente); GREEN 51 sin Docker y 61 en el contenedor (2 de integración nuevas). Tablas `ejecucion_ruteo`, `ruta_ejecucion`, `parada_ruta`, `incumplimiento_ejecucion` y funciones `fn_guardar_ejecucion_ruteo` / `fn_obtener_ejecucion_ruteo` (scripts 010–015, migración 0002). `POST` responde 201 con `id` y `Location` relativo; `GET` devuelve el mismo JSON o 404 `no existe la ejecución <id>`. Corrida real: 201, id 1, 3.752,684 km, 21 rutas, 229 paradas, 30,3 s; GET igual al POST; filas 1/21/229/0. El worker dejó entradas `git add -N` en el índice; el padre las limpió con `git reset`. Compromiso de 3FN: nombre y coordenadas de cada parada se leen de `institucion` al consultar.
- L13 (usuario): "Listo ya lo verifiqué, podemos commiter y continua" — colección de Postman commiteada en `f46c68d`; se abre T6.
- L14: T6 por gentle-ai-worker: `ruteo/dominio/busqueda_local.py` (relocate y swap con evaluación por deltas; por pasada aplica las mejoras que no tocan rutas ya cambiadas, de mayor ahorro a menor) y `ParametrosAco.busqueda_local = True`. RED por módulo inexistente; GREEN 56 sin Docker, 66 en el contenedor. Instancia real: semilla 0 de 3.752,684 a 3.521,486 km (−6,2 %), semilla 1 3.521,202, semilla 2 3.534,375; 21 rutas, 7 días, factibles; ~33–34 s (antes ~22 s). Con 120 iteraciones ~25 s y 3.541,1 / 3.521,2 / 3.590,8 km. Se mantienen 150 iteraciones. Referencia Clarke-Wright 3.474 km (otra matriz): ACO queda ~1,4 % arriba.
