# Borrador de trabajo: Revisión del contrato OpenAPI (Actividad 02, Unidad 2)

**Contrato:** Sistema de Préstamo de Equipos del IT Chiná (laptops y proyectores).
**Alcance:** revisión cruzada Proveedor <-> Consumidor sobre el contrato OpenAPI 3.1.2.
**Ficheros del contrato:** `openapi_v0.1.yaml`, `openapi_v0.2.yaml`, `openapi_v1.0.0.yaml` y `openapi.yaml` (copia idéntica de `openapi_v1.0.0.yaml`), todos en `unidad2/codigo/a02/`.

## 1. Lista de verificación de 11 preguntas del consumidor (Sí/No)

| # | Pregunta | Respuesta del consumidor |
|---|---|---|
| 1 | ¿Conoce la URL base de la API? | Sí |
| 2 | ¿Sabe cómo listar los equipos (GET /equipos)? | Sí |
| 3 | ¿Puede filtrar equipos por estado, por ejemplo GET /equipos?estado=disponible? | Sí |
| 4 | ¿Sabe cómo consultar un equipo concreto por su ID (GET /equipos/8)? | Sí |
| 5 | ¿Sabe cómo crear un préstamo (POST /prestamos)? | Sí |
| 6 | ¿Sabe qué JSON debe enviar en cada petición (body de los request bodies)? | Sí |
| 7 | ¿Conoce los códigos de error (404, 409, 422) y la estructura de los errores ({"error":{...}})? | Sí |
| 8 | ¿Sabe cómo se realiza una devolución o cancelación de un préstamo (PATCH /prestamos/{prestamoId})? | Sí |
| 9 | ¿Conoce las restricciones de paginación (limit/offset)? | Sí |
| 10 | ¿Sabe qué propiedades son obligatorias de cada recurso (Equipo, Prestamo)? | Sí |
| 11 | ¿Conoce el catálogo de operaciones disponible (GET/POST/PATCH/DELETE sobre /equipos y /prestamos)? | Sí |

## 2. Casos A-E construidos con el contrato (usando openapi.yaml / openapi_v1.0.0.yaml)

**Caso A: Listar equipos**
- Petición: GET /equipos (servidor `http://localhost:8000/api/v1`). Parámetros de consulta: ninguno (o `limit`/`offset`).
- Respuesta esperada: 200 con un array de `Equipo`; example `ListaEquipos` (lista con el Equipo de ejemplo).

**Caso B: Filtrar disponibles**
- Petición: GET /equipos?estado=disponible.
- Respuesta esperada: 200 con un array de `Equipo` (solo equipos con `estado` = `disponible`); el parámetro `estado` enum es `[disponible, prestado, mantenimiento]`.

**Caso C: Consultar equipo 8**
- Petición: GET /equipos/8 (parámetro path `equipoId`, integer, minimum 1).
- Respuesta esperada: 200 con un `Equipo`, o 404 con `Error` (`EQUIPO_NO_ENCONTRADO`) si no existe.

**Caso D: Crear préstamo**
- Petición: POST /prestamos con body `{"usuario_id": 1, "equipo_id": 1, "fecha_prestamo": "2026-12-17"}` (schema `PrestamoCreate`).
- Respuesta esperada: 201 con un `Prestamo`; example `Prestamo`.

**Caso E: Anticipar 409 por equipo no disponible**
- Petición: POST /prestamos con `equipo_id` de un equipo cuyo estado es `prestado` (o cualquier equipo no disponible).
- Respuesta esperada: 409 con `Error`; example `EquipoNoDisponible` (código `EQUIPO_NO_DISPONIBLE`, mensaje "El equipo no está disponible para préstamo", detalles `{"equipo_id": 1, "estado": "prestado"}`).

## 3. Bitácora de observaciones técnicas (OBS-01..OBS-06)

| ID | Elemento | Problema encontrado | Severidad | Propuesta | Clasificación del proveedor | Justificación |
|---|---|---|---|---|---|---|
| OBS-01 | Respuestas 200/201 (y de error) | No había ejemplos en las respuestas; el consumidor no podía ver el shape esperado de los 200/201 (Equipo, Prestamo) ni de los errores. | Media | Añadir examples en las respuestas 200/201 (Equipo, Prestamo) y en las de error (Error 409 EQUIPO_NO_DISPONIBLE, EQUIPO_DUPLICADO, 404, 422, etc.). | ACEPTADA | Los ejemplos documentan el contrato para el consumidor y permiten validar la implementación. |
| OBS-02 | Schema `Prestamo`, propiedad `fecha_devolucion` | No admitía null; los préstamos en estado `activo` tienen `fecha_devolucion: null`. | Alta | Permitir null: `type: [string, "null"]`, `format: date`. | ACEPTADA | Un préstamo activo no tiene fecha de devolución. |
| OBS-03 | Esquema `Error` | El esquema no describía el envoltorio `{"error": {codigo, mensaje, detalles}}`. | Alta | Definir `Error` con `required: [error]`; `error` con `required: [codigo, mensaje, detalles]`; `detalles` puede ser null, lista o objeto (oneOf). | ACEPTADA | Sin el envoltorio no hay estructura uniforme para los errores 404/409/422. |
| OBS-04 | Parámetros path (`equipoId`, `prestamoId`) y body (`PrestamoCreate`: `usuario_id`, `equipo_id`) | Faltaba la restricción `minimum: 1` en los IDs. | Media | Añadir `minimum: 1` a esos IDs. | ACEPTADA | Los IDs deben ser positivos; sin la restricción se aceptarían IDs inválidos (0, negativos). |
| OBS-05 | Parámetro query `estado` de GET /equipos | El parámetro no estaba documentado con enum; el consumidor consulta `?estado=disponible`. | Media | Añadir enum `[disponible, prestado, mantenimiento]` al parámetro `estado`. | ACEPTADA | El filtro por estado debe restringirse a los valores del dominio. |
| OBS-06 | Ruta `/prestamos/{prestamoId}/devolucion` | Propuesta de renombrar la ruta como acción. | Baja | RECHAZADA. | Las devoluciones se modelan como PATCH de estado sobre el recurso `/prestamos/{prestamoId}` (cuerpo `PrestamoPatch` con `estado: devuelto/cancelado`), manteniendo el recurso y el contrato REST; la ruta de acción `/devolucion` se elimina en v0.2. | El PATCH de estado sobre el recurso `/prestamos/{id}` es el modelo REST; la ruta de acción es redundante y rompe la noción de recurso. |

## 4. Evolución del contrato (v0.1 → v0.2 → v1.0.0)

Cambios incorporados en v0.2 (aceptación de OBS-01..OBS-05) y en v1.0.0:

- OBS-01: añadidos los examples en las respuestas 200/201 (Equipo, Prestamo) y en las respuestas de error (incluido el example del 409 `EQUIPO_NO_DISPONIBLE`).
- OBS-02: `fecha_devolucion` admite null `(type: [string, "null"], format: date)`.
- OBS-03: esquema `Error` completo con el envoltorio `{"error": {codigo, mensaje, detalles}}`.
- OBS-04: `minimum: 1` en `equipoId`, `prestamoId`, `PrestamoCreate.usuario_id` y `PrestamoCreate.equipo_id`.
- OBS-05: enum en el parámetro query `estado` de GET /equipos.
- Además (según el enunciado): `estado` enum en `EquipoUpdate` y `additionalProperties: false` en los esquemas.
- OBS-06 (RECHAZADA): se elimina la ruta `/prestamos/{prestamoId}/devolucion` y se añade `PATCH /prestamos/{prestamoId}` con body `PrestamoPatch` (estado `devuelto`/`cancelado`).
- v1.0.0: `info.version: 1.0.0`; servers `http://localhost:8000/api/v1` y `http://127.0.0.1:8000/api/v1`; `openapi.yaml` es copia idéntica de `openapi_v1.0.0.yaml`.
- Se añadió `security: []` a nivel raíz (sin seguridad) para que la regla `security-defined` del linter no reporte error en las operaciones; no altera el contrato funcional.

Características presentes en v0.1 (carencias deliberadas, corregidas en v0.2): sin examples, `fecha_devolucion` sin null, esquema `Error` incompleto, sin `minimum: 1` en IDs, sin enum en `estado` query, sin `estado` en `EquipoUpdate`, sin `additionalProperties: false`, y ruta `/prestamos/{prestamoId}/devolucion` en lugar de `PATCH /prestamos/{prestamoId}`.

## 5. Validación con Redocly CLI (resultado real)

- v1.0.0 (`openapi.yaml`): `cd /srv/neex/proyectos/TareasAngel/unidad2/codigo/a02 && npx -y @redocly/cli@latest lint openapi.yaml` → **0 errores, 5 warnings** ("Woohoo! Your API description is valid"). Warnings: `info-license`, `no-server-example.com`, `tag-description` (x2) y `operation-4xx-response` (GET /equipos solo tiene 200). Salida guardada en `unidad2/datos/a02_lint_v100.txt`.
- v0.1 (`openapi_v0.1.yaml`): mismo comando con `openapi_v0.1.yaml` → **0 errores, 5 warnings** (mismas causas). Salida guardada en `unidad2/datos/a02_lint_v01.txt`.
- Las 5 warnings de ambos lint son: `info-license`, `no-server-example.com` (los servers usan `localhost`), `tag-description` (x2) y `operation-4xx-response` (GET /equipos solo tiene 200). Son aceptables según la tarea.
- Nota: validez sintáctica ≠ buen diseño: v0.1 parsea y pasa el linter, pero tiene carencias de diseño (sin examples, `fecha_devolucion` sin null, `Error` incompleto, sin `minimum: 1`, sin enum en `estado`, ruta `/devolucion`, sin `additionalProperties`).
- Validación estructural con Python (`yaml.safe_load` + comprobaciones de contrato sobre `openapi.yaml`, `openapi_v0.1.yaml`, `openapi_v0.2.yaml`): todas las comprobaciones pasaron (paths, esquemas, enums, minimum 1, null en `fecha_devolucion`, Error con envoltorio, ejemplos, `openapi.yaml` idéntico a `openapi_v1.0.0.yaml`).
