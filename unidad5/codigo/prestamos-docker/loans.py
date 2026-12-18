"""Servicio de Préstamos (puerto 8000, publicado solo en 127.0.0.1).

Llama al servicio de Inventario por su nombre DNS en la red de Compose.
"""
import os

import httpx
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Préstamos", version="1.0.0")

INVENTORY_URL = os.getenv("INVENTORY_URL", "http://inventory:8000")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "loans"}


@app.get("/prestamos/{equipo_id}/validar")
async def validar_prestamo(equipo_id: int):
    try:
        async with httpx.AsyncClient(timeout=2) as client:
            resp = await client.get(f"{INVENTORY_URL}/equipos/{equipo_id}")
    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Servicio temporalmente no disponible",
        )
    if resp.status_code == 404:
        raise HTTPException(status_code=404, detail="Equipo no encontrado")
    if resp.status_code != 200:
        raise HTTPException(
            status_code=503,
            detail="Servicio temporalmente no disponible",
        )
    equipo = resp.json()
    return {
        "equipo_id": equipo_id,
        "puede_prestarse": bool(equipo.get("disponible")),
        "equipo": equipo,
    }
