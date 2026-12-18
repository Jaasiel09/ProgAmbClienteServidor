# Arquitectura del Sistema — CampusOps

## 1. Visión General y Clean Architecture
**CampusOps** implementa una arquitectura limpia (*Clean Architecture*) organizada en cuatro capas concéntricas, donde las dependencias apuntan estrictamente hacia el dominio:

* **Dominio (`app/domain/`):** Entidades puras (`IncidentEntity`, `ActorContext`), enumeraciones (`UserRole`, `IncidentPriority`, `IncidentStatus`) e interfaces de repositorio (`IncidentRepository`, `NotificationDispatcher`). Libre de dependencias externas.
* **Aplicación (`app/application/`):** Casos de uso (`GetMetricsUseCase`, `CheckIncidentAccessUseCase`) que encapsulan las reglas de negocio y la lógica de cálculo de métricas y acceso.
* **Infraestructura (`app/infrastructure/`, `app/models/`, `app/services/`):** Implementaciones concretas con SQLAlchemy (`SqlAlchemyIncidentRepository`), autenticación JWT, cola en Redis (`queue.py`) y gestor de conexiones WebSocket (`realtime.py`).
* **Presentación (`app/api/`, `frontend/`):** Controladores REST (FastAPI), esquemas Pydantic v2 y cliente web responsivo.

---

## 2. Diagrama C4 — Nivel 1: Contexto del Sistema (PlantUML)

```plantuml
@startuml
!theme plain
skinparam shadowing false

actor "Reportante\n(Docente / Administrativo)" as Rep
actor "Responsable\n(Técnico de Mantenimiento)" as Resp
actor "Supervisor\n(Coordinación Operativa)" as Sup

rectangle "CampusOps\n(Sistema Institucional de Mantenimiento)" as Sys {
}

Rep --> Sys : Registra incidencias, adjunta evidencias y consulta seguimiento
Resp --> Sys : Atiende tickets asignados, actualiza estados y recibe alertas en vivo
Sup --> Sys : Supervisa SLA, asigna responsables, audita reportes confidenciales y exporta CSV
@enduml
```

---

## 3. Diagrama C4 — Nivel 2: Contenedores (PlantUML)

```plantuml
@startuml
!theme plain
skinparam shadowing false

actor "Usuarios Institucionales" as User

package "CampusOps (Docker Compose)" {
  component "Cliente Web SPA\n(HTML5 + Tailwind + Chart.js + ES6)" as Web
  component "API REST & WebSockets\n(Python 3.12 + FastAPI + Uvicorn)" as API
  component "Worker de Notificaciones\n(Python Worker + Idempotencia)" as Worker
  database "PostgreSQL 16\n(Persistencia Relacional)" as DB
  queue "Redis 7\n(Cola de Mensajes)" as Redis
  folder "Volumen de Evidencias\n(/app/uploads)" as Storage
}

User --> Web : HTTPS / WSS
Web --> API : REST JSON (JWT) + WebSocket (/ws/incidents)
API --> DB : SQLAlchemy ORM (Transacciones)
API --> Storage : Lectura/Escritura controlada de adjuntos
API --> Redis : RPUSH notifications:queue
Worker --> Redis : BLPOP notifications:queue
Worker --> DB : Persiste Notification (event_id único)
@enduml
```

---

## 4. Modelo de Datos — Diagrama Entidad-Relación (PlantUML)

```plantuml
@startuml
!theme plain
skinparam shadowing false
hide circle

entity "users" as users {
  * id : INTEGER <<PK>>
  --
  * email : VARCHAR(120) <<UNIQUE>>
  * full_name : VARCHAR(120)
  * department : VARCHAR(100)
  * role : ENUM(reportante, responsable, supervisor)
  * hashed_password : VARCHAR(255)
  * is_active : BOOLEAN
  * created_at : TIMESTAMP
}

entity "incidents" as incidents {
  * id : INTEGER <<PK>>
  --
  * folio : VARCHAR(30) <<UNIQUE>>
  * title : VARCHAR(200)
  * description : TEXT
  * category : VARCHAR(80)
  * location : VARCHAR(150)
  * priority : ENUM(baja, media, alta, critica)
  * status : ENUM(abierta, en_progreso, resuelta, cerrada)
  * is_confidential : BOOLEAN
  * reporter_id : INTEGER <<FK>>
  assignee_id : INTEGER <<FK>>
  * created_at : TIMESTAMP
  resolved_at : TIMESTAMP
}

entity "incident_comments" as comments {
  * id : INTEGER <<PK>>
  --
  * incident_id : INTEGER <<FK>>
  * author_id : INTEGER <<FK>>
  * content : TEXT
  * created_at : TIMESTAMP
}

entity "attachments" as attachments {
  * id : INTEGER <<PK>>
  --
  * incident_id : INTEGER <<FK>>
  * uploaded_by_id : INTEGER <<FK>>
  * original_filename : VARCHAR(255)
  * stored_filename : VARCHAR(255)
  * content_type : VARCHAR(100)
  * size_bytes : INTEGER
}

entity "audit_logs" as audit {
  * id : INTEGER <<PK>>
  --
  * incident_id : INTEGER <<FK>>
  * actor_id : INTEGER <<FK>>
  * action : VARCHAR(80)
  * detail : TEXT
  correlation_id : VARCHAR(64)
  * created_at : TIMESTAMP
}

entity "notifications" as notif {
  * id : INTEGER <<PK>>
  --
  * event_id : VARCHAR(64) <<UNIQUE>>
  * recipient_id : INTEGER <<FK>>
  incident_id : INTEGER <<FK>>
  * title : VARCHAR(200)
  * message : TEXT
  * is_read : BOOLEAN
}

users ||--o{ incidents : "reporta / atiende"
incidents ||--o{ comments : "contiene"
incidents ||--o{ attachments : "respalda"
incidents ||--o{ audit : "registra"
users ||--o{ notif : "recibe"
@enduml
```

---

## 5. Diagrama de Secuencia: Alta, Tiempo Real y Worker (PlantUML)

```plantuml
@startuml
!theme plain
skinparam shadowing false

actor Reportante
participant "Cliente Web" as Web
participant "API FastAPI" as API
database "PostgreSQL" as DB
queue "Redis" as Redis
participant "Worker" as Worker
participant "Operadores (WS)" as WS

Reportante -> Web : Envía formulario de incidencia
Web -> API : POST /api/v1/incidents (Bearer JWT)
API -> DB : BEGIN; INSERT Incident + AuditLog; COMMIT
API -> Redis : RPUSH notifications:queue {event_id, ...}
API -> WS : Broadcast incident.created (filtrado por RBAC)
API --> Web : 201 Created (Folio, SLA calculado)

loop Consumo asíncrono
  Worker -> Redis : BLPOP notifications:queue
  Worker -> DB : SELECT Notification WHERE event_id = ?
  alt No existe (Idempotencia)
    Worker -> DB : INSERT Notification
  else Duplicado
    Worker -> Worker : Omite procesamiento
  end
end
@enduml
```

---

## 6. Matriz de Decisión de Protocolos

| Flujo de Comunicación | Protocolo Elegido | Dirección | Latencia Requerida | Justificación Técnica y Riesgo Mitigado |
| :--- | :--- | :--- | :--- | :--- |
| Gestión CRUD de tickets, usuarios y métricas | **HTTP/REST + JSON (OpenAPI 3.1)** | Petición / Respuesta | Media (100–500 ms) | Estándar interoperable, cacheable, fácil de probar y documentar mediante contrato OpenAPI. |
| Centro de Incidencias (altas y cambios en vivo) | **WebSocket (`/ws/incidents`)** | Bidireccional / Push | Baja (< 100 ms) | Evita el sondeo periódico (*polling*), reduciendo carga en red y manteniendo sincronizados a los operadores. |
| Procesamiento de notificaciones | **Cola Redis + Worker** | Asíncrona (Pub/Sub) | Tolerante (1–5 s) | Desacopla el envío de notificaciones del ciclo HTTP; soporta reintentos e idempotencia ante fallos. |
| Carga/descarga de evidencias | **HTTP Multipart / FileResponse** | Petición / Respuesta | Media | Permite validar MIME, tamaño máximo (10 MB) y autorización por objeto antes de servir el archivo. |
