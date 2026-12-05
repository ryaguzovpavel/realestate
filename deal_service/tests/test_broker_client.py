import json
import uuid
from unittest.mock import MagicMock, patch

import pytest

from deal_service.app.clients.property_client import (
    PropertyBrokerClient,
    PropertyNotFoundError,
    PropertyNotPublishedError,
    PropertyServiceUnavailableError,
)


def test_rpc_success():
    property_id = uuid.uuid4()
    response_payload = {
        "status": "ok",
        "property": {
            "id": str(property_id),
            "address": "адрес",
            "agent_name": "агент",
            "status": "published",
        },
    }

    connection = MagicMock()
    channel = MagicMock()
    connection.channel.return_value = channel
    channel.queue_declare.side_effect = [
        MagicMock(method=MagicMock(queue="property.rpc.get")),
        MagicMock(method=MagicMock(queue="callback-q")),
    ]

    def publish_side_effect(exchange, routing_key, properties, body):
        payload = json.loads(body)
        assert payload["property_id"] == str(property_id)
        callback = channel.basic_consume.call_args.kwargs["on_message_callback"]
        callback(channel, None, properties, json.dumps(response_payload).encode())

    channel.basic_publish.side_effect = publish_side_effect

    with patch("deal_service.app.clients.property_client.pika.BlockingConnection", return_value=connection):
        client = PropertyBrokerClient(timeout_sec=2.0)
        data = client.get_published_property(property_id)

    assert data["address"] == "адрес"
    connection.close.assert_called_once()


def test_rpc_not_found():
    property_id = uuid.uuid4()
    response_payload = {"status": "not_found", "message": "Объект не найден"}

    connection = MagicMock()
    channel = MagicMock()
    connection.channel.return_value = channel
    channel.queue_declare.side_effect = [
        MagicMock(method=MagicMock(queue="property.rpc.get")),
        MagicMock(method=MagicMock(queue="callback-q")),
    ]

    def publish_side_effect(exchange, routing_key, properties, body):
        callback = channel.basic_consume.call_args.kwargs["on_message_callback"]
        callback(channel, None, properties, json.dumps(response_payload).encode())

    channel.basic_publish.side_effect = publish_side_effect

    with patch("deal_service.app.clients.property_client.pika.BlockingConnection", return_value=connection):
        client = PropertyBrokerClient(timeout_sec=2.0)
        with pytest.raises(PropertyNotFoundError):
            client.get_published_property(property_id)


def test_rpc_not_published():
    property_id = uuid.uuid4()
    response_payload = {"status": "not_published", "message": "не опубликован"}

    connection = MagicMock()
    channel = MagicMock()
    connection.channel.return_value = channel
    channel.queue_declare.side_effect = [
        MagicMock(method=MagicMock(queue="property.rpc.get")),
        MagicMock(method=MagicMock(queue="callback-q")),
    ]

    def publish_side_effect(exchange, routing_key, properties, body):
        callback = channel.basic_consume.call_args.kwargs["on_message_callback"]
        callback(channel, None, properties, json.dumps(response_payload).encode())

    channel.basic_publish.side_effect = publish_side_effect

    with patch("deal_service.app.clients.property_client.pika.BlockingConnection", return_value=connection):
        client = PropertyBrokerClient(timeout_sec=2.0)
        with pytest.raises(PropertyNotPublishedError):
            client.get_published_property(property_id)


def test_rpc_timeout():
    connection = MagicMock()
    channel = MagicMock()
    connection.channel.return_value = channel
    channel.queue_declare.side_effect = [
        MagicMock(method=MagicMock(queue="property.rpc.get")),
        MagicMock(method=MagicMock(queue="callback-q")),
    ]

    with patch("deal_service.app.clients.property_client.pika.BlockingConnection", return_value=connection):
        client = PropertyBrokerClient(timeout_sec=0.1)
        with pytest.raises(PropertyServiceUnavailableError, match="таймаут"):
            client.get_published_property(uuid.uuid4())
