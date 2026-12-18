"""Servicio de Préstamos (puerto guía 8000).

Llama al Inventario propagando X-Correlation-ID y devolviendo un 503 genérico
si el Inventario falla o no está disponible.

Variables de entorno:
  INVENTORY_URL   -> URL base del inventario (por defecto http://127.0.0.1:8001)
  LOG_FILE        -> ruta del log JSON (por defecto loans.log)
"""
import os
import time

import httpx
from fastapi import FastAPI, HTTPException, Request

from telemetry import CORRELATION_HEADER, instrument, log

SERVICE = "prestamos"
LOG_FILE = os.getenv("LOG_FILE", "loans.log")
INVENTORY_URL = os.getenv("INVENTORY_URL", "http://127.0.0.1:8001")

app = FastAPI(title="Préstamos", version="1.0.0")
instrument(app, SERVICE, LOG_FILE)


@app.get("/prestamos/{prestamo_id}")
async def obtener_prestamo(prestamo_id: int, request: Request):
    cid = request.state.correlation_id
    inicio = time.perf_counter()
    log(
        "inventory_call_start",
        correlation_id=cid,
        prestamo_id=prestamo_id,
        url=f"{INVENTORY_URL}/inventario/{prestamo_id}",
    )
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(
                f"{INVENTORY_URL}/inventario/{prestamo_id}",
                headers={CORRELATION_HEADER: cid},
            )
        log(
            "inventory_call_end",
            correlation_id=cid,
            prestamo_id=prestamo_id,
            status=resp.status_code,
            duration_ms=round((time.perf_counter() - inicio) * 1000, 2),
        )
        if resp.status_code != 200:
            raise HTTPException(
                status_code=503,
                detail="Servicio temporalmente no disponible",
            )
        return {
            "prestamo_id": prestamo_id,
            "estado": "activo",
            "inventario": resp.json(),
        }
    except httpx.RequestError as exc:
        log(
            "inventory_connection_error",
            correlation_id=cid,
            prestamo_id=prestamo_id,
            error=type(exc).__name__,
            detalle=str(exc),
        )
        raise HTTPException(
            status_code=503,
            detail="Servicio temporalmente no disponible",
        )
