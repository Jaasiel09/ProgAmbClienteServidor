#!/usr/bin/env bash
# Función dc(): docker compose con el entorno de prueba del artefacto promovido.
# Uso (desde el directorio desplegado):
#   source scripts/dc.sh
#   export IMAGE_TAG=<SHA de 40 caracteres> HOST_PORT=8002
#   dc up -d --no-build --pull never --wait --wait-timeout 120
dc() {
  docker compose --env-file test.env "$@"
}
