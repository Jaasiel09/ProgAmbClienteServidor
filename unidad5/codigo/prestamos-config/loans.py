"""Servicio de Préstamos (puerto 8000, publicado solo en 127.0.0.1).

Configuración 100% externa (Twelve-Factor): APP_ENV, INVENTORY_URL y
REQUEST_TIMEOUT se leen del entorno con validación fail-fast al arrancar.
"""
import os

import httpx
from fastapi import FastAPI, HTTPException

APP_ENV = os.environ.get("APP_ENV", "").strip()
if not APP_ENV:
    raise ValueError("APP_ENV es obligatoria (valores esperados: development, test, ...)")

INVENTORY_URL = os.environ.get("INVENTORY_URL", "").strip()
if not INVENTORY_URL:
    raise ValueError("INVENTORY_URL es obligatoria (p. ej. http://inventory:8000)")

_RAW_TIMEOUT = os.environ.get("REQUEST_TIMEOUT", "").strip()
if not _RAW_TIMEOUT:
    raise ValueError("REQUEST_TIMEOUT es obligatoria (segundos, p. ej. 3)")
try:
    REQUEST_TIMEOUT = float(_RAW_TIMEOUT)
except ValueError as exc:
    raise ValueError(f"REQUEST_TIMEOUT debe ser numerico, recibi: {_RAW_TIMEOUT!r}") from exc
if REQUEST_TIMEOUT <= 0:
    raise ValueError("REQUEST_TIMEOUT debe ser mayor que 0")

app = FastAPI(title="Préstamos", version="2.0.0")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "loans", "app_env": APP_ENV}


@app.get("/info")
async def info():
    return {
        "api": "prestamos",
        "version": "2.0.0",
        "app_env": APP_ENV,
        "inventory_url": INVENTORY_URL,
        "request_timeout": REQUEST_TIMEOUT,
    }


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
