# Préstamos + Inventario en contenedores (Unidad 5 · Práctica 01)

Solución de dos servicios FastAPI empaquetados con un `Dockerfile` multietapa
(etapas `base`, `inventory` y `loans`), ejecutada con un solo comando de Docker
Compose sobre una red interna.

## Arquitectura

```
Cliente (navegador / Swagger UI)
        │  http://127.0.0.1:<HOST_PORT>
        ▼
   [ loans :8000 ]  ──http://inventory:8000──►  [ inventory :8000 ]
   (único puerto publicado)                    (sin puerto público)
        └────────────── red interna de Compose: interna ─────────────┘
```

- `loans.py` publica `GET /health` y `GET /prestamos/{equipo_id}/validar`.
  Valida contra Inventario con `httpx.AsyncClient(timeout=2)`.
- `inventory.py` publica `GET /health` y `GET /equipos/{equipo_id}`:
  `1` disponible, `2` no disponible, `3` disponible (actividad integradora),
  cualquier otro → `404`.
- `loans.py` propaga el `404` del inventario y responde `503` si Inventario no
  está disponible o falla.

## Estructura

| Archivo | Función |
|---|---|
| `inventory.py` | Servicio de Inventario (catálogo de equipos) |
| `loans.py` | Servicio de Préstamos (valida contra Inventario) |
| `requirements.txt` | Dependencias fijadas (FastAPI, Uvicorn, HTTPX) |
| `Dockerfile` | Multietapa `base` → `inventory` / `loans`, `USER appuser` (UID 10001) |
| `.dockerignore` | Excluye `.git`, `.env`, logs, tests y caches del contexto |
| `compose.yaml` | `name: prestamos-lab`, healthchecks, `depends_on: service_healthy`, puerto publicado solo en `loans` |
| `.env` | `PYTHON_BASE` con digest de `python:3.12-slim` y `HOST_PORT` |
| `test_disponibilidad.py` | Prueba de disponibilidad (actividad integradora) |

## Uso

```bash
docker compose config --quiet                 # E01: validar sintaxis/interpolación
docker compose up --build --wait --wait-timeout 120   # E02: arranque y espera healthy
docker compose ps                             # 2 servicios healthy
docker compose images                         # imágenes y Image ID
docker compose logs --tail 30
curl http://127.0.0.1:8070/prestamos/1/validar   # 200 puede_prestarse=true
curl http://127.0.0.1:8070/prestamos/2/validar   # 200 puede_prestarse=false
curl http://127.0.0.1:8070/prestamos/99/validar  # 404
docker compose stop inventory                 # E05: loans responde 503
docker compose up --build --wait --wait-timeout 120   # E06: recuperación -> 200
docker compose build --no-cache               # E07: reconstrucción sin caché
docker compose down                           # detener la pila
```

> **Puerto:** en la guía el puerto publicado es `127.0.0.1:8000:8000`. En este
> equipo el 8000 lo ocupa Portainer, por lo que `compose.yaml` usa
> `127.0.0.1:${HOST_PORT:-8000}:8000` y `.env` fija `HOST_PORT=8070`. El valor
> por defecto (sin `.env`) sigue siendo 8000.

## Imagen base fijada por digest (E08)

| Componente | Valor |
|---|---|
| `PYTHON_BASE` | `python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` |
| Python en la imagen | 3.12.16 (Linux amd64) |
| FastAPI / Uvicorn / HTTPX | 0.168.1 / 0.58.0 / 0.29.0 |
| Usuario de ejecución | `appuser` UID 10001 |

## Prueba de disponibilidad (actividad integradora)

```bash
PYTHONPATH=../../.pylibs python3 -m pytest -q test_disponibilidad.py
```

Verifica el catálogo de 3 equipos y el `404` del equipo inexistente.

## Solución de problemas

| Síntoma | Causa probable | Acción |
|---|---|---|
| `loans` no arranca y queda en `Created` | `inventory` aún no está `healthy` (`depends_on: service_healthy`) | Revisar `docker compose logs inventory`; esperar al healthcheck |
| `loans` responde `503` con la pila arriba | Inventario detenido o caído | `docker compose ps -a`; `docker compose up -d --wait` |
| `200` con `puede_prestarse=false` para el equipo 2 | Comportamiento esperado: equipo no disponible | Usar equipo 1 o 3 |
| `404` en `/prestamos/99/validar` | Equipo inexistente en el catálogo | Comportamiento esperado |
| `Bind for 127.0.0.1:8000 failed: port is already allocated` | Otro proceso ocupa el 8000 | Exportar `HOST_PORT` a un puerto libre o ajustar `.env` |
| `permission denied` al escribir en `/app` | El contenedor corre como `appuser` (10001), no root | No escribir en el sistema de archivos del contenedor |
| `docker compose config` falla por variable | Falta `PYTHON_BASE`/`HOST_PORT` en el entorno | Usar `.env` del proyecto o exportar las variables |
