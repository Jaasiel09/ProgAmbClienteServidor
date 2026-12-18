"""Servicio de Préstamos (puerto 8000, publicado en 127.0.0.1).

Valida la disponibilidad de un equipo contra el servicio de Inventario.
"""
import os

import httpx
from fastapi import FastAPI, HTTPException

APP_ENV = os.getenv("APP_ENV", "development")
INVENTORY_URL = os.getenv("INVENTORY_URL", "http://inventory:8000")
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "2"))

app = FastAPI(title="Préstamos", version="1.1.0")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "loans", "app_env": APP_ENV}


@app.get("/info")
async def info():
    return {
        "api": "prestamos",
        "version": "1.1.0",
        "app_env": APP_ENV,
        "inventory_url": INVENTORY_URL,
        "request_timeout": REQUEST_TIMEOUT,
    }


@app.get("/version")
async def version():
    return {"api": "prestamos", "version": "1"}


@app.get("/prestamos/{equipo_id}/validar")
async def validar_prestamo(equipo_id: int):
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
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
