import json
import logging
import threading

import pika

from notification_service.app.core import worker_database
from notification_service.app.core.async_runner import run_async
from notification_service.app.core.config import settings
from notification_service.app.messaging.contracts import (
    EXCHANGE_EVENTS,
    QUEUE_NOTIFICATION_EVENTS,
    ROUTING_DEAL_CREATED,
    ROUTING_DEAL_STATUS_CHANGED,
    ROUTING_PROPERTY_PUBLISHED,
    ROUTING_USER_LINKED,
    ROUTING_USER_REGISTERED,
    ROUTING_USER_ROLE_CHANGED,
)
from notification_service.app.services.event_handlers import dispatch_event

logger = logging.getLogger(__name__)

BINDINGS = [
    ROUTING_PROPERTY_PUBLISHED,
    ROUTING_DEAL_CREATED,
    ROUTING_DEAL_STATUS_CHANGED,
    ROUTING_USER_REGISTERED,
    ROUTING_USER_ROLE_CHANGED,
    ROUTING_USER_LINKED,
]


async def _process_message(routing_key: str, payload: dict) -> None:
    assert worker_database.WorkerSessionLocal is not None
    async with worker_database.WorkerSessionLocal() as db:
        await dispatch_event(db, routing_key, payload)


def _on_message(channel, method, _properties, body: bytes) -> None:
    payload = json.loads(body.decode("utf-8"))
    run_async(_process_message(method.routing_key, payload))
    channel.basic_ack(delivery_tag=method.delivery_tag)
    logger.info("Событие %s обработано Notification Service", method.routing_key)


def _consume_loop() -> None:
    params = pika.URLParameters(settings.rabbitmq_url)
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.exchange_declare(exchange=EXCHANGE_EVENTS, exchange_type="topic", durable=True)
    channel.queue_declare(queue=QUEUE_NOTIFICATION_EVENTS, durable=True)
    for key in BINDINGS:
        channel.queue_bind(queue=QUEUE_NOTIFICATION_EVENTS, exchange=EXCHANGE_EVENTS, routing_key=key)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=QUEUE_NOTIFICATION_EVENTS, on_message_callback=_on_message)
    logger.info("Notification consumer слушает %s", ", ".join(BINDINGS))
    channel.start_consuming()


def start_events_consumer_thread() -> threading.Thread:
    thread = threading.Thread(target=_consume_loop, name="notification-events", daemon=True)
    thread.start()
    return thread
