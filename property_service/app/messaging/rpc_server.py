import json
import logging
import threading
from uuid import UUID

import pika
from sqlalchemy.ext.asyncio import AsyncSession

from property_service.app.core import worker_database
from property_service.app.core.async_runner import run_async
from property_service.app.core.config import settings
from property_service.app.messaging.contracts import QUEUE_PROPERTY_RPC
from property_service.app.models.property import Property

logger = logging.getLogger(__name__)


def _property_payload(prop: Property) -> dict:
    return {
        "id": str(prop.id),
        "address": prop.address,
        "type": prop.type,
        "area": float(prop.area),
        "price": float(prop.price),
        "status": prop.status,
        "agent_name": prop.agent_name,
        "district": prop.district,
    }


async def _handle_get_property(db: AsyncSession, property_id: str) -> dict:
    try:
        pid = UUID(property_id)
    except ValueError:
        return {"status": "not_found", "message": "Некорректный UUID"}
    prop = await db.get(Property, pid)
    if prop is None:
        return {"status": "not_found", "message": "Объект не найден"}
    if prop.status != "published":
        return {"status": "not_published", "message": "Объект не опубликован", "property": _property_payload(prop)}
    return {"status": "ok", "property": _property_payload(prop)}


async def _process_request(payload: dict) -> dict:
    action = payload.get("action", "get_property")
    assert worker_database.WorkerSessionLocal is not None
    async with worker_database.WorkerSessionLocal() as db:
        if action == "get_property":
            return await _handle_get_property(db, payload["property_id"])
        return {"status": "error", "message": f"Неизвестное действие: {action}"}


def _on_request(channel, method, properties, body: bytes) -> None:
    payload = json.loads(body.decode("utf-8"))
    response = run_async(_process_request(payload))

    channel.basic_publish(
        exchange="",
        routing_key=properties.reply_to,
        properties=pika.BasicProperties(correlation_id=properties.correlation_id),
        body=json.dumps(response),
    )
    channel.basic_ack(delivery_tag=method.delivery_tag)


def _consume_loop() -> None:
    params = pika.URLParameters(settings.rabbitmq_url)
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.queue_declare(queue=QUEUE_PROPERTY_RPC, durable=True)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=QUEUE_PROPERTY_RPC, on_message_callback=_on_request)
    logger.info("Property RPC consumer слушает очередь %s", QUEUE_PROPERTY_RPC)
    channel.start_consuming()


def start_rpc_consumer_thread() -> threading.Thread:
    thread = threading.Thread(target=_consume_loop, name="property-rpc-consumer", daemon=True)
    thread.start()
    return thread
