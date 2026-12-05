import json
import time
import uuid
from uuid import UUID

import pika

from deal_service.app.core.config import settings
from deal_service.app.messaging.contracts import QUEUE_PROPERTY_RPC


class PropertyNotFoundError(Exception):
    pass


class PropertyNotPublishedError(Exception):
    pass


class PropertyServiceUnavailableError(Exception):
    pass


class PropertyBrokerClient:
    """Запрос данных объекта через RabbitMQ RPC (очередь property.rpc.get)."""

    def __init__(self, rabbitmq_url: str | None = None, timeout_sec: float = 8.0) -> None:
        self._url = rabbitmq_url or settings.rabbitmq_url
        self._timeout_sec = timeout_sec

    def get_published_property(self, property_id: UUID) -> dict:
        try:
            params = pika.URLParameters(self._url)
            connection = pika.BlockingConnection(params)
        except pika.exceptions.AMQPError as exc:
            raise PropertyServiceUnavailableError("Брокер сообщений недоступен") from exc

        channel = connection.channel()
        channel.queue_declare(queue=QUEUE_PROPERTY_RPC, durable=True)
        result = channel.queue_declare(queue="", exclusive=True)
        callback_queue = result.method.queue
        correlation_id = str(uuid.uuid4())
        response_body: dict | None = None

        def on_response(_ch, _method, props, body: bytes) -> None:
            nonlocal response_body
            if props.correlation_id == correlation_id:
                response_body = json.loads(body.decode("utf-8"))

        channel.basic_consume(queue=callback_queue, on_message_callback=on_response, auto_ack=True)
        channel.basic_publish(
            exchange="",
            routing_key=QUEUE_PROPERTY_RPC,
            properties=pika.BasicProperties(
                reply_to=callback_queue,
                correlation_id=correlation_id,
                content_type="application/json",
            ),
            body=json.dumps({"action": "get_property", "property_id": str(property_id)}),
        )

        deadline = time.monotonic() + self._timeout_sec
        while response_body is None and time.monotonic() < deadline:
            connection.process_data_events(time_limit=0.5)

        connection.close()

        if response_body is None:
            raise PropertyServiceUnavailableError("Property Service не ответил по RPC (таймаут)")

        status = response_body.get("status")
        if status == "ok":
            return response_body["property"]
        if status == "not_found":
            raise PropertyNotFoundError(response_body.get("message", "Объект не найден"))
        if status == "not_published":
            raise PropertyNotPublishedError(response_body.get("message", "Объект не опубликован"))
        raise PropertyServiceUnavailableError(response_body.get("message", "Ошибка RPC Property Service"))
