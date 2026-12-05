# ИС агентства недвижимости (микросервисы)

Учебная микросервисная ИС: отдельная PostgreSQL на сервис, связь через **HTTP** (фронт, отчёты) и **RabbitMQ** (RPC Deal→Property, события).

| Сервис | Порт | Swagger | БД (host) |
|--------|------|---------|-----------|
| Property | 8001 | http://localhost:8001/docs | :5434 |
| Deal | 8002 | http://localhost:8002/docs | :5435 |
| Reporting | 8003 | http://localhost:8003/docs | :5436 |
| Notification | 8004 | http://localhost:8004/docs | :5437 |
| Users | 8005 | http://localhost:8005/docs | :5438 |
| Frontend (nginx) | 3000 | — | — |

**RabbitMQ:** http://localhost:15672 (`guest` / `guest`), AMQP `:5672`.

Стек БД: **SQLAlchemy 2 async** + **asyncpg** (`postgresql+asyncpg://...`).

---

## Запуск

```bash
docker compose up --build -d
```

- Сайт: http://localhost:3000
- После первого старта Property Service в БД появляются **5 объектов** (сид), Users Service — **администратор** (см. ниже).

---

## Администратор (Users Service)

Создаётся при старте `users_service` (значения в `docker-compose.yml`):

| Поле | Значение |
|------|----------|
| **Email** | `admin@perm-realty.example` |
| **Пароль** | `AdminPerm2025!` |

Роль `admin`: список пользователей и назначение ролей `client` / `agent` / `manager`.

---

## База «только объекты»

Очистить сделки, уведомления, отчёты, пользователей и заново залить **только каталог** (5 объектов из сида):

```bash
chmod +x scripts/reset-db-properties-only.sh
./scripts/reset-db-properties-only.sh
```

После скрипта снова есть админ и 5 объектов; сделок и регистраций нет.

**Сид объектов** (если таблица `properties` пуста при старте Property Service):

| Адрес | Тип | Статус | Агент |
|-------|-----|--------|-------|
| ул. Ленина, 58 | apartment | published | Иванова А.С. |
| ул. Мира, 12 | apartment | published | Петров Д.В. |
| ш. Космонавтов, 180 | house | published | Сидорова М.К. |
| Комсомольский пр., 45 | commercial | published | Иванова А.С. |
| ул. Гагарина, 9 | apartment | **draft** | Петров Д.В. |

ID объектов смотрите в ответе `GET /api/v1/properties` (Swagger **8001**).

---

## JWT в Swagger

1. **Users** → `POST /api/v1/auth/login`
   Body: `{"email":"admin@perm-realty.example","password":"AdminPerm2025!"}`
   Скопируйте `access_token`.

2. В Swagger сервисов с защитой (**Users**, **Notification**): кнопка **Authorize** → `Bearer <токен>` (можно с префиксом `Bearer `).

Deal / Property / Reporting в демо **без** JWT на API (доступ открыт).

---

## Сценарий проверки (по шагам)

Порядок удобен после `./scripts/reset-db-properties-only.sh`.

### 1. Property Service — http://localhost:8001/docs

| Шаг | Метод | Что проверить |
|-----|--------|----------------|
| 1 | `GET /api/v1/properties` | Список, 5 записей |
| 2 | `GET /api/v1/properties?status=published` | 4 опубликованных |
| 3 | `GET /api/v1/properties/{id}` | Карточка; `id` из шага 1 |
| 4 | `POST /api/v1/properties` | Новый черновик (`status` станет `draft`) |
| 5 | `POST /api/v1/properties/{id}/publish` | Публикация; уходит событие `property.published` в RabbitMQ |

Пример тела `POST /api/v1/properties`:

```json
{
  "address": "г. Пермь, ул. Тестовая, 1",
  "type": "apartment",
  "area": 50,
  "price": 4000000,
  "description": "Проверка API",
  "agent_name": "Иванова А.С.",
  "district": "Ленинский"
}
```

### 2. Users Service — http://localhost:8005/docs

| Шаг | Метод | Авторизация |
|-----|--------|-------------|
| 1 | `POST /api/v1/auth/login` | Админ → токен |
| 2 | `GET /api/v1/users/me` | Bearer |
| 3 | `POST /api/v1/auth/register` | Без токена — новый `client` |
| 4 | `GET /api/v1/users` | Bearer **admin** — список |
| 5 | `PATCH /api/v1/users/{user_id}/role` | Bearer **admin**, body: `{"role":"manager"}` |

Пример регистрации клиента:

```json
{
  "email": "client@example.com",
  "password": "secret12345",
  "full_name": "Павел Р"
}
```

События: `user.registered`, при совпадении ФИО со сделками — `user.linked`, при смене роли — `user.role_changed`.

### 3. Deal Service — http://localhost:8002/docs

| Шаг | Метод | Заметка |
|-----|--------|---------|
| 1 | `GET /api/v1/deals` | Пусто после reset |
| 2 | `POST /api/v1/deals` | `property_id` — **published** объект с **8001**; RPC в Property через RabbitMQ |
| 3 | `GET /api/v1/deals/{deal_id}` | Детали + `history` |
| 4 | `POST /api/v1/deals/{deal_id}/advance` | `new` → `in_progress` → `closed`; событие `deal.status_changed` |

Пример `POST /api/v1/deals`:

```json
{
  "property_id": "UUID-ОПУБЛИКОВАННОГО-ОБЪЕКТА",
  "client_name": "Павел Р",
  "amount": 6500000,
  "commission_strategy": "percent"
}
```

`commission_strategy`: `percent` (3%) или `fixed` (50 000 ₽).

### 4. Notification Service — http://localhost:8004/docs

Нужен JWT пользователя (логин на **8005**).

| Шаг | Метод |
|-----|--------|
| 1 | `GET /api/v1/notifications` |
| 2 | `GET /api/v1/notifications/unread-count` |
| 3 | `POST /api/v1/notifications/{id}/read` |
| 4 | `POST /api/v1/notifications/read-all` |

Уведомления появляются после событий RabbitMQ: сделка, публикация объекта, регистрация, смена роли, привязка по ФИО.

### 5. Reporting Service — http://localhost:8003/docs

| Шаг | Метод | Результат |
|-----|--------|-----------|
| 1 | `GET /api/v1/reports` | Каталог отчётов |
| 2 | `GET /api/v1/reports/logs` | Журнал выгрузок |
| 3 | `GET /api/v1/reports/properties/export` | Excel по объектам (HTTP → Property) |
| 4 | `GET /api/v1/reports/deals/export` | Excel по сделкам; опционально `date_from`, `date_to` |
| 5 | `GET /api/v1/reports/agents/export` | Агрегация по агентам |
| 6 | `GET /api/v1/reports/revenue/export` | Выручка по месяцам |

В Swagger для export откроется файл или «Download» в ответе.

### 6. Frontend — http://localhost:3000

Раздел **Аккаунт** (вход/регистрация), каталог, сделки, уведомления (с токеном в сессии), отчёты Excel по ссылкам.

---

## RabbitMQ (кратко)

| Тип | Ключ / очередь | Кто |
|-----|----------------|-----|
| RPC | `property.rpc.get` | Deal → Property при создании сделки |
| Event | `property.published` | Property → Deal (кэш), Notification |
| Event | `deal.created`, `deal.status_changed` | Deal → Notification |
| Event | `user.registered`, `user.linked`, `user.role_changed` | Users → Notification |

---

## Unit-тесты

```bash
source .venv/bin/activate
pip install -r requirements-dev.txt
cd property_service && pytest -q
cd ../deal_service && pytest -q
cd ../reporting_service && pytest -q
cd ../notification_service && pytest -q
cd ../users_service && pytest -q
```

---

## Локальная разработка

```bash
source .venv/bin/activate
pip install -r requirements-dev.txt
pre-commit install   # один раз: хуки на git commit
```

Проверка вручную: `pre-commit run --all-files` (ruff, shellcheck, trailing whitespace и др.).

Переменные окружения — `users_service/app/core/config.py` и т.п.; в коде импорты с полным путём: `from users_service.app...`. В Docker — `docker-compose.yml`.
