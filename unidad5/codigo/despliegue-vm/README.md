# P04 · Despliegue, prueba de humo y recuperación

Procedimiento de promoción del artefacto `solucion-<SHA>.zip` generado en P03 a
una VM Linux autorizada, verificación de `SHA256SUMS`/`commit.txt`, carga de
imágenes sin reconstruir (`docker image load`), `smoke.py` en modo `normal` y
`degraded`, caída inducida de Inventario y recuperación medida.

## Contenido

- `smoke.py` — prueba de humo en Python estándar con `--mode normal` (H01–H05) y
  `--mode degraded` (D01–D03, espera `503` en `/prestamos/1/validar`).
- `scripts/README.md` — runbook de túnel SSH, transferencia, despliegue,
  recuperación y reversión.
- `scripts/dc.sh` — función `dc()` que encapsula `docker compose --env-file test.env`.

## Estado en este equipo

No hay VM externa autorizada. El procedimiento se ejecutó en local sobre el
mismo host (puerto 8075) con el artefacto real de P03; ver
`unidad5/datos/ESTADO.md` y `p04_*.txt`.
