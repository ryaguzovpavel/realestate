import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as properties_router
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.messaging.replay import start_replay_published_events_thread
from app.messaging.rpc_server import start_rpc_consumer_thread
from app.seed import seed_properties

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_properties(db)
    finally:
        db.close()
    start_rpc_consumer_thread()
    start_replay_published_events_thread()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(properties_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.service_name}