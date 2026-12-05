import uuid
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.api import routes as deal_routes
from app.clients.property_client import PropertyBrokerClient, PropertyNotFoundError, PropertyNotPublishedError, PropertyServiceUnavailableError
from app.core.database import Base, get_db
from app.api.routes import router as deals_router

PUBLISHED_PROPERTY = {
    "id": str(uuid.uuid4()),
    "address": "г. Пермь, ул. Ленина, д. 58",
    "agent_name": "Иванова А.С.",
    "status": "published",
}


@pytest.fixture()
async def db_session():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with session_factory() as session:
        yield session
    await engine.dispose()


@pytest.fixture()
def mock_property_client():
    mock = MagicMock()
    mock.get_published_property.return_value = PUBLISHED_PROPERTY.copy()
    deal_routes.property_client = mock
    yield mock
    deal_routes.property_client = PropertyBrokerClient()


@pytest.fixture()
def client(db_session, mock_property_client, monkeypatch):
    async def override_get_db():
        yield db_session

    monkeypatch.setattr(deal_routes, "publish_event", lambda *args, **kwargs: None)

    test_app = FastAPI()
    test_app.include_router(deals_router)
    test_app.dependency_overrides[get_db] = override_get_db
    with TestClient(test_app) as test_client:
        yield test_client
    test_app.dependency_overrides.clear()


def deal_payload(property_id: uuid.UUID | str | None = None, **overrides):
    data = {
        "property_id": str(property_id or uuid.uuid4()),
        "client_name": "Павел Р",
        "amount": 5_000_000,
        "commission_strategy": "percent",
    }
    data.update(overrides)
    return data