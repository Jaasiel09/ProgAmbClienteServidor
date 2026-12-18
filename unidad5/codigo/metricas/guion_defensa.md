# Guion de defensa técnica · Unidad 5 (25 minutos, 7 diapositivas)

## Diapositiva 1 · Portada y objetivo (2 min)

- Unidad 5: Contenedores, despliegue e integración de Préstamos + Inventario.
- Recorrido: P01 Docker Compose → P02 configuración externa → P03 CI y
  artefacto → P04 despliegue/recuperación → P05 métricas y cambio en vivo.

## Diapositiva 2 · Arquitectura y contenedores (4 min)

- Diagrama: `Cliente → loans (127.0.0.1:8000→8000) → inventory (DNS
  inventory:8000, sin puerto público)` en red `interna`.
- Dockerfile multietapa `base → inventory / loans`, `USER appuser` UID 10001,
  `PYTHON_BASE` fijado por digest
  `python:3.12-slim@sha256:5b5fe805…`.
- Evidencia E02: `docker compose ps` → 2 servicios `(healthy)`; E05/E06:
  `stop inventory` da 503 y `up --wait` recupera a 200.

## Diapositiva 3 · Configuración externa sin reconstruir (3 min)

- `config/dev.env` (development, 3 s, 8000) vs `config/test.env` (test, 1 s,
  8002); interpolación `:?` en `compose.yaml`.
- Mismos Image IDs (`be9e1b34…`, `6d3ff2bf…`) en dev y test; contenedores
  recreados (IDs distintos).
- Timeout medido con inventario pausado: **1.01 s** (test) vs **3.01 s** (dev).
- Prueba negativa `REQUEST_TIMEOUT=0` → `ValueError` al iniciar
  (`config/invalid.local.env`); retorno a dev sin construir.

## Diapositiva 4 · CI y artefacto (4 min)

- Workflow `verify-build` en 5 etapas: evento → pytest 6/6 → build con
  `github.sha` → smoke 5/5 → artefacto `dist/`.
- Regresión controlada `equipo_id == 1` → `== 2`: **2/6** aprobadas, sin build
  ni artefacto; restaurado → **6/6**.
- Artefacto real `solucion-c8a0d55…zip`: `images.tar` (49 435 648 B),
  `compose.yaml`, `*.env`, `commit.txt`, `SHA256SUMS`
  (`images.tar` sha256 `1ce0b007…`). CI local con `ci_local.sh` (no hay `act`
  ni push remoto).

## Diapositiva 5 · Despliegue y recuperación (4 min)

- Promoción local equivalente a VM (puerto 8075): `sha256sum -c SHA256SUMS`,
  `docker image load`, `dc up --no-build --pull never --wait` en **12 s**.
- Falla inducida: `dc stop inventory` → `/prestamos/1/validar` 503, `/health`
  200, `smoke normal` **2/5** (`exit 1`), `smoke degraded` **3/3** (`exit 0`).
- Recuperación medida: **6.35 s** (P04) y **6.43 s** (P05) ≤ 120 s; smoke 5/5.

## Diapositiva 6 · Métricas del incidente (4 min)

- 4 señales: tráfico (sol./s), latencia (media/p95), errores (% fallo),
  saturación (CPU/RAM).
- Tabla Antes/Durante/Después: 20/20 (p95 28.24 ms) → 0/20 (p95 196.53 ms,
  503×20) → 20/20 (p95 29.15 ms).
- Gráficas: Éxito funcional (%) y p95 (ms). Mensaje clave: un p95 de error no
  es buen rendimiento.
- Bitácora y retrospectiva: dos acciones prioritarias (`/ready` y alerta tras
  3 fallos consecutivos).

## Diapositiva 7 · Cambio en vivo y cierre (4 min)

- Rama `feature/defensa-version`, `test_version()` → rojo **6 aprobadas, 1
  fallida**.
- Implementación `GET /version` → `{"api":"prestamos","version":"1"}` → verde
  **7/7**; merge `e4f3e72…`; CI verde con artefacto nuevo.
- Promoción local (8076): `GET /version` 200, smoke 5/5, imágenes
  `c4d2c86f…` / `6516861d…`.
- Preguntas de defensa: el indicador que detectó fue el smoke normal / exito_pct;
  503 vs 404 distingue dependencia caída de recurso inexistente; volver atrás =
  cargar artefacto anterior y `dc up --no-build --pull never`.
