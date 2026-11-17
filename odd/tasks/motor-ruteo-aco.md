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

## Tasks

| ID | Specs | Tarea | Ruta | Estado | Commit |
|---|---|---|---|---|---|
| T1 | S2, S5, S6, S7 | Dominio: `Escuela`, `Escenario`, `Instancia`, evaluador de factibilidad y cronograma por días; pruebas | Inline (define los contratos) | [ ] | |
| T2 | S2, S5, S6, S8 | ACO MMAS + 2-opt en el dominio, construcción factible por Q y ventana; pruebas | Writer A (paralelo con T3) | [ ] | |
| T3 | S3, S4, S5, S6 | Esquema y funciones en `source/BD/`, importación de instituciones desde Excel, adaptador OSRM `table` con caché en PostgreSQL; pruebas | Writer B (paralelo con T2) | [ ] | |
| T4 | S1, S2, S7 | Caso de uso de ejecución, API REST (ejecutar y consultar) y corrida real con las 229 escuelas en Docker | Inline | [ ] | |

## Log

- L1 (usuario): "vamos con el motor de ruteo en el backend, Django no se ajusta a la arquitectura hexgonal?"
- L2 (usuario): "Dale, arranquemos, está bien solo ACO para iniciar"
- L3: Decisión: la ejecución es síncrona en este corte (POST que corre ACO con un presupuesto de iteraciones acotado y guarda el resultado). Una cola asíncrona se evalúa si el tiempo de respuesta lo exige.
- L4: Memoria Engram no disponible en esta sesión; el espejo `odd/motor-ruteo-aco/tasks` no se crea.
