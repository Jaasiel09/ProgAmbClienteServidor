# Manual Técnico — CampusOps

## 1. Roles y Control de Acceso (RBAC)
| Rol | Permisos principales |
| :--- | :--- |
| **Reportante** | Registrar incidencias (públicas o confidenciales), adjuntar evidencias, comentar y consultar sus propios tickets. |
| **Responsable** | Atender incidencias públicas y confidenciales asignadas, actualizar estado/prioridad, comentar y subir evidencias. |
| **Supervisor** | Visibilidad total (incluyendo reportes confidenciales), asignación de responsables, exportación CSV y administración de usuarios. |

## 2. Acuerdos de Nivel de Servicio (SLA)
El sistema calcula automáticamente el estado del SLA a partir de la fecha de creación y la prioridad:
* **Crítica:** 2 horas
* **Alta:** 8 horas
* **Media:** 24 horas
* **Baja:** 72 horas

## 3. Endpoints Principales (`/api/v1`)
* `POST /auth/login` — Autenticación JWT (OAuth2 Password Flow).
* `POST /auth/register` — Registro de nuevos usuarios (rol inicial `reportante`).
* `GET /incidents` — Listado paginado con filtros (`status`, `priority`, `search`).
* `POST /incidents` — Alta de incidencia con generación de folio y evento WebSocket.
* `PATCH /incidents/{id}` — Actualización de estado, prioridad o responsable.
* `GET /incidents/export/csv` — Exportación de reporte en formato CSV (UTF-8 BOM).
* `GET / POST /incidents/{id}/comments` — Seguimiento y comentarios del ticket.
* `GET /incidents/{id}/audit` — Historial inmutable de trazabilidad.
* `GET /metrics` — Indicadores de atención y tiempos promedio de resolución.
* `GET / PATCH /admin/users` — Gestión de roles y estado de cuentas (solo `supervisor`).
* `GET /health` — Verificación de estado del servicio.
