# CampusOps — Sistema Institucional de Gestión de Mantenimiento e Incidencias

Plataforma distribuida cliente-servidor para la gestión integral de mesa de ayuda, centro de incidencias en tiempo real, reportes confidenciales con control de acceso por rol (RBAC), evidencias adjuntas, trazabilidad, cumplimiento de SLA y métricas de atención.

## Características Principales
* **Mesa de Ayuda:** Registro, asignación, seguimiento por comentarios, evidencias adjuntas y exportación a CSV.
* **Centro de Incidencias en Tiempo Real:** Transmisión de altas y actualizaciones vía WebSockets respetando la visibilidad por rol.
* **Reportes Confidenciales:** Acceso restringido exclusivamente a reportante, responsable asignado y supervisor.
* **Procesamiento Asíncrono:** Worker dedicado con Redis e idempotencia por `event_id` para notificaciones.
* **Observabilidad y Seguridad:** Autenticación JWT, `X-Correlation-ID`, logs estructurados en JSON, endpoint `/health` y documentación OpenAPI 3.1.

## Documentación Técnica
* [Arquitectura, Diagramas C4/ERD/Secuencia y Matriz de Protocolos](docs/arquitectura.md)
* [ADR-001: Clean Architecture y Stack Tecnológico](docs/adr/001-arquitectura-clean-y-stack.md)
* [Seguridad, Modelo de Amenazas y Matriz RBAC](docs/seguridad-y-amenazas.md)
* [Manual Técnico y Endpoints](docs/manual-tecnico.md)

## Ejecución con Docker Compose
```bash
cp .env.example .env
docker compose up --build
```
* **Aplicación Web:** http://localhost:8000
* **Documentación OpenAPI:** http://localhost:8000/docs
* **Health Check:** http://localhost:8000/health

## Ejecución Local
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Pruebas Automatizadas
```bash
cd backend
pytest -v
```
