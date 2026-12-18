# ADR-001: Adopción de Clean Architecture, FastAPI, PostgreSQL y Redis

* **Estado:** Aceptado
* **Fecha:** 2026-09-10
* **Autores:** Equipo de Ingeniería — CampusOps
* **Contexto:** Se requiere diseñar e implementar una plataforma distribuida cliente-servidor para la gestión institucional de mantenimiento e incidencias. El sistema debe soportar múltiples roles con visibilidad diferenciada (reportes confidenciales), comunicación en tiempo real para operadores, procesamiento asíncrono de notificaciones, trazabilidad inmutable, métricas de SLA y despliegue reproducible en contenedores.

---

## 1. Fuerzas y Restricciones Arquitectónicas
* **Interoperabilidad y Contrato:** La API debe contar con un contrato OpenAPI 3.1 formal y verificable.
* **Seguridad desde el Diseño:** Control de acceso por rol (RBAC) y autorización por objeto en el servidor, sin exponer datos de reportes confidenciales a usuarios no autorizados.
* **Confiabilidad y Desacoplamiento:** Las fallas en el subsistema de notificaciones no deben bloquear ni degradar el registro de incidencias.
* **Reproducibilidad:** Todo el entorno (API, Worker, Base de Datos, Cola) debe levantarse con un único comando (`docker compose up --build`).

---

## 2. Opciones Evaluadas

### A. Estilo Arquitectónico
1. **Monolito MVC tradicional:** Rápido de iniciar, pero acopla las reglas de negocio con SQLAlchemy y FastAPI, dificultando pruebas unitarias aisladas.
2. **Microservicios distribuidos:** Alta complejidad operativa (service discovery, transacciones distribuidas, latencia de red) injustificada para el volumen inicial.
3. **Monolito Modular con Clean Architecture (Elegida):** Separa `domain`, `application`, `infrastructure` y `api`. Permite probar casos de uso sin base de datos y mantiene una frontera clara para extraer servicios en el futuro si el tráfico crece.

### B. Stack Tecnológico de Backend
1. **PHP + Laravel:** Maduro, pero requiere configuración adicional para WebSockets nativos y OpenAPI 3.1.
2. **Python + FastAPI (Elegida):** Tipado estático con Pydantic v2, generación automática de OpenAPI 3.1, soporte nativo de WebSockets y ecosistema robusto para workers asíncronos.

---

## 3. Decisión
Se adopta **Clean Architecture** sobre **Python 3.12 + FastAPI**, con **PostgreSQL 16** como almacenamiento relacional principal, **Redis 7** como broker de cola para el **Worker** de notificaciones y **Docker Compose** para la orquestación de servicios.

---

## 4. Consecuencias
### Positivas
* **Testabilidad:** Los casos de uso (`GetMetricsUseCase`, `CheckIncidentAccessUseCase`) se prueban de forma determinista.
* **Trazabilidad:** Cada cambio de estado, asignación, comentario o adjunto queda registrado en `audit_logs` con `correlation_id`.
* **Resiliencia:** Si Redis no está disponible en desarrollo local, el sistema degrada de forma controlada a persistencia síncrona sin perder notificaciones.

### Negativas y Mitigación
* **Mayor número de archivos:** Requiere disciplina para mantener la dirección de dependencias (`api → infrastructure → application → domain`), mitigado mediante revisión de código y estructura de paquetes clara.
