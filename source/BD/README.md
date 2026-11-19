# Base de datos

Scripts de PostgreSQL: creación del esquema y procedimientos o funciones de acceso a datos.

- Un archivo por cambio, numerado en orden de aplicación: `001_crear_<tabla>.sql`, `00N_fn_<accion>_<entidad>.sql`.
- Se aplican con `python manage.py migrate`: cada migración del backend lee sus scripts de esta carpeta (en Docker se monta en `/bd`).
- Esquema en tercera forma normal, con restricciones explícitas y nombres en español en `snake_case`.
- Los procedimientos solo acceden a datos; las reglas de negocio viven en el dominio del backend.
- `datos/` guarda las fuentes que se importan, por ejemplo `python manage.py importar_instituciones /bd/datos/dataset_final.xlsx` (el Excel por defecto, `source/BD/datos/dataset_final.xlsx`).
- El diagrama entidad-relación está en [`../docs/esquema.md`](../docs/esquema.md).
