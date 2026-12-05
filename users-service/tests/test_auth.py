from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app


def _make_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), Session


def test_register_and_login():
    client, _session = _make_client()
    with patch("app.api.routes.publish_event"), patch("app.api.routes.count_matching_deals", return_value=0):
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
        app.dependency_overrides.clear()


def test_admin_can_set_manager_role():
    from app.services.seed import ensure_admin

    client, Session = _make_client()
    db = Session()
    ensure_admin(db)
    db.close()

    with patch("app.api.routes.publish_event"), patch("app.api.routes.count_matching_deals", return_value=0):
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

    with patch("app.api.routes.publish_event"):
        patch_resp = client.patch(
            f"/api/v1/users/{target['id']}/role",
            json={"role": "manager"},
            headers={"Authorization": f"Bearer {token}"},
        )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["role"] == "manager"
    app.dependency_overrides.clear()