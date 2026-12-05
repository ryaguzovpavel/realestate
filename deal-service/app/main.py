import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as deals_router
from app.core.config import settings
from app.core.database import Base, engine
from sqlalchemy import text

from app.messaging.property_events_consumer import start_property_events_consumer_thread

logging.basicConfig(level=logging.INFO)


def _ensure_schema() -> None:
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE deals ADD COLUMN IF NOT EXISTS client_user_id UUID"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    _ensure_schema()
    start_property_events_consumer_thread()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(deals_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.service_name}