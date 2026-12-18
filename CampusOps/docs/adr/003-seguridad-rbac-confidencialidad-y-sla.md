# ADR-003: Seguridad RBAC para Reportes Confidenciales, Trazabilidad y SLA

* **Estado:** Aceptado
* **Fecha:** 2026-11-22
* **Autores:** Equipo de Ingeniería — CampusOps
* **Contexto:** Los reportes confidenciales exigen visibilidad diferenciada entre `reportante`, `responsable` y `supervisor`, además de trazabilidad inmutable y control de Acuerdos de Nivel de Servicio (SLA).

## Decisión
1. **Autorización por objeto en servidor:** Validación en `IncidentEntity.can_be_viewed_by` y `_can_access_incident` en cada endpoint de lectura, descarga de adjuntos, comentarios y auditoría.
2. **Registro de Auditoría (`audit_logs`):** Tabla inmutable con `actor_id`, `action`, `detail` y `correlation_id`.
3. **Cálculo dinámico de SLA:** Ventanas de atención por prioridad (`Crítica: 2 h`, `Alta: 8 h`, `Media: 24 h`, `Baja: 72 h`).

## Consecuencias
* Mitigación directa de riesgos OWASP API1 (BOLA) y API3 (asignación de propiedades).
* Visibilidad inmediata de tickets vencidos o próximos a vencer en el panel operativo.
