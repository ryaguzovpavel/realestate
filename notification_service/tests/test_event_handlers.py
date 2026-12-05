import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from notification_service.app.core.database import Base
from notification_service.app.models.notification import InAppNotification
from notification_service.app.services.event_handlers import (
    handle_deal_created,
    handle_deal_status_changed,
    handle_user_registered,
)


@pytest.fixture()
async def db():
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


@pytest.mark.asyncio
async def test_deal_created_notifies_client_and_agent(db):
    await handle_deal_created(
        db,
        {
            "deal_id": "d1",
            "property_address": "ул. Ленина",
            "client_name": "Павел Р",
            "agent_name": "Иванова А.С.",
            "amount": 1000000,
        },
    )
    await db.commit()
    from sqlalchemy import select

    result = await db.execute(select(InAppNotification))
    recipients = {r.recipient for r in result.scalars().all()}
    assert recipients == {"Павел Р", "Иванова А.С."}


@pytest.mark.asyncio
async def test_deal_status_changed(db):
    await handle_deal_status_changed(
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
    await db.commit()
    from sqlalchemy import func, select

    count = await db.scalar(select(func.count()).select_from(InAppNotification))
    assert count == 2


@pytest.mark.asyncio
async def test_user_registered_notification(db):
    await handle_user_registered(
        db,
        {"user_id": "11111111-1111-1111-1111-111111111111", "full_name": "Павел Р"},
    )
    await db.commit()
    from sqlalchemy import select

    result = await db.execute(select(InAppNotification))
    row = result.scalar_one()
    assert row.event_type == "user.registered"
    assert row.recipient == "Павел Р"
