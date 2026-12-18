#!/usr/bin/env bash
# Simulación LOCAL de la canalización verify-build de .github/workflows/ci.yml
# (en este equipo no hay `act` ni permiso de push a GitHub; este script ejecuta
# las mismas 5 etapas: pruebas -> build -> smoke -> artefacto -> logs/down).
#
# Uso:
#   PYTHONPATH=/ruta/.pylibs HOST_PORT=8074 ./ci_local.sh
#
# Variables: HOST_PORT (por defecto 8002), IMAGE_TAG (por defecto git HEAD).
set -euo pipefail

cd "$(dirname "$0")"
HOST_PORT="${HOST_PORT:-8002}"
if [ -z "${IMAGE_TAG:-}" ]; then
  IMAGE_TAG="$(git rev-parse HEAD 2>/dev/null || echo local-sin-git)"
fi
export HOST_PORT IMAGE_TAG
PY="${PYTHON:-python3}"

mkdir -p reports logs dist
apagado() {
  docker compose ps -a > "logs/ps-${IMAGE_TAG}.txt" 2>&1 || true
  docker compose logs --no-color > "logs/compose-${IMAGE_TAG}.log" 2>&1 || true
  docker compose down >/dev/null 2>&1 || true
}
trap apagado EXIT

echo "== Etapa 1/5: Evento -> Pruebas (pytest) =="
"$PY" -m pytest -q --junitxml=reports/junit.xml

echo "== Etapa 2/5: Build (IMAGE_TAG=$IMAGE_TAG) =="
docker compose build

echo "== Etapa 3/5: Up --no-build --wait =="
docker compose up -d --no-build --wait --wait-timeout 120

echo "== Etapa 4/5: Smoke (5/5) =="
"$PY" smoke.py --base-url "http://127.0.0.1:${HOST_PORT}"

echo "== Etapa 5/5: Artefacto dist/ =="
rm -f dist/images.tar
docker image save -o dist/images.tar "itchina/inventory:${IMAGE_TAG}" "itchina/loans:${IMAGE_TAG}"
cp compose.yaml test.env dev.env dist/
echo "${IMAGE_TAG}" > dist/commit.txt
(cd dist && sha256sum images.tar compose.yaml test.env dev.env commit.txt > SHA256SUMS)
echo "Artefacto listo en dist/ (commit ${IMAGE_TAG})"
