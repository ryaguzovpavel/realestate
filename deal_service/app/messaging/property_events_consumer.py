import json
import logging
import threading
from uuid import UUID

import pika
from sqlalchemy.ext.asyncio import AsyncSession

from deal_service.app.core import worker_database
from deal_service.app.core.async_runner import run_async
from deal_service.app.core.config import settings
from deal_service.app.messaging.contracts import (
    EXCHANGE_EVENTS,
    QUEUE_DEAL_PROPERTY_EVENTS,
    ROUTING_PROPERTY_PUBLISHED,
)
from deal_service.app.models.property_cache import PropertyCache

logger = logging.getLogger(__name__)


async def _upsert_from_event(db: AsyncSession, payload: dict) -> None:
    property_id = UUID(payload["id"])
    row = await db.get(PropertyCache, property_id)
    if row is None:
        row = PropertyCache(
            property_id=property_id,
            address=payload["address"],
            agent_name=payload["agent_name"],
            status=payload["status"],
        )
        db.add(row)
    else:
        row.address = payload["address"]
        row.agent_name = payload["agent_name"]
        row.status = payload["status"]
    await db.commit()


async def _process_event(payload: dict) -> None:
    assert worker_database.WorkerSessionLocal is not None
    async with worker_database.WorkerSessionLocal() as db:
        await _upsert_from_event(db, payload)


def _on_event(channel, method, _properties, body: bytes) -> None:
    payload = json.loads(body.decode("utf-8"))
    run_async(_process_event(payload))
    channel.basic_ack(delivery_tag=method.delivery_tag)
    logger.info("Обновлена проекция объекта %s из события брокера", payload.get("id"))


def _consume_loop() -> None:
    params = pika.URLParameters(settings.rabbitmq_url)
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.exchange_declare(exchange=EXCHANGE_EVENTS, exchange_type="topic", durable=True)
    channel.queue_declare(queue=QUEUE_DEAL_PROPERTY_EVENTS, durable=True)
    channel.queue_bind(
        queue=QUEUE_DEAL_PROPERTY_EVENTS,
        exchange=EXCHANGE_EVENTS,
        routing_key=ROUTING_PROPERTY_PUBLISHED,
    )
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=QUEUE_DEAL_PROPERTY_EVENTS, on_message_callback=_on_event)
    logger.info("Deal consumer слушает события %s", ROUTING_PROPERTY_PUBLISHED)
    channel.start_consuming()


def start_property_events_consumer_thread() -> threading.Thread:
    thread = threading.Thread(target=_consume_loop, name="deal-property-events", daemon=True)
    thread.start()
    return thread
