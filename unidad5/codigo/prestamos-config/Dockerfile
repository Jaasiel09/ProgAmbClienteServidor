# syntax=docker/dockerfile:1
# P02 · Dockerfile multietapa etiquetado v2.0 (construir una vez, configurar al ejecutar)
ARG PYTHON_BASE=python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

FROM ${PYTHON_BASE} AS base
LABEL org.opencontainers.image.title="prestamos-config" \
      org.opencontainers.image.version="2.0" \
      org.opencontainers.image.description="Solución Préstamos + Inventario con configuración externa (U5 P02)"
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin appuser

FROM base AS inventory
LABEL org.opencontainers.image.version="2.0"
COPY inventory.py .
USER appuser
EXPOSE 8000
CMD ["uvicorn", "inventory:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS loans
LABEL org.opencontainers.image.version="2.0"
COPY loans.py .
USER appuser
EXPOSE 8000
CMD ["uvicorn", "loans:app", "--host", "0.0.0.0", "--port", "8000"]
