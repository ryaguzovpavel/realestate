# ИС агентства недвижимости (микросервисы)

Два независимых сервиса с **отдельными БД** и взаимодействием по HTTP:

| Сервис | Порт | БД |
|--------|------|-----|
| Property Service | 8001 | PostgreSQL :5434 |
| Deal Service | 8002 | PostgreSQL :5435 |
| Frontend (nginx) | 3000 | — |

**RabbitMQ** (`:5672`, UI управления: http://localhost:15672, `guest` / `guest`):

- **RPC** (очередь `property.rpc.get`): Deal запрашивает объект у Property при создании сделки — без HTTP между сервисами.
- **События** (topic `realestate.events`): `property.published` → Deal обновляет локальную проекцию `property_cache`; `deal.created` публикуется после создания сделки.

## Запуск

```bash
docker compose up --build
```

Открыть: http://localhost:3000

Swagger: http://localhost:8001/docs , http://localhost:8002/docs

## Unit-тесты

Без Docker и RabbitMQ: in-memory SQLite, брокер и `publish_event` замоканы.

```bash
source .venv/bin/activate
pip install -r requirements-dev.txt
cd property-service && pytest -q
cd ../deal-service && pytest -q
```

## Локальная разработка (venv)

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

Переменные окружения для сервисов — см. `property-service/app/core/config.py` и `deal-service/app/core/config.py`.