from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.models.notification import InAppNotification
from app.services.event_handlers import (
    handle_deal_created,
    handle_deal_status_changed,
    handle_user_registered,
)


def _session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def test_deal_created_notifies_client_and_agent():
    db = _session()
    handle_deal_created(
        db,
        {
            "deal_id": "d1",
            "property_address": "ул. Ленина",
            "client_name": "Павел Р",
            "agent_name": "Иванова А.С.",
            "amount": 1000000,
        },
    )
    db.commit()
    recipients = {r.recipient for r in db.query(InAppNotification).all()}
    assert recipients == {"Павел Р", "Иванова А.С."}
    db.close()


def test_deal_status_changed():
    db = _session()
    handle_deal_status_changed(
        db,
        {
            "deal_id": "d1",
            "property_address": "ул. Мира",
            "client_name": "Клиент",
            "agent_name": "Агент",
            "old_status": "new",
            "new_status": "in_progress",
        },
    )
    db.commit()
    assert db.query(InAppNotification).count() == 2
    db.close()


def test_user_registered_notification():
    db = _session()
    handle_user_registered(
        db,
        {"user_id": "11111111-1111-1111-1111-111111111111", "full_name": "Павел Р"},
    )
    db.commit()
    row = db.query(InAppNotification).one()
    assert row.event_type == "user.registered"
    assert row.recipient == "Павел Р"
    db.close()