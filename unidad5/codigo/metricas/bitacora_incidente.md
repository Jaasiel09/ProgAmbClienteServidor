# Bitácora del incidente (ejercicio controlado de la Unidad 5)

Datos reales de las ejecuciones del 2026-12-17 (UTC) sobre la pila
`prestamos-ci` desplegada desde el artefacto
`solucion-c8a0d55d64762f77e16ee80d8b38569ec04dd338.zip`. La falla fue
**inducida** con `docker compose stop inventory` (no hubo incidente real de
producción).

| Campo | P04 · prueba de humo | P05 · medición 20 solicitudes |
|---|---|---|
| Detección (UTC) | 2026-12-17 20:04:48 | 2026-12-17 20:05:26 |
| Fase de medición | `p04_fase_durante.txt` | `p05_medir_durante.json` |
| Recuperación iniciada | 20:04:48 | ~20:05:33 |
| Servicios sanos | ~20:04:55 | ~20:05:35 |
| Duración | 6.35 s | 6.43 s |
| Impacto funcional | smoke normal 2/5 (`exit 1`); `/prestamos/1/validar` 503 | 0/20 éxito, 100 % fallo, 503 en las 20 |
| `/health` de Préstamos | 200 (sin detectar la falla) | 200 |
| Recuperación | ≤ 120 s (6.35 s) | ≤ 120 s (6.43 s) |

## Ciclo Detectar → Diagnosticar → Recuperar → Cerrar

1. **Detectar**
   - `smoke.py --mode normal` pasó de 5/5 a **2/5** (`H03`, `H04` y `H05`
     devolvieron 503 en vez de 200/200/404). `--mode degraded` dio 3/3.
   - `medir.py` en fase `durante`: **0/20** ok, `fallo_pct=100.0`, códigos
     `{"503": 20}`, `promedio_ms=150.33`, `p95_ms=196.53`, `6.65 sol/s`.
   - `GET /health` de Préstamos siguió en 200 todo el tiempo: no fue el
     indicador que detectó la falla.
2. **Diagnosticar**
   - `dc stop inventory` dejó `inventory` en `Exited (0)` y `loans` `Up
     (healthy)` (ver `p04_fase_durante.txt`).
   - La llamada de `loans` a `http://inventory:8000/equipos/1` falla a nivel de
     conexión (`httpx.RequestError`) → `503` con detalle
     `"Servicio temporalmente no disponible"`. Un equipo inexistente daría
     `404` esperado (comportamiento distinto).
   - Causa inmediata: dependencia `inventory` detenida.
   - Factor contribuyente: `/health` de Préstamos es de proceso (liveness), no
     verifica Inventario; el smoke normal fue el primero en notarlo.
3. **Recuperar**
   - `dc up -d --no-build --pull never --wait --wait-timeout 120`.
   - Tiempo medido con `date +%s.%N`: **6.35 s** (P04) y **6.43 s** (P05),
     ambos por debajo de la meta de 120 s.
   - Tras recuperar: `p04` smoke normal **5/5** (`exit 0`), `p05` fase
     `despues` **20/20** ok, `exito_pct=100.0`, `promedio_ms=19.37`,
     `p95_ms=29.15`, `51.45 sol/s`.
4. **Cerrar**
   - Evidencias: `p04_fase_antes.txt`, `p04_fase_durante.txt`,
     `p04_fase_despues.txt`, `p05_fase_antes.txt`, `p05_fase_durante.txt`,
     `p05_fase_despues.txt`, `p05_medir_*.csv/json`.
   - Sin pérdida de datos (solución sin estado persistente).
   - Acciones de mejora registradas en `retrospectiva.md`.

## Comparativa de las tres fases (20 solicitudes secuenciales)

| Fase | Éxito | Fallo | Promedio (ms) | p95 (ms) | sol./s | Códigos HTTP |
|---|---|---|---|---|---|---|
| Antes | 20/20 (100.0 %) | 0.0 % | 19.09 | 28.24 | 52.21 | 200×20 |
| Durante | 0/20 (0.0 %) | 100.0 % | 150.33 | 196.53 | 6.65 | 503×20 |
| Después | 20/20 (100.0 %) | 0.0 % | 19.37 | 29.15 | 51.45 | 200×20 |

> Un `p95` de 196.53 ms durante la falla **no** significa buen rendimiento:
> las 20 respuestas son `503` (fallo funcional del 100 %). La latencia de un
> error no es latencia útil.

## Saturación observada (`dc stats --no-stream`)

- Antes: `loans` 0.17 % CPU, 42.11 MiB; `inventory` 0.18 % CPU, 32.44 MiB.
- Después: `loans` 32.91 % CPU (pico tras la recuperación), 43.51 MiB;
  `inventory` 0.27 % CPU, 32.45 MiB.
