import logging
import threading
import time

from app.core.database import SessionLocal
from app.messaging.contracts import ROUTING_PROPERTY_PUBLISHED
from app.messaging.publisher import publish_event
from app.models.property import Property

logger = logging.getLogger(__name__)


def _replay() -> None:
    time.sleep(4)
    db = SessionLocal()
    try:
        published = db.query(Property).filter(Property.status == "published").all()
        for prop in published:
            publish_event(
                ROUTING_PROPERTY_PUBLISHED,
                {
                    "id": str(prop.id),
                    "address": prop.address,
                    "agent_name": prop.agent_name,
                    "status": prop.status,
                    "type": prop.type,
                    "price": float(prop.price),
                },
            )
        logger.info("Переотправлено %s событий property.published для интеграции Deal", len(published))
    finally:
        db.close()


def start_replay_published_events_thread() -> threading.Thread:
    thread = threading.Thread(target=_replay, name="property-event-replay", daemon=True)
    thread.start()
    return thread