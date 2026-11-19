# Decisiones de diseño

Registro de las decisiones que cambian el comportamiento del sistema de ruteo, con su contexto, las alternativas y la evidencia, para citarlas en el documento de titulación.

## D1. Orden de programación de las rutas: mayor carga primero

- **Fecha:** 2026-11-19
- **Estado:** adoptada (rama `feat/flota`, `planificar_cronograma` en `source/code/backend/ruteo/dominio/evaluacion.py`)
- **Decidió:** el equipo del proyecto (G7)

### Contexto

Cada vehículo hace a lo sumo una ruta por día durante los `dias_habiles` del ciclo. Una escuela cuya demanda supera la capacidad del camión más grande se divide en camiones llenos más un resto (por ejemplo, 35.000 kits con un camión de 15.000 dan 15.000 + 15.000 + 5.000). Los camiones llenos salen como rutas de una sola escuela y el resto se combina con otras escuelas en una ruta compartida.

Cuando la flota no alcanza para entregar toda la demanda en el ciclo, alguien tiene que decidir qué rutas salen y cuáles quedan pendientes. Antes de esta decisión, el cronograma tomaba las rutas en el orden en que las devolvía el algoritmo de ruteo (ACO u otro), un orden sin un criterio explícito.

Ese orden desperdiciaba capacidad. Datos medidos en el stack real con la demanda de Imbabura (229 escuelas PAE, 99.933 kits):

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

Mismos escenarios, con la ACO por defecto (20 hormigas, 150 iteraciones, semilla 0):

| Escenario | Antes (A) | Después (B) | Diferencia |
|---|---|---|---|
| 1 × 2.000 kits, 1 día | 1.851 entregados (ejec. 66) | 2.000 entregados (ejec. 69) | +149 kits; la escuela 10H00120 recibe un camión lleno |
| 3 × 2.000 kits, 10 días | 55.714 entregados, 81 escuelas con pendientes (ejec. 65) | 59.698 entregados (99,5 % de la capacidad), 107 escuelas con pendientes (ejec. 70) | +3.984 kits; +26 escuelas con algo pendiente |

Este es el costo de la decisión: con flota escasa se entregan más kits, pero quedan **más escuelas** con alguna parte pendiente. Las rutas pequeñas, que reúnen escuelas con poca demanda, son las que se postergan.

### Riesgo de equidad y trabajo futuro

Las escuelas rurales pueden quedar postergadas, aunque no de forma directa: B no mira si una escuela es rural, sino la carga de su ruta. Las rutas rurales suelen ir menos cargadas (escuelas chicas, lejanas y limitadas por la hora límite de servicio). Esto todavía no está medido: el modelo de ruteo no guarda el área de la escuela.

El registro administrativo del MINEDEC (`2MINEDEC_RegistrosAdministrativos_2024-2025-Fin.csv`) tiene la columna `Área` (Rural/Urbana; en Imbabura figuran 154 instituciones rurales y 156 urbanas en todo el registro). Si se importa, se puede:

1. Reportar en cada ejecución el porcentaje de kits entregados en zona rural y en zona urbana, para comparar los algoritmos también por equidad.
2. Adoptar "B con piso de cobertura" si la métrica confirma que la zona rural queda postergada.
