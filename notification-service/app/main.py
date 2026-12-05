import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.routes import router as notifications_router
from app.core.config import settings
from app.core.database import Base, engine
from app.messaging.consumer import start_events_consumer_thread

logging.basicConfig(level=logging.INFO)


def _ensure_schema(sync_conn) -> None:
    sync_conn.execute(
        text(
            "ALTER TABLE in_app_notifications ADD COLUMN IF NOT EXISTS recipient_user_id VARCHAR(36)"
        )
    )


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_ensure_schema)
    start_events_consumer_thread()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(notifications_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.service_name}