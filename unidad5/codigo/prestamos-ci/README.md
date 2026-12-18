# Préstamos + Inventario · Pruebas y artefacto de CI (Unidad 5 · Práctica 03)

Proyecto de la solución con **6 pruebas críticas** (`test_api.py`), **prueba de
humo** (`smoke.py`, 5 comprobaciones) y canalización **verify-build** de 5 etapas
en `.github/workflows/ci.yml`:

```
Evento (PR/push a main) -> Pruebas (pytest 6/6) -> Build (2 imagenes con github.sha)
      -> Smoke (smoke.py 5/5) -> Artefacto (dist/ con images.tar, compose.yaml, *.env,
                                               commit.txt, SHA256SUMS)
```

## Archivos

| Archivo | Función |
|---|---|
| `inventory.py`, `loans.py` | Servicios FastAPI (catálogo 1/2/3 y validación) |
| `requirements.txt`, `requirements-test.txt` | Dependencias de ejecución y de pruebas (`pytest==9.0.2`) |
| `test_api.py` | 6 casos: 3 Inventario + 3 Préstamos (Stub de `httpx.AsyncClient`) |
| `smoke.py` | 5 comprobaciones reales por HTTP (biblioteca estándar) |
| `compose.yaml` | Imágenes `itchina/inventory:${IMAGE_TAG:-local}` y `loans:${IMAGE_TAG:-local}` |
| `test.env`, `dev.env` | Configuración externa de ejecución |
| `.github/workflows/ci.yml` | Workflow `verify-build` con JUnit, `solucion-<SHA>` y logs |
| `ci_local.sh` | Ejecución local de las mismas 5 etapas (sin `act` en este equipo) |

## Uso local

```bash
export PYTHONPATH=../../.pylibs
python3 -m pytest -q test_api.py                         # 6/6
HOST_PORT=8074 IMAGE_TAG=local ./ci_local.sh             # 5 etapas + dist/
```

## Regresión controlada

Cambiar en `inventory.py` `if equipo_id == 1:` por `if equipo_id == 2:`:
`pytest` pasa de 6/6 a **2/6**; el build, el smoke y el artefacto no se
ejecutan (`set -e`/paso fallido); al restaurar vuelve a 6/6.

## Nota sobre GitHub Actions

El repo de la asignatura no se sube por indicación del usuario (push pausado),
y en este equipo no está instalado `act`. La canalización se validó con
`ci_local.sh` y con PyYAML; la ejecución remota real queda pendiente.
