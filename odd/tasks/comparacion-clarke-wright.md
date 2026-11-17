# Comparación ACO contra Clarke-Wright en la misma matriz

Rama `feat/comparacion-clarke-wright`. Agrega Clarke-Wright + 2-opt al dominio de `ruteo` como línea base y un comando que corre ambos algoritmos sobre la misma instancia (229 escuelas, matriz del OSRM local guardada en PostgreSQL).
Fuera de alcance: GWO, OR-Tools y cambios en la API REST. Las pruebas estadísticas entraron con T3 (L3).

## Specs

- S1: "Mergemos y luego comparamos" — comparar ACO con Clarke-Wright sobre la misma matriz local, porque la cifra anterior de 3.474 km salió del OSRM público.
- S2: Clarke-Wright paralelo con ahorros s(i,j) = d(0,i) + d(j,0) − d(i,j) para la matriz asimétrica, desempate determinista por AMIE, seguido de 2-opt intra-ruta. Respeta las mismas restricciones de S6 de `odd/tasks/motor-ruteo-aco.md` (Q, hora límite, cada escuela una vez; el regreso no cuenta) y lo valida el mismo `evaluar`.
- S3: Comando `python manage.py comparar_algoritmos` que imprime, para Clarke-Wright y para ACO con varias semillas (por defecto 0 a 4), distancia (km), rutas, días, factibilidad y tiempo, más la mejor y la media de ACO y la brecha porcentual de ACO contra Clarke-Wright.
- S5: "Hgamos la comparativa antes de mergear" — protocolo de la tesis (`pae-algorithm-comparison.md`): ACO con 30 semillas (0–29) frente al valor determinista de Clarke-Wright; reportar mejor, media, mediana, desviación estándar, IQR, peor, tiempo y brecha %; prueba de Wilcoxon de una muestra (ACO contra el valor de Clarke-Wright, α = 0,05); resultados exportables a CSV para la tesis.
- S4: Mismo estilo que el resto del backend: hexagonal, español y docstring de una línea encima de cada función sin comentarios dentro (DIRECTRICES).

## Tasks

| ID | Specs | Tarea | Ruta | Estado | Commit |
|---|---|---|---|---|---|
| T1 | S2, S4 | Clarke-Wright + 2-opt en `ruteo/dominio`, con pruebas | gentle-ai-worker (context backstop) | [x] | ver L2 |
| T3 | S4, S5 | Estadísticas y Wilcoxon en `comparar_algoritmos` (`--corridas`, `--csv`), corrida real de 30 semillas | gentle-ai-worker (context backstop) | [x] | ver L4 |
| T2 | S1, S3, S4 | Comando `comparar_algoritmos` y corrida real | mismo worker | [x] | ver L2 |

## Log

- L1 (usuario): "Mergemos y luego comparamos" — `feat/motor-ruteo-aco` mergeada en `main` (`f314980`); 56 pruebas sin Docker y 66 en el contenedor pasan tras el merge.
- L2: T1 y T2 por gentle-ai-worker. RED por módulos inexistentes; GREEN 66 sin Docker y 76 en el contenedor. 2-opt movido sin cambios a `dos_opt.py` (hash de ACO con semilla fija idéntico antes y después); `armar_instancia()` compartida por `EjecutarRuteo` y `CompararAlgoritmos`. Clarke-Wright solo une con ahorro > 0. Corrida real (matriz local): Clarke-Wright 3.672,850 km, 21 rutas, 7 días, 0,07 s; ACO semillas 0–4: 3.521,486 / 3.521,202 / 3.534,375 / 3.531,335 / 3.551,793 km, 21 rutas, 7 días, 27–31 s, todas factibles. ACO mejor −4,13 % y media −3,83 % frente a Clarke-Wright. La cifra previa de 3.474 km de Clarke-Wright salió de otra implementación y del OSRM público, así que no es comparable.
- L3 (usuario): "Hgamos la comparativa antes de mergear" — se abre T3.
- L4: T3 por gentle-ai-worker. `resumir()` en la capa de aplicación; `--corridas`, `--csv`; dependencia `scipy`; `source/code/backend/resultados/` ignorado por Git. RED por import y luego 7 fallos de comando; GREEN 75 sin Docker y 85 en el contenedor (imagen reconstruida). Corrida real de 30 semillas: Clarke-Wright 3.672,850 km; ACO mejor 3.462,019 (−5,74 %), media 3.524,859 (−4,03 %), mediana 3.525,021 (−4,02 %), peor 3.556,014, desviación estándar 22,675, IQR 27,402, tiempo medio 26,74 s; 30/30 factibles (semilla 9 con 20 rutas, semilla 14 con 22 rutas y 8 días). Wilcoxon de una muestra (ACO < Clarke-Wright): estadístico 0,0, p = 9,313e-10 → ACO significativamente menor. CSV con 32 líneas.
- L5: Riesgo ítem 5 (dependencia `scipy`): assess de RDD con escalamiento pidió verificador independiente. gentle-ai-verify: todo en verde (S1–S5 y ítem 5): `uv lock --check` OK, la imagen instala scipy 1.18.1, 75/85 pruebas, recálculo propio de estadísticas y Wilcoxon con 3 semillas coincide, CSV ignorado por Git. Única observación: este encabezado decía que las pruebas estadísticas estaban fuera de alcance; corregido.
