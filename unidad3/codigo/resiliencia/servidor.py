from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3, asyncio
from contextlib import closing

app = FastAPI()
DB = "pedidos.db"

class Evento(BaseModel):
    id: str
    unidades: int
    demora: float = 0
    fallo: bool = False
    perder_ack: bool = False

def conectar():
    return sqlite3.connect(DB, timeout=5)

with closing(conectar()) as db:
    db.execute("CREATE TABLE IF NOT EXISTS pedidos ("
               "id TEXT PRIMARY KEY, unidades INTEGER)")
    db.commit()

@app.get("/estado")
def estado():
    with closing(conectar()) as db:
        n, total = db.execute("SELECT COUNT(*), "
            "COALESCE(SUM(unidades),0) FROM pedidos").fetchone()
    return {"pedidos": n, "unidades": total}

@app.post("/eventos")
async def recibir(e: Evento):
    if not e.id or e.unidades <= 0 or not 0 <= e.demora <= 10:
        raise HTTPException(422, "Datos invalidos")
    if e.fallo:
        raise HTTPException(503, "Fallo temporal simulado")
    await asyncio.sleep(e.demora)
    with closing(conectar()) as db, db:
        cur = db.execute("INSERT OR IGNORE INTO pedidos VALUES (?,?)",
                         (e.id, e.unidades))
        nuevo = cur.rowcount == 1
        anterior = db.execute("SELECT unidades FROM pedidos WHERE id=?",
                              (e.id,)).fetchone()[0]
        if anterior != e.unidades:
            raise HTTPException(409, "ID reutilizado con otros datos")
    # El commit ocurre antes de enviar la respuesta.
    if e.perder_ack:
        await asyncio.sleep(3)
    return {"id": e.id, "resultado": "aplicado" if nuevo else "duplicado"}
