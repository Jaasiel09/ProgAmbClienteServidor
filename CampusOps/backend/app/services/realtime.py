import json
from typing import Dict
from fastapi import WebSocket
from app.core.logging import logger
from app.models.models import UserRole


class ConnectionManager:
    def __init__(self) -> None:
        # user_id -> (websocket, role)
        self.active_connections: Dict[int, tuple[WebSocket, UserRole]] = {}

    async def connect(self, websocket: WebSocket, user_id: int, role: UserRole) -> None:
        await websocket.accept()
        self.active_connections[user_id] = (websocket, role)
        logger.info(f"WebSocket conectado: user_id={user_id}, role={role.value}")

    def disconnect(self, user_id: int) -> None:
        self.active_connections.pop(user_id, None)
        logger.info(f"WebSocket desconectado: user_id={user_id}")

    async def broadcast_incident_event(
        self,
        event_type: str,
        payload: dict,
        is_confidential: bool = False,
        reporter_id: int | None = None,
        assignee_id: int | None = None,
    ) -> None:
        message = json.dumps({"event": event_type, "data": payload}, ensure_ascii=False, default=str)
        disconnected: list[int] = []

        for uid, (ws, role) in list(self.active_connections.items()):
            # Visibilidad diferenciada para reportes confidenciales
            if is_confidential:
                if role != UserRole.SUPERVISOR and uid not in (reporter_id, assignee_id):
                    continue
            else:
                if role == UserRole.REPORTANTE and uid != reporter_id:
                    continue

            try:
                await ws.send_text(message)
            except Exception:
                disconnected.append(uid)

        for uid in disconnected:
            self.disconnect(uid)


manager = ConnectionManager()
