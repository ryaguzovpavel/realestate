from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from users_service.app.api.routes import router
from users_service.app.core.config import settings
from users_service.app.core.database import Base, get_db
from users_service.app.services.seed import ensure_admin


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
def client(db_session):
    async def override_get_db():
        yield db_session

    test_app = FastAPI()
    test_app.include_router(router)
    test_app.dependency_overrides[get_db] = override_get_db
    with TestClient(test_app) as test_client:
        yield test_client
    test_app.dependency_overrides.clear()


def test_register_and_login(client):
    with (
        patch("users_service.app.api.routes.publish_event"),
        patch("users_service.app.api.routes.count_matching_deals", return_value=0),
    ):
        reg = client.post(
            "/api/v1/auth/register",
            json={"email": "user@example.com", "password": "secret123", "full_name": "Тестов П."},
        )
        assert reg.status_code == 201
        assert reg.json()["role"] == "client"

        login = client.post(
            "/api/v1/auth/login",
            json={"email": "user@example.com", "password": "secret123"},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]

        me = client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["full_name"] == "Тестов П."


@pytest.mark.asyncio
async def test_admin_can_set_manager_role(client, db_session):
    await ensure_admin(db_session)

    with (
        patch("users_service.app.api.routes.publish_event"),
        patch("users_service.app.api.routes.count_matching_deals", return_value=0),
    ):
        client.post(
            "/api/v1/auth/register",
            json={"email": "client@example.com", "password": "secret123", "full_name": "Клиент К."},
        )

    login_admin = client.post(
        "/api/v1/auth/login",
        json={"email": settings.admin_email, "password": settings.admin_password},
    )
    assert login_admin.status_code == 200
    token = login_admin.json()["access_token"]

    users = client.get("/api/v1/users", headers={"Authorization": f"Bearer {token}"})
    assert users.status_code == 200
    target = next(u for u in users.json() if u["email"] == "client@example.com")

    with patch("users_service.app.api.routes.publish_event"):
        patch_resp = client.patch(
            f"/api/v1/users/{target['id']}/role",
            json={"role": "manager"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["role"] == "manager"
