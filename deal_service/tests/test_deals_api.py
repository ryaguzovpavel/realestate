import uuid

import pytest
from sqlalchemy import func, select
from tests.conftest import deal_payload

from deal_service.app.clients.property_client import (
    PropertyNotFoundError,
    PropertyNotPublishedError,
    PropertyServiceUnavailableError,
)
from deal_service.app.models.deal import Deal


def test_list_deals_empty(client):
    response = client.get("/api/v1/deals")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_create_deal_success(client, mock_property_client, db_session):
    property_id = uuid.uuid4()
    mock_property_client.get_published_property.return_value = {
        "id": str(property_id),
        "address": "г. Пермь, ул. Ленина, д. 58",
        "agent_name": "Иванова А.С.",
        "status": "published",
    }

    response = client.post("/api/v1/deals", json=deal_payload(property_id=property_id))
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "new"
    assert body["commission"] == 150_000.0
    assert body["commission_strategy"] == "percent"
    assert len(body["history"]) == 1
    count = await db_session.scalar(select(func.count()).select_from(Deal))
    assert count == 1


def test_create_deal_fixed_commission(client, mock_property_client):
    response = client.post(
        "/api/v1/deals",
        json=deal_payload(commission_strategy="fixed", amount=1_000),
    )
    assert response.status_code == 201
    assert response.json()["commission"] == 50_000.0


def test_create_deal_invalid_amount_zero(client):
    response = client.post("/api/v1/deals", json=deal_payload(amount=0))
    assert response.status_code == 422


def test_create_deal_invalid_amount_negative(client):
    response = client.post("/api/v1/deals", json=deal_payload(amount=-100))
    assert response.status_code == 422


def test_create_deal_invalid_commission_strategy(client):
    response = client.post(
        "/api/v1/deals",
        json=deal_payload(commission_strategy="string"),
    )
    assert response.status_code == 422


def test_create_deal_invalid_property_id_format(client):
    response = client.post(
        "/api/v1/deals",
        json=deal_payload(property_id="not-a-uuid"),
    )
    assert response.status_code == 422


def test_create_deal_property_not_found(client, mock_property_client):
    mock_property_client.get_published_property.side_effect = PropertyNotFoundError("Объект не найден")
    response = client.post("/api/v1/deals", json=deal_payload())
    assert response.status_code == 404


def test_create_deal_property_not_published(client, mock_property_client):
    mock_property_client.get_published_property.side_effect = PropertyNotPublishedError("не опубликован")
    response = client.post("/api/v1/deals", json=deal_payload())
    assert response.status_code == 400


def test_create_deal_broker_unavailable(client, mock_property_client):
    mock_property_client.get_published_property.side_effect = PropertyServiceUnavailableError("брокер недоступен")
    response = client.post("/api/v1/deals", json=deal_payload())
    assert response.status_code == 503


def test_get_deal_not_found(client):
    response = client.get(f"/api/v1/deals/{uuid.uuid4()}")
    assert response.status_code == 404


def test_advance_deal_happy_path(client, mock_property_client):
    created = client.post("/api/v1/deals", json=deal_payload()).json()
    deal_id = created["id"]

    in_progress = client.post(f"/api/v1/deals/{deal_id}/advance").json()
    assert in_progress["status"] == "in_progress"

    closed = client.post(f"/api/v1/deals/{deal_id}/advance").json()
    assert closed["status"] == "closed"
    assert closed["closed_at"] is not None


def test_advance_closed_deal_fails(client, mock_property_client):
    created = client.post("/api/v1/deals", json=deal_payload()).json()
    deal_id = created["id"]
    client.post(f"/api/v1/deals/{deal_id}/advance")
    client.post(f"/api/v1/deals/{deal_id}/advance")

    response = client.post(f"/api/v1/deals/{deal_id}/advance")
    assert response.status_code == 400
    assert "Закрытую" in response.json()["detail"]
