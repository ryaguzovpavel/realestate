from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from notification_service.app.core.config import settings
from notification_service.app.core.database import async_database_url

_engine = None
WorkerSessionLocal: async_sessionmaker[AsyncSession] | None = None


def init_worker_db() -> None:
    global _engine, WorkerSessionLocal
    if WorkerSessionLocal is not None:
        return
    _engine = create_async_engine(async_database_url(settings.database_url), pool_pre_ping=True)
    WorkerSessionLocal = async_sessionmaker(_engine, expire_on_commit=False, class_=AsyncSession)
