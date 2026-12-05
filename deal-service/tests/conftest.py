import uuid
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import routes as deal_routes
from app.clients.property_client import PropertyNotFoundError, PropertyNotPublishedError, PropertyServiceUnavailableError
from app.core.database import Base, get_db
from app.api.routes import router as deals_router
from app.clients.property_client import PropertyBrokerClient

PUBLISHED_PROPERTY = {
    "id": str(uuid.uuid4()),
    "address": "г. Пермь, ул. Ленина, д. 58",
    "agent_name": "Иванова А.С.",
    "status": "published",
}


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def mock_property_client():
    mock = MagicMock()
    mock.get_published_property.return_value = PUBLISHED_PROPERTY.copy()
    deal_routes.property_client = mock
    yield mock
    deal_routes.property_client = PropertyBrokerClient()


@pytest.fixture()
def client(db_session, mock_property_client, monkeypatch):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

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