"""Servicio de Inventario (puerto 8000, solo visible en la red interna).

Catálogo de equipos:
  1 -> disponible
  2 -> no disponible
  3 -> disponible (actividad integradora: tercer equipo)
  cualquier otro -> 404
"""
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Inventario", version="1.0.0")

EQUIPOS = {
    1: {"equipo_id": 1, "nombre": "Dell Latitude E4", "disponible": True},
    2: {"equipo_id": 2, "nombre": "HP ProBook 450", "disponible": False},
    3: {"equipo_id": 3, "nombre": "Lenovo ThinkPad E14", "disponible": True},
}


@app.get("/health")
async def health():
    return {"status": "ok", "service": "inventory"}


@app.get("/equipos/{equipo_id}")
async def obtener_equipo(equipo_id: int):
    if equipo_id == 1:
        return dict(EQUIPOS[1])
    if equipo_id == 2:
        return dict(EQUIPOS[2])
    if equipo_id == 3:
        return dict(EQUIPOS[3])
    raise HTTPException(status_code=404, detail="Equipo no encontrado")
