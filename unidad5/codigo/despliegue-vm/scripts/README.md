# P04 · Túnel y despliegue en VM Linux autorizada

> Nota del entorno: en este equipo **no existe una VM Linux externa autorizada**
> (ver `unidad5/datos/ESTADO.md`). Este README documenta el procedimiento
> previsto para la VM y su equivalente local, que es el que se ejecutó de verdad
> sobre un puerto libre (8075) del mismo host.

## 1. Topología prevista

```
Estación del alumno                     VM Linux amd64 autorizada
┌───────────────────┐   SSH + túnel    ┌──────────────────────────────────────┐
│ curl 127.0.0.1:   │ ───────────────► │ 127.0.0.1:8002 → loans (contenedor)  │
│ 18002             │  -L 18002:8002   │        └─ inventory:8000 (DNS interno)│
└───────────────────┘                  └──────────────────────────────────────┘
```

## 2. Controles previos en la VM (solo lectura)

```bash
uname -m                                   # x86_64
docker version --format '{{.Server.Version}}'
docker compose version
python3 --version
df -h .
ss -lnt
```

## 3. Transferencia y verificación del artefacto

```bash
# Desde la estación del alumno
scp ./solucion-c8a0d55d64762f77e16ee80d8b38569ec04dd338.zip usuario@vm:/opt/prestamos/
# En la VM
unzip solucion-c8a0d55d64762f77e16ee80d8b38569ec04dd338.zip -d solucion
cd solucion
sha256sum -c SHA256SUMS
test "$(wc -c < commit.txt)" -eq 40 && echo "SHA de commit valido (40)"
docker image load -i images.tar
docker image inspect itchina/inventory:$(cat commit.txt) --format '{{.Id}}'
docker image inspect itchina/loans:$(cat commit.txt) --format '{{.Id}}'
```

## 4. Despliegue sin reconstruir

```bash
source scripts/dc.sh                      # define dc()
export IMAGE_TAG="$(cat commit.txt)"
export HOST_PORT=8002                     # en la VM; en este equipo se usó 8075
dc up -d --no-build --pull never --wait --wait-timeout 120
dc ps
docker inspect $(dc ps -q loans) --format '{{.Image}}'
python3 smoke.py --base-url http://127.0.0.1:${HOST_PORT} --mode normal
```

## 5. Túnel SSH (si se consume desde otra máquina)

```bash
ssh -N -L 127.0.0.1:18002:127.0.0.1:8002 usuario@vm
# En la estación del alumno:
python3 smoke.py --base-url http://127.0.0.1:18002 --mode normal
```

## 6. Falla inducida y recuperación (meta ≤ 120 s)

```bash
dc stop inventory
python3 smoke.py --base-url http://127.0.0.1:${HOST_PORT} --mode normal     # 2/5, exit 1
python3 smoke.py --base-url http://127.0.0.1:${HOST_PORT} --mode degraded   # 3/3, exit 0
t0=$(date +%s)
dc up -d --no-build --pull never --wait --wait-timeout 120
echo "recuperacion=$(( $(date +%s) - t0 )) s"
python3 smoke.py --base-url http://127.0.0.1:${HOST_PORT} --mode normal     # 5/5, exit 0
```

## 7. Reversión autorizada (rollback)

1. Conservar el artefacto anterior `solucion-<SHA_ANTERIOR>.zip` y sus hashes.
2. `dc down` (sin `-v`; no hay volúmenes en esta solución).
3. `unzip` del artefacto anterior en un directorio nuevo, `sha256sum -c SHA256SUMS`,
   `docker image load -i images.tar`.
4. `export IMAGE_TAG=<SHA_ANTERIOR> && dc up -d --no-build --pull never --wait`.
5. Verificar `python3 smoke.py --mode normal` (5/5) y `GET /health`, `GET /info`.

## 8. PowerShell (estación Windows) — equivalencias

```powershell
scp .\solucion-<SHA>.zip usuario@vm:/opt/prestamos/
Get-FileHash .\solucion-<SHA>.zip -Algorithm SHA256
```

## 9. Readiness propuesto (actividad integradora)

Añadir `GET /ready` en `loans.py` que llame a `GET ${INVENTORY_URL}/health` con
timeout corto: `200` si Inventario responde y `503` si no. Validarlo en una rama
`feature/ready` con su prueba en `test_api.py` y `smoke.py --mode degraded`
(esperando `503` en `/ready`), sin tocar la imagen de la versión aprobada
(`IMAGE_TAG` del artefacto actual).
