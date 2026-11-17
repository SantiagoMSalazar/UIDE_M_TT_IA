# Base de datos

Scripts de PostgreSQL: creación del esquema y procedimientos o funciones de acceso a datos.

- Un archivo por cambio, numerado en orden de aplicación: `001_crear_<tabla>.sql`, `002_sp_<accion>_<entidad>.sql`.
- Esquema en tercera forma normal, con restricciones explícitas y nombres en español en `snake_case`.
- Los procedimientos solo acceden a datos; las reglas de negocio viven en el dominio del backend.
- El diagrama entidad-relación está en [`../docs/esquema.md`](../docs/esquema.md).
