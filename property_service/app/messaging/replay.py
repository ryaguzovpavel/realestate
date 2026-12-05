import logging
import threading
import time

from sqlalchemy import select

from property_service.app.core import worker_database
from property_service.app.core.async_runner import run_async
from property_service.app.messaging.contracts import ROUTING_PROPERTY_PUBLISHED
from property_service.app.messaging.publisher import publish_event
from property_service.app.models.property import Property

logger = logging.getLogger(__name__)


async def _replay_async() -> None:
    assert worker_database.WorkerSessionLocal is not None
    async with worker_database.WorkerSessionLocal() as db:
        result = await db.execute(select(Property).where(Property.status == "published"))
        published = list(result.scalars().all())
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


def _replay() -> None:
    time.sleep(4)
    run_async(_replay_async())


def start_replay_published_events_thread() -> threading.Thread:
    thread = threading.Thread(target=_replay, name="property-event-replay", daemon=True)
    thread.start()
    return thread
