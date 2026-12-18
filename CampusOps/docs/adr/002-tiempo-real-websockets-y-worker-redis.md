# ADR-002: Comunicación en Tiempo Real con WebSockets y Worker Asíncrono en Redis

* **Estado:** Aceptado
* **Fecha:** 2026-10-28
* **Autores:** Equipo de Ingeniería — CampusOps
* **Contexto:** El Centro de Incidencias requiere notificar altas, asignaciones y cambios de prioridad a los operadores conectados sin recurrir al sondeo periódico (*polling*), además de procesar notificaciones persistentes sin bloquear la respuesta HTTP.

## Decisión
1. **WebSockets nativos en FastAPI (`/ws/incidents`):** Autenticados mediante token JWT en *handshake* y filtrados por rol para respetar la confidencialidad.
2. **Cola Redis + Worker dedicado (`app/worker.py`):** Desacopla la persistencia de notificaciones usando `RPUSH`/`BLPOP` e idempotencia mediante `event_id` único.

## Consecuencias
* Latencia menor a 100 ms en actualizaciones para operadores conectados.
* Tolerancia a fallos: si Redis no está disponible en desarrollo local, el servicio degrada de forma controlada a escritura síncrona.
