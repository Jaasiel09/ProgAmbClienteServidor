"""Campus Pedidos - Unidad 3, Actividad 3.3.

API FastAPI que acepta pedidos (HTTP 202) y los procesa en segundo plano con
una cola FIFO en memoria (asyncio.Queue, maxsize=10) y un consumidor asincrono.
"""
import asyncio
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

cola: asyncio.Queue = asyncio.Queue(maxsize=10)
registros: dict = {}


class Pedido(BaseModel):
    producto: str = Field(min_length=1, max_length=80)


async def consumidor():
    """Consume eventos pedido.creado y simula 3 s de trabajo por pedido."""
    while True:
        evento = await cola.get()
        pedido_id = evento["id"]
        registro = registros.get(pedido_id)
        if registro is not None:
            registro["estado"] = "procesando"
            inicio = time.perf_counter()
        try:
            await asyncio.sleep(3)
            if registro is not None:
                registro["estado"] = "completado"
                registro["total_ms"] = round(
                    (time.perf_counter() - inicio) * 1000, 1
                )
        except Exception as exc:  # noqa: BLE001 - el estado debe reflejar el fallo
            if registro is not None:
                registro["estado"] = "fallido"
                registro["error"] = str(exc)
        finally:
            cola.task_done()


@asynccontextmanager
async def lifespan(app: FastAPI):
    tarea = asyncio.create_task(consumidor())
    try:
        yield
    finally:
        tarea.cancel()
        try:
            await tarea
        except asyncio.CancelledError:
            pass


app = FastAPI(title="Campus Pedidos", lifespan=lifespan)


@app.post("/pedidos", status_code=202)
async def crear_pedido(pedido: Pedido):
    pedido_id = uuid.uuid4().hex
    registros[pedido_id] = {
        "id": pedido_id,
        "producto": pedido.producto,
        "estado": "pendiente",
        "creado_ms": int(time.time() * 1000),
        "total_ms": None,
    }
    evento = {"tipo": "pedido.creado", "id": pedido_id, "producto": pedido.producto}
    try:
        cola.put_nowait(evento)
    except asyncio.QueueFull:
        registros[pedido_id]["estado"] = "rechazado"
        raise HTTPException(503, "Cola llena, reintente mas tarde")
    registros[pedido_id]["estado"] = "en_cola"
    return {
        "id": pedido_id,
        "estado": registros[pedido_id]["estado"],
        "mensaje": "Pedido aceptado para procesamiento asincrono",
    }


@app.get("/pedidos/{pedido_id}")
async def consultar_pedido(pedido_id: str):
    registro = registros.get(pedido_id)
    if registro is None:
        raise HTTPException(404, "Pedido no encontrado")
    return registro


@app.post("/sincrono")
async def procesar_sincrono(pedido: Pedido):
    inicio = time.perf_counter()
    await asyncio.sleep(3)
    return {
        "producto": pedido.producto,
        "estado": "completado",
        "total_ms": round((time.perf_counter() - inicio) * 1000, 1),
    }
