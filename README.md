# ИС агентства недвижимости (микросервисы)

Два независимых сервиса с **отдельными БД** и взаимодействием по HTTP:

| Сервис | Порт | БД |
|--------|------|-----|
| Property Service | 8001 | PostgreSQL :5434 |
| Deal Service | 8002 | PostgreSQL :5435 |
| Reporting Service | 8003 | PostgreSQL :5436 |
| Notification Service | 8004 | PostgreSQL :5437 |
| Users Service | 8005 | PostgreSQL :5438 |
| Frontend (nginx) | 3000 | — |

**RabbitMQ** (`:5672`, UI управления: http://localhost:15672, `guest` / `guest`):

- **RPC** (очередь `property.rpc.get`): Deal запрашивает объект у Property при создании сделки — без HTTP между сервисами.
- **События** (topic `realestate.events`): `property.published` → Deal обновляет локальную проекцию `property_cache`; `deal.created` публикуется после создания сделки; `user.registered` / `user.linked` / `user.role_changed` → Notification Service.

### Users Service

Регистрация, JWT-вход, роли (`client`, `agent`, `manager`, `admin`). При старте создаётся администратор (переменные `ADMIN_EMAIL` / `ADMIN_PASSWORD` в `docker-compose.yml`). Администратор назначает менеджеров через API или раздел «Аккаунт» на сайте.

После регистрации Users Service публикует события в RabbitMQ; при совпадении ФИО со сделками в Deal Service — событие `user.linked`.

## Запуск

```bash
docker compose up --build
```

Открыть: http://localhost:3000

Swagger: http://localhost:8001/docs , http://localhost:8002/docs

Доступ к БД во всех сервисах — **асинхронный SQLAlchemy 2.x** (`create_async_engine`, `AsyncSession`), драйвер **asyncpg** (`postgresql+asyncpg://...`). Обработчики HTTP — `async def`; потоки RabbitMQ вызывают `asyncio.run(...)` для работы с той же async-сессией.

## Unit-тесты

Без Docker и RabbitMQ: in-memory SQLite, брокер и `publish_event` замоканы.

```bash
source .venv/bin/activate
pip install -r requirements-dev.txt
cd property-service && pytest -q
cd ../deal-service && pytest -q
cd ../reporting-service && pytest -q
cd ../notification-service && pytest -q
cd ../users-service && pytest -q
```

При обновлении схемы БД (новые колонки) для уже существующих томов PostgreSQL может понадобиться `docker compose down -v` или ручной `ALTER TABLE`.

## Локальная разработка (venv)

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

Переменные окружения для сервисов — см. `property-service/app/core/config.py` и `deal-service/app/core/config.py`.