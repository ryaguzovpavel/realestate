import json
from typing import Any

import pika

from property_service.app.core.config import settings
from property_service.app.messaging.contracts import EXCHANGE_EVENTS


def publish_event(routing_key: str, payload: dict[str, Any]) -> None:
    params = pika.URLParameters(settings.rabbitmq_url)
    with pika.BlockingConnection(params) as connection:
        channel = connection.channel()
        channel.exchange_declare(exchange=EXCHANGE_EVENTS, exchange_type="topic", durable=True)
        channel.basic_publish(
            exchange=EXCHANGE_EVENTS,
            routing_key=routing_key,
            body=json.dumps(payload, default=str),
            properties=pika.BasicProperties(content_type="application/json", delivery_mode=2),
        )
