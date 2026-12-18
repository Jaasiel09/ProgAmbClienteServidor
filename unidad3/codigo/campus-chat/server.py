import asyncio, secrets, time, json
from pathlib import Path
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

app = FastAPI()
ORIGIN = 'http://127.0.0.1:8041'  # Ajuste local: 8000 ocupa Portainer; en la guia es 8000.
TTL = 300
# Cuentas ficticias exclusivamente para el laboratorio local.
USERS = {'ana': ('demo-ana', {'general','equipo-a'}),
         'luis': ('demo-luis', {'general','equipo-a'}),
         'eva': ('demo-eva', {'general','equipo-b'})}
sessions = {}
rooms = {r: set() for r in ('general','equipo-a','equipo-b')}
class Login(BaseModel):
    user: str
    password: str

def identity(sid):
    entry = sessions.get(sid)
    return entry[0] if entry and time.monotonic() < entry[1] else None

@app.get('/')
async def home():
    return FileResponse(Path(__file__).with_name('index.html'))

@app.post('/login')
async def login(data: Login, request: Request):
    if request.headers.get('origin') != ORIGIN:
        raise HTTPException(403)
    account = USERS.get(data.user)
    if not account or not secrets.compare_digest(account[0].encode(), data.password.encode()):
        raise HTTPException(401)
    sessions.pop(request.cookies.get('sid'), None)
    sid = secrets.token_urlsafe(32)
    sessions[sid] = (data.user, time.monotonic() + TTL)
    response = JSONResponse({'user': data.user})
    response.set_cookie('sid', sid, httponly=True, samesite='strict', max_age=TTL)
    return response

@app.get('/session')
async def session(request: Request):
    user = identity(request.cookies.get('sid'))
    if not user:
        raise HTTPException(401)
    return {'user': user, 'rooms': sorted(USERS[user][1])}

@app.post('/logout')
async def logout(request: Request):
    if request.headers.get('origin') != ORIGIN:
        raise HTTPException(403)
    sessions.pop(request.cookies.get('sid'), None)
    response = JSONResponse({'ok': True})
    response.delete_cookie('sid')
    return response

@app.websocket('/ws/{room}')
async def socket(ws: WebSocket, room: str):
    sid = ws.cookies.get('sid')
    user = identity(sid)
    # Rechazar antes de aceptar: el navegador puede reportar 1006.
    if ws.headers.get('origin') != ORIGIN or not user or room not in USERS[user][1]:
        await ws.close(code=1008)
        return
    await ws.accept()
    rooms[room].add(ws)
    try:
        await ws.send_json({'type':'ready','room':room,'user':user})
        while True:
            if identity(sid) != user or room not in USERS[user][1]:
                await ws.close(code=1008)
                break
            try:
                raw = await asyncio.wait_for(ws.receive_text(), timeout=1)
            except asyncio.TimeoutError:
                continue
            if identity(sid) != user:
                await ws.close(code=1008)
                break
            try:
                data = json.loads(raw)
                text = data.get('text') if isinstance(data, dict) else None
            except ValueError:
                text = None
            if not isinstance(text, str) or not 1 <= len(text.strip()) <= 200:
                await ws.send_json({'type':'error','text':'Mensaje inválido'})
                continue
            event = {'type':'message','room':room,'user':user,'text':text.strip()}
            for peer in list(rooms[room]):
                if identity(peer.cookies.get('sid')) is None:
                    continue
                try:
                    await peer.send_json(event)
                except (RuntimeError, WebSocketDisconnect, OSError):
                    rooms[room].discard(peer)
    except WebSocketDisconnect:
        pass
    finally:
        rooms[room].discard(ws)
