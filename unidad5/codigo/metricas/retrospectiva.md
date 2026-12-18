# Retrospectiva orientada a mejoras (Unidad 5)

Basada en las mediciones reales de `unidad5/datos/p05_*` y en la falla
inducida de `unidad5/datos/p04_*`.

## Mantener

- **Prueba de humo en dos modos**: `normal` (5/5) detecta la dependencia caída
  (2/5, `exit 1`) y `degraded` (3/3) confirma el comportamiento esperado 503.
- **Artefacto verificable**: `SHA256SUMS` + `commit.txt` (SHA de 40) permiten
  desplegar con `--no-build --pull never` y validar integridad
  (`sha256sum -c` todo "La suma coincide").
- **Recuperación rápida y medida**: 6.35 s (P04) y 6.43 s (P05), muy por debajo
  de la meta de 120 s.
- **Trazabilidad del cambio en vivo**: `test_version` rojo (6/7) → implementación
  → verde (7/7) → commit, merge y artefacto nuevo `e4f3e72…`.

## Mejorar

- `/health` de Préstamos da 200 con Inventario detenido: no distingue
  *liveness* de *readiness*.
- No existe alerta automática: la detección dependió de ejecutar `smoke.py` o
  `medir.py` manualmente.
- La bitácora se llenó a mano: falta hora automática de detección/recuperación.

## Accionar (acciones prioritarias)

| # | Acción | Responsable | Fecha | Criterio verificable |
|---|---|---|---|---|
| 1 | Añadir `GET /ready` en `loans.py` que consulte `INVENTORY_URL/health` con timeout corto y devuelva 200 o 503 | Equipo de desarrollo | 2026-12-18 | `test_ready_inventario_caido` en `test_api.py` (verde en CI) y `smoke.py --mode degraded` esperando 503 en `/ready`, sin cambiar el `IMAGE_TAG` aprobado |
| 2 | Alerta por **3 fallos consecutivos** en `/prestamos/{id}/validar` (503) con notificación y registro de hora UTC | Operaciones | 2026-12-19 | Simulación con Inventario detenido: alerta emitida en < 15 s y cerrada al recuperar; bitácora con horas UTC |
| 3 | Automatizar la bitácora: `medir.py` registra inicio/fin UTC y el pipeline guarda `logs/` con el SHA | Equipo de desarrollo | 2026-12-20 | JSON de `medir.py` y `logs/compose-<SHA>.log` adjuntos al artefacto |

## Verificar

1. `GET /ready` responde 200 con Inventario arriba y 503 con
   `dc stop inventory` (prueba real, no simulada).
2. La alerta se dispara exactamente tras el tercer 503 consecutivo y no en
   fallos aislados.
3. `pytest` sigue en 7/7 (o más) y `smoke.py --mode normal` en 5/5 antes de
   promover cualquier artefacto.
4. Reversión: con el artefacto anterior `c8a0d55…` cargado, `dc up` sin build
   vuelve a `version` anterior y smoke 5/5.
