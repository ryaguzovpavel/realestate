import asyncio
import threading
from collections.abc import Coroutine
from typing import TypeVar

T = TypeVar("T")

_loop: asyncio.AbstractEventLoop | None = None
_started = threading.Event()


def _loop_runner() -> None:
    global _loop
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    _loop = loop
    from notification_service.app.core.worker_database import init_worker_db

    init_worker_db()
    _started.set()
    loop.run_forever()


def _ensure_loop() -> asyncio.AbstractEventLoop:
    global _loop
    if _loop is None:
        threading.Thread(target=_loop_runner, name="async-runner", daemon=True).start()
        if not _started.wait(timeout=10):
            raise RuntimeError("Не удалось запустить фоновый event loop")
    assert _loop is not None
    return _loop


def run_async(coro: Coroutine[object, object, T]) -> T:
    loop = _ensure_loop()
    return asyncio.run_coroutine_threadsafe(coro, loop).result(timeout=60)
