"""Laboratorio de comparación: sondeo HTTP y WebSocket.
TecNM Campus Chiná | Unidad 3. Ejecución local y una sola sesión de prueba.
"""
import asyncio
import json
import time
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse

app = FastAPI(title="Laboratorio: polling vs WebSocket")
clientes_ws = set()
estado = {"id": 0, "emitted_ms": 0, "valor": 0}
tarea = None


async def generar_eventos():
    """Emite 11 cambios cada 5 s, desde t≈5.35 hasta t≈55.35."""
    await asyncio.sleep(0.35)  # Desfase controlado: evita alinear eventos y sondeos
    for numero in range(1, 12):
        await asyncio.sleep(5)
        evento = {
            "id": numero,
            "emitted_ms": int(time.time() * 1000),
            "valor": numero * 10,
        }
        estado.update(evento)
        paquete = json.dumps(evento, separators=(",", ":"))
        for cliente in list(clientes_ws):
            try:
                await cliente.send_text(paquete)
            except Exception:
                clientes_ws.discard(cliente)


@app.get("/")
async def portada():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.get("/api/estado")
async def consultar_estado():
    return JSONResponse(estado, headers={"Cache-Control": "no-store"})


@app.post("/api/iniciar")
async def iniciar_experimento():
    global tarea
    if tarea and not tarea.done():
        tarea.cancel()
        try:
            await tarea
        except asyncio.CancelledError:
            pass
    estado.update({"id": 0, "emitted_ms": 0, "valor": 0})
    tarea = asyncio.create_task(generar_eventos())
    return {"ok": True, "duracion_s": 60, "eventos": 11}


@app.websocket("/ws")
async def canal_websocket(socket: WebSocket):
    await socket.accept()
    clientes_ws.add(socket)
    try:
        while True:
            await socket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        clientes_ws.discard(socket)
