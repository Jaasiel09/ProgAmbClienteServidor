# Seguridad, Modelo de Amenazas y Matriz de Permisos — CampusOps

## 1. Matriz de Roles y Permisos (RBAC + Autorización por Objeto)

| Recurso / Acción | Reportante | Responsable | Supervisor |
| :--- | :---: | :---: | :---: |
| Registrar incidencia (pública o confidencial) | Sí | Sí | Sí |
| Ver incidencias públicas | Solo propias | Todas | Todas |
| Ver incidencias confidenciales | Solo propias | Solo asignadas | Todas |
| Asignar responsable / Cambiar estado o prioridad | No | Sí (si tiene acceso) | Sí |
| Subir y descargar evidencias | Solo en tickets propios | Solo en tickets accesibles | Todos |
| Exportar reporte CSV | Solo propios | Públicos + asignados | Todos |
| Administrar usuarios y roles (`/admin/users`) | No | No | Sí |

---

## 2. Modelo de Amenazas y Controles (OWASP API Security Top 10)

| Riesgo OWASP | Escenario de Amenaza | Control Implementado en CampusOps |
| :--- | :--- | :--- |
| **API1: Broken Object Level Authorization (BOLA)** | Un usuario intenta consultar o descargar evidencias de un reporte confidencial ajeno cambiando el `id` en la URL. | Validación estricta en servidor (`_can_access_incident` / `IncidentEntity.can_be_viewed_by`) en cada endpoint de lectura, descarga, comentarios y auditoría. |
| **API2: Broken Authentication** | Uso de contraseñas débiles o tokens sin expiración. | Hashing con `bcrypt`, tokens JWT firmados (`HS256`) con expiración (`ACCESS_TOKEN_EXPIRE_MINUTES`) y validación de usuario activo (`is_active`). |
| **API3: Broken Object Property Level Authorization** | Un usuario intenta auto-asignarse rol `supervisor` al registrarse. | El endpoint `/auth/register` fuerza `role = UserRole.REPORTANTE` ignorando cualquier rol enviado en el payload. |
| **API4: Unrestricted Resource Consumption** | Carga de archivos maliciosos o excesivamente grandes. | Validación de tipo MIME permitido (`ALLOWED_MIME_TYPES`) y límite estricto de tamaño (`MAX_UPLOAD_MB = 10`). |
| **API8: Security Misconfiguration** | Exposición de secretos en el repositorio o errores internos. | Variables sensibles en `.env` (excluido en `.gitignore`), CORS restringido por entorno y manejo uniforme de errores HTTP. |
