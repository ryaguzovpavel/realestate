import uuid

import pytest
from sqlalchemy import func, select

from property_service.app.models.property import Property


def _payload(**overrides):
    data = {
        "address": "г. Пермь, ул. Тестовая, д. 1",
        "type": "apartment",
        "area": 45.5,
        "price": 3_000_000,
        "description": "Тест",
        "agent_name": "Тестов А.А.",
        "district": "Ленинский",
    }
    data.update(overrides)
    return data


def test_list_properties_empty(client):
    response = client.get("/api/v1/properties")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_create_property_success(client, db_session):
    response = client.post("/api/v1/properties", json=_payload())
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "draft"
    assert body["address"].startswith("г. Пермь")
    count = await db_session.scalar(select(func.count()).select_from(Property))
    assert count == 1


def test_create_property_boundary_min_area_and_price(client):
    response = client.post(
        "/api/v1/properties",
        json=_payload(area=0.01, price=1),
    )
    assert response.status_code == 201
    body = response.json()
    assert body["area"] == 0.01
    assert body["price"] == 1


def test_create_property_rejects_zero_price(client):
    response = client.post("/api/v1/properties", json=_payload(price=0))
    assert response.status_code == 422


def test_create_property_rejects_negative_area(client):
    response = client.post("/api/v1/properties", json=_payload(area=-1))
    assert response.status_code == 422


def test_get_property_not_found(client):
    missing_id = uuid.uuid4()
    response = client.get(f"/api/v1/properties/{missing_id}")
    assert response.status_code == 404
    assert response.json()["detail"] == "Объект не найден"


def test_publish_property_success(client, db_session):
    created = client.post("/api/v1/properties", json=_payload()).json()
    response = client.post(f"/api/v1/properties/{created['id']}/publish")
    assert response.status_code == 200
    assert response.json()["status"] == "published"
    assert response.json()["published_at"] is not None


@pytest.mark.asyncio
async def test_publish_archived_property_fails(client, db_session):
    prop = Property(
        address="архив",
        type="house",
        area=100,
        price=1_000_000,
        status="archived",
        agent_name="Агент",
        district="",
    )
    db_session.add(prop)
    await db_session.commit()
    await db_session.refresh(prop)

    response = client.post(f"/api/v1/properties/{prop.id}/publish")
    assert response.status_code == 400
    assert "Архивный" in response.json()["detail"]


def test_filter_by_status(client):
    draft = client.post("/api/v1/properties", json=_payload()).json()
    published_payload = _payload(address="опубликованный")
    published = client.post("/api/v1/properties", json=published_payload).json()
    client.post(f"/api/v1/properties/{published['id']}/publish")

    only_published = client.get("/api/v1/properties", params={"status": "published"}).json()
    assert len(only_published) == 1
    assert only_published[0]["id"] == published["id"]

    only_draft = client.get("/api/v1/properties", params={"status": "draft"}).json()
    assert len(only_draft) == 1
    assert only_draft[0]["id"] == draft["id"]
