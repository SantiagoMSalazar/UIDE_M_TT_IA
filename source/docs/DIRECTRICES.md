# Directrices de desarrollo

Aplican a todo el código de la plataforma de ruteo PAE. Si algo no encaja, se discute antes de escribir código.

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| `source/BD/` | Scripts de creación de la base de datos y procedimientos almacenados |
| `source/docs/` | Documentación, diagramas y estas directrices |
| `source/code/` | Proyecto: backend, frontend, OSRM y Docker Compose |

## Principios

- **Menos código es mejor.** Nada especulativo: ni capas vacías, ni abstracciones sin un segundo uso, ni dependencias innecesarias.
- **SOLID y arquitectura hexagonal.** Las reglas de negocio viven en el dominio; la infraestructura son adaptadores intercambiables.
- **Todo en español:** identificadores, mensajes, pruebas, commits y documentación.
- **Documentación de funciones:** cada función lleva arriba una descripción breve de qué hace (docstring en Python, `/** */` en TypeScript). Prohibido comentar dentro del cuerpo de las funciones.

## Flujo de trabajo

- **Una rama por feature:** `feat/<nombre>`. Al terminar se mergea a `main`, con aprobación del responsable.
- **Commits convencionales** (`feat:`, `fix:`, `build:`, `docs:`, `test:`, `refactor:`), sin atribuciones a herramientas de IA.
- **Máximo 400 líneas por commit.** Toda excepción se aprueba antes de commitear. Los archivos generados (`uv.lock`, `package-lock.json`) no cuentan.
- **Pruebas primero** cuando hay comportamiento comprobable: se ve fallar la prueba y después se implementa.

## Base de datos

- **PostgreSQL** es la única base de datos.
- **Esquema relacional claro y normalizado** (tercera forma normal): claves primarias, foráneas, restricciones `UNIQUE`, `CHECK` y `NOT NULL` explícitas, y nombres en español y en `snake_case`. El diagrama entidad-relación se mantiene en `source/docs/esquema.md`.
- **Acceso a datos mediante procedimientos y funciones almacenadas.** Sus scripts y los de creación del esquema viven en `source/BD/`, numerados en orden de aplicación. Los repositorios, que son los adaptadores, los invocan.
- **Los procedimientos solo acceden a datos.** Las reglas de negocio quedan en el dominio, en Python.
- **El ORM de Django se puede usar como apoyo:** para declarar el esquema, generar las migraciones y la autenticación.

## Backend (Django)

```
source/code/backend/<modulo>/
  dominio/          entidades y reglas puras, sin Django
  aplicacion/       casos de uso y puertos
  infraestructura/  adaptadores (repositorios, OSRM, ECU 911) y raíz de composición
  presentacion/     API REST
```

- Un módulo por capacidad de negocio (arquitectura que "grita" el dominio).
- Las pruebas van en `source/code/backend/pruebas/<modulo>/prueba_*.py`. Las que necesitan servicios reales se marcan `@pytest.mark.integracion`.

## Frontend (Angular)

- **Arquitectura limpia con atomic design:**

```
source/code/frontend/src/app/
  dominio/          modelos y reglas de la vista
  aplicacion/       casos de uso y puertos
  infraestructura/  clientes HTTP (adaptadores)
  presentacion/
    atomos/  moleculas/  organismos/  plantillas/  paginas/
```

- **Cada componente tiene un `.html` y un `.ts`;** el `.spec.ts` solo cuando haga falta. Sin plantillas en línea.
- Los estilos van en hojas globales.
