import json
import uuid
import redis
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.logging import logger
from app.models.models import Notification

QUEUE_KEY = "notifications:queue"


def _get_redis_client() -> redis.Redis | None:
    try:
        client = redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1)
        client.ping()
        return client
    except Exception:
        return None


def enqueue_notification(
    db: Session,
    recipient_id: int,
    incident_id: int,
    title: str,
    message: str,
) -> str:
    event_id = str(uuid.uuid4())
    payload = {
        "event_id": event_id,
        "recipient_id": recipient_id,
        "incident_id": incident_id,
        "title": title,
        "message": message,
    }

    client = _get_redis_client()
    if client is not None:
        client.rpush(QUEUE_KEY, json.dumps(payload, ensure_ascii=False))
        logger.info(f"Notificación encolada en Redis: event_id={event_id}")
        return event_id

    # Fallback síncrono controlado si Redis no está disponible en desarrollo local
    existing = db.query(Notification).filter(Notification.event_id == event_id).first()
    if not existing:
        db.add(
            Notification(
                event_id=event_id,
                recipient_id=recipient_id,
                incident_id=incident_id,
                title=title,
                message=message,
            )
        )
        db.commit()
    logger.info(f"Notificación procesada localmente (sin Redis): event_id={event_id}")
    return event_id
