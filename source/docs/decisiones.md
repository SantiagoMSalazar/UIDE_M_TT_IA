# Decisiones de diseño

Registro de las decisiones que cambian el comportamiento del sistema de ruteo, con su contexto, las alternativas y la evidencia, para citarlas en el documento de titulación.

## D1. Orden de programación de las rutas: mayor carga primero

- **Fecha:** 2026-11-19
- **Estado:** adoptada (rama `feat/flota`, `planificar_cronograma` en `source/code/backend/ruteo/dominio/evaluacion.py`)
- **Decidió:** el equipo del proyecto (G7)

### Contexto

Cada vehículo hace a lo sumo una ruta por día durante los `dias_habiles` del ciclo. Una escuela cuya demanda supera la capacidad del camión más grande se divide en camiones llenos más un resto (por ejemplo, 35.000 kits con un camión de 15.000 dan 15.000 + 15.000 + 5.000). Los camiones llenos salen como rutas de una sola escuela y el resto se combina con otras escuelas en una ruta compartida.

Cuando la flota no alcanza para entregar toda la demanda en el ciclo, alguien tiene que decidir qué rutas salen y cuáles quedan pendientes. Antes de esta decisión, el cronograma tomaba las rutas en el orden en que las devolvía el algoritmo de ruteo (ACO u otro), un orden sin un criterio explícito.

Ese orden desperdiciaba capacidad. Datos medidos en el stack real con la demanda de Imbabura (229 escuelas PAE, 99.933 kits), saliendo de una bodega en Otavalo:

| Escenario | Ejecución | Kits entregados | Kits pendientes | Escuelas con pendientes |
|---|---|---|---|---|
| 1 vehículo de 2.000 kits, 1 día | 66 | 1.851 | 98.082 | 224 |
| 3 vehículos de 2.000 kits, 10 días (capacidad del ciclo: 60.000) | 65 | 55.714 | 44.219 | 81 |

En la ejecución 66 salió la ruta compartida con el resto de la Unidad Educativa Ibarra (10H00120): esa escuela recibió 127 kits y quedaron pendientes sus camiones llenos (4.000 kits).

Cuando la flota alcanza, como en la ejecución 67 (15.000 + 9.000 + 6.500 kits, 99.933 entregados en 6 días), el orden solo decide qué día recibe cada escuela.

### Alternativas consideradas

| Alternativa | Qué se programa primero | A favor | En contra |
|---|---|---|---|
| A. Orden del algoritmo (anterior) | El orden en que el algoritmo devuelve las rutas | No requiere cambios | Es arbitrario: no hay un criterio defendible y desperdicia capacidad |
| **B. Mayor carga primero** | Las rutas con más kits | Entrega la mayor cantidad de kits con la misma flota; es simple de medir y explicar; completa primero las escuelas grandes | Las rutas poco cargadas, que pueden ser las de escuelas pequeñas y alejadas, quedan para los últimos días o pendientes |
| C. Escuelas completas primero | Lo que deja más escuelas totalmente atendidas | Favorece la equidad: más escuelas reciben toda su demanda | Entrega menos kits en total; una escuela grande puede quedar entera para después |
| B con piso de cobertura | Primero una entrega para cada escuela; después, mayor carga | Ninguna escuela queda en cero por estar alejada | Más complejo; entrega algo menos que B cuando la flota es escasa |

### Decisión

Se adopta **B, mayor carga primero**. Al elegir qué rutas entran en los turnos (vehículo × día), el cronograma toma primero las de mayor carga; a igual carga respeta el orden del algoritmo. Al ubicarlas en días y vehículos, primero va la clase de capacidad mayor y, dentro de cada clase, la ruta de mayor carga, así que las rutas más cargadas también salen los primeros días.

Justificación: el objetivo del PAE es que los kits lleguen a la mayor cantidad de estudiantes (1 kit por estudiante). "Kits entregados con la misma flota" es una métrica directa y comparable entre algoritmos.

### Consecuencias medidas

Comparación directa en el stack real: mismo proveedor, misma bodega (Ibarra, salida 07:00), misma demanda y ACO por defecto (20 hormigas, 150 iteraciones, semilla 0). Solo cambia el criterio del cronograma. Las cifras de B se repitieron en dos corridas (ejecuciones 69/70 y 73/74) con resultados idénticos.

| Escenario | A, orden del algoritmo | B, mayor carga primero | Diferencia |
|---|---|---|---|
| 1 × 2.000 kits, 1 día | 1.910 entregados; 227 escuelas con pendientes (ejec. 71) | 2.000 entregados; 229 escuelas con pendientes (ejec. 73) | +90 kits; 2 escuelas más con algo pendiente |
| 3 × 2.000 kits, 10 días (capacidad 60.000) | 57.297 entregados (95,5 %); 121 escuelas con pendientes (ejec. 72) | 59.698 entregados (99,5 %); 107 escuelas con pendientes (ejec. 74) | +2.401 kits; 14 escuelas menos con pendientes |

Con una flota muy escasa (un solo viaje), B elige un camión lleno para una sola escuela y deja algo pendiente en todas las demás. Con una flota escasa pero de varios días, B entrega más kits y además deja menos escuelas con pendientes: completar primero los camiones llenos de las escuelas grandes libera turnos que antes se repartían de forma arbitraria.

La evaluación de la ACO también usa el cronograma (`evaluar`), así que el criterio puede cambiar las rutas que el algoritmo elige, y no solo su orden. Por eso la comparación se hizo corriendo el sistema completo con cada criterio.

### Riesgo de equidad y trabajo futuro

Las escuelas rurales pueden quedar postergadas, aunque no de forma directa: B no mira si una escuela es rural, sino la carga de su ruta. Las rutas rurales suelen ir menos cargadas (escuelas chicas, lejanas y limitadas por la hora límite de servicio). Esto todavía no está medido: el modelo de ruteo no guarda el área de la escuela.

El registro administrativo del MINEDEC (`2MINEDEC_RegistrosAdministrativos_2024-2025-Fin.csv`) tiene la columna `Área` (Rural/Urbana; en Imbabura figuran 154 instituciones rurales y 156 urbanas en todo el registro). Si se importa, se puede:

1. Reportar en cada ejecución el porcentaje de kits entregados en zona rural y en zona urbana, para comparar los algoritmos también por equidad.
2. Adoptar "B con piso de cobertura" si la métrica confirma que la zona rural queda postergada.

## D2. Wilcoxon unilateral en la comparación de algoritmos

- **Fecha:** 2026-11-19
- **Estado:** adoptada (rama `feat/comparacion-b1`, `contrastes_aco` en `source/code/backend/ruteo/aplicacion/comparar_algoritmos.py`)
- **Decidió:** el equipo del proyecto (G7)

### Contexto

La pantalla B1 contrasta ACO con cada uno de los otros algoritmos usando la prueba de Wilcoxon: pareada por semilla con GWO y de una muestra frente al valor de Clarke-Wright y de OR-Tools. La primera versión de la API usaba la prueba bilateral, mientras que el comando de consola ya usaba la unilateral.

Con pocas corridas, la prueba bilateral no puede llegar a ser significativa. Con 5 corridas, el p exacto más chico posible es 2/32 = 0,0625 > 0,05. En la comparación real de 5 semillas, ACO fue más corto que GWO, Clarke-Wright y OR-Tools en todas las corridas, pero B1 no declaraba mejor a ningún algoritmo, y la consola sí lo hacía.

### Alternativas

| Alternativa | A favor | En contra |
|---|---|---|
| Bilateral, exigiendo 30 corridas | Prueba más conservadora | Con menos de 6 corridas nunca es significativa; la consola y la API darían conclusiones distintas |
| **Unilateral (H1: ACO menor)** | Responde a la hipótesis del trabajo ("ACO encuentra rutas más cortas"); coincide con el comando; con 5 corridas el p mínimo es 1/32 = 0,03125 | Solo puede concluir que ACO es mejor, no que otro algoritmo lo supere; ese caso se ve en la brecha y en Friedman |

### Decisión

Se adopta la prueba **unilateral con H1: la distancia de ACO es menor**, α = 0,05, en la API y en la consola. `mejor` vale `"aco"` si p < 0,05 y `null` en otro caso. La hipótesis tiene una dirección fijada de antemano, que es la pregunta de la tesis, así que la prueba unilateral es la adecuada. La dirección no se elige mirando los datos.

## D3. OR-Tools se corre una sola vez por comparación

- **Fecha:** 2026-11-19
- **Estado:** adoptada; es una limitación documentada

### Contexto

La comparación trata a Clarke-Wright y a OR-Tools como deterministas: los corre una sola vez y repite su valor en cada semilla para Friedman y para Wilcoxon. Clarke-Wright sí es determinista. OR-Tools, en cambio, busca con un límite de 60 s (`ORTOOLS_LIMITE_SEGUNDOS`), y su resultado depende de cuánto avanza en ese tiempo: dio 3.667,7 km en una comparación y 3.660,0 km en otra, con la misma instancia.

### Decisión

OR-Tools se sigue corriendo una vez por comparación. Correrlo en cada semilla agregaría 60 s por corrida, unos 30 minutos más en una comparación de 30 corridas, y su variación observada (0,2 %) es mucho menor que la diferencia con ACO (unos 7 %).

### Consecuencias

En B1, OR-Tools aparece sin σ y como "determinista". En el documento de titulación debe aclararse que su valor corresponde a una única búsqueda con límite de tiempo y que puede variar levemente entre comparaciones. Si se necesitara medir esa variación, la opción es correrlo en cada semilla, con una semilla de búsqueda distinta en cada una.

## D4. Horario de visita a las escuelas: la ruta sale más tarde de la bodega

- **Fecha:** 2026-11-19
- **Estado:** adoptada (rama `feat/ventana-horaria`, `salida_ruta_s` y `fines_de_servicio_s` en `source/code/backend/ruteo/dominio/evaluacion.py`)
- **Decidió:** el equipo del proyecto (G7), a pedido del usuario

### Contexto

Hasta ahora una ruta salía de la bodega a su hora de apertura (`hora_salida_s`, 07:00 por defecto) y la única restricción de horario era que el servicio de cada escuela terminara a las 16:00 o antes. Si la bodega abría a las 04:00, el vehículo llegaba a las escuelas de madrugada, cuando nadie puede recibir los kits.

El usuario pidió que cada visita a una escuela empiece a las 07:30 o después y termine a las 16:00 o antes. La bodega puede abrir antes: si abre a las 04:00, el vehículo puede salir a tiempo para llegar a las 07:30, pero no puede llegar antes.

### Alternativas

| Alternativa | A favor | En contra |
|---|---|---|
| A. Esperar en la escuela hasta las 07:30 | Es la ventana de tiempo clásica del VRPTW | El vehículo y el conductor quedan parados frente a la escuela; ninguna escuela gana nada con esa espera |
| **B. Salir más tarde de la bodega** | El vehículo llega justo al inicio y no espera en la calle; es la opción que eligió el usuario | Cada ruta tiene su propia hora de salida, que hay que calcular e informar |

### Decisión

Se adopta **B**. Cada ruta sale a `max(hora_salida, hora_inicio_visita − viaje de la bodega a su primera escuela)`: nunca antes de la apertura de la bodega y, si así llegara antes del inicio, justo a tiempo para llegar a las 07:30. Entre escuelas no hay esperas: los horarios se acumulan como antes (viaje + 20 minutos de servicio). Si la bodega abre tarde y el vehículo llega después del inicio, no pasa nada, porque la regla solo impone un mínimo. Una ruta es factible si el servicio de cada escuela termina a la hora de fin del horario (`hora_limite_servicio_s`, 16:00) o antes; el regreso a la bodega no cuenta.

Todos los motores usan la misma regla de factibilidad: ACO (construcción, búsqueda local, 2-opt y Split), Clarke-Wright, GWO, OR-Tools (salida libre desde la hora de la bodega, mínimo de llegada en cada escuela y sin holgura entre nodos), `evaluar` y `programar`. Con un inicio igual o anterior a la llegada de cada ruta a su primera escuela, los resultados son idénticos a los de antes.

### Consecuencias

Cada ruta tiene menos horas útiles: con la bodega abierta a las 07:00 y una primera escuela a 10 minutos, la jornada efectiva pasa de 07:10–16:00 a 07:30–16:00. Puede haber más rutas para la misma demanda y, con una flota escasa, más kits pendientes. Las ejecuciones y comparaciones guardadas antes de este cambio no se recalculan: conservan los horarios con los que se calcularon.
