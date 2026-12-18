import json
import time
import redis
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import logger
from app.models.models import Notification
from app.services.queue import QUEUE_KEY


def process_event(raw_payload: str) -> None:
    data = json.loads(raw_payload)
    event_id = data["event_id"]
    db = SessionLocal()
    try:
        # Idempotencia: evitar duplicados si el mensaje se reintenta
        if db.query(Notification).filter(Notification.event_id == event_id).first():
            logger.info(f"Evento duplicado omitido por idempotencia: {event_id}")
            return

        notification = Notification(
            event_id=event_id,
            recipient_id=data["recipient_id"],
            incident_id=data.get("incident_id"),
            title=data["title"],
            message=data["message"],
        )
        db.add(notification)
        db.commit()
        logger.info(f"Notificación procesada por worker: {event_id}")
    finally:
        db.close()


def run_worker() -> None:
    logger.info("Iniciando Worker de Notificaciones...")
    client = redis.from_url(settings.REDIS_URL, decode_responses=True)
    while True:
        try:
            item = client.blpop(QUEUE_KEY, timeout=5)
            if item:
                _, raw_payload = item
                process_event(raw_payload)
        except Exception as exc:
            logger.error(f"Error en worker: {exc}")
            time.sleep(2)


if __name__ == "__main__":
    run_worker()
