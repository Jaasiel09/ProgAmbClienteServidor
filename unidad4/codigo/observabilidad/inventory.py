"""Servicio de Inventario (puerto guía 8001).

Variables de entorno:
  SIMULAR_FALLA=1  -> registra storage_unavailable y devuelve HTTP 503
  LOG_FILE         -> ruta del log JSON (por defecto inventory.log)
"""
import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from telemetry import instrument, log

SERVICE = "inventario"
LOG_FILE = os.getenv("LOG_FILE", "inventory.log")

app = FastAPI(title="Inventario", version="1.0.0")
instrument(app, SERVICE, LOG_FILE)


@app.get("/inventario/{equipo_id}")
async def consultar_equipo(equipo_id: int, request: Request):
    cid = request.state.correlation_id
    if os.getenv("SIMULAR_FALLA", "0") == "1":
        log(
            "storage_unavailable",
            correlation_id=cid,
            equipo_id=equipo_id,
            motivo="SIMULAR_FALLA=1",
        )
        return JSONResponse(
            status_code=503,
            content={"detail": "Almacenamiento no disponible"},
        )
    return {"equipo_id": equipo_id, "disponible": True, "almacen": "ok"}
