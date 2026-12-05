from sqlalchemy.ext.asyncio import AsyncSession

from notification_service.app.models.notification import InAppNotification


def _parse_user_id(value: str | None) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    return text or None


def _create(
    db: AsyncSession,
    *,
    recipient: str,
    title: str,
    body: str,
    event_type: str,
    entity_id: str | None,
    recipient_user_id: str | None = None,
) -> None:
    name = (recipient or "").strip()
    if not name and recipient_user_id is None:
        return
    if not name and recipient_user_id is not None:
        name = recipient_user_id
    db.add(
        InAppNotification(
            recipient=name,
            recipient_user_id=recipient_user_id,
            title=title,
            body=body,
            event_type=event_type,
            entity_id=entity_id,
            is_read=False,
        )
    )


async def handle_property_published(db: AsyncSession, payload: dict) -> None:
    agent = payload.get("agent_name", "")
    address = payload.get("address", "объект")
    _create(
        db,
        recipient=agent,
        title="Объект опубликован",
        body=f"В каталоге опубликован объект: {address}",
        event_type="property.published",
        entity_id=payload.get("id"),
        recipient_user_id=_parse_user_id(payload.get("agent_user_id")),
    )


async def handle_deal_created(db: AsyncSession, payload: dict) -> None:
    address = payload.get("property_address", "")
    deal_id = payload.get("deal_id")
    amount = payload.get("amount")
    client = payload.get("client_name", "")
    agent = payload.get("agent_name", "")

    _create(
        db,
        recipient=client,
        title="Сделка открыта",
        body=f"По объекту {address} открыта сделка на {amount} ₽",
        event_type="deal.created",
        entity_id=deal_id,
        recipient_user_id=_parse_user_id(payload.get("client_user_id")),
    )
    _create(
        db,
        recipient=agent,
        title="Новая сделка",
        body=f"Клиент {client}: сделка по {address}",
        event_type="deal.created",
        entity_id=deal_id,
        recipient_user_id=_parse_user_id(payload.get("agent_user_id")),
    )


async def handle_deal_status_changed(db: AsyncSession, payload: dict) -> None:
    deal_id = payload.get("deal_id")
    address = payload.get("property_address", "")
    old_status = payload.get("old_status")
    new_status = payload.get("new_status")
    client = payload.get("client_name", "")
    agent = payload.get("agent_name", "")
    text = f"Сделка по {address}: {old_status} → {new_status}"

    _create(
        db,
        recipient=client,
        title="Статус сделки изменён",
        body=text,
        event_type="deal.status_changed",
        entity_id=deal_id,
        recipient_user_id=_parse_user_id(payload.get("client_user_id")),
    )
    _create(
        db,
        recipient=agent,
        title="Обновление сделки",
        body=text,
        event_type="deal.status_changed",
        entity_id=deal_id,
        recipient_user_id=_parse_user_id(payload.get("agent_user_id")),
    )


async def handle_user_registered(db: AsyncSession, payload: dict) -> None:
    user_id = _parse_user_id(payload.get("user_id"))
    full_name = payload.get("full_name", "пользователь")
    _create(
        db,
        recipient=full_name,
        title="Добро пожаловать",
        body="Вы зарегистрированы в ИС агентства. Здесь будут появляться уведомления о сделках и ролях.",
        event_type="user.registered",
        entity_id=payload.get("user_id"),
        recipient_user_id=user_id,
    )


async def handle_user_role_changed(db: AsyncSession, payload: dict) -> None:
    user_id = _parse_user_id(payload.get("user_id"))
    full_name = payload.get("full_name", "")
    new_role = payload.get("new_role", "")
    labels = {"manager": "менеджер", "agent": "агент", "client": "клиент"}
    label = labels.get(new_role, new_role)
    _create(
        db,
        recipient=full_name,
        title="Роль обновлена",
        body=f"Администратор назначил вам роль: {label}.",
        event_type="user.role_changed",
        entity_id=payload.get("user_id"),
        recipient_user_id=user_id,
    )


async def handle_user_linked(db: AsyncSession, payload: dict) -> None:
    user_id = _parse_user_id(payload.get("user_id"))
    full_name = payload.get("full_name", "")
    count = int(payload.get("linked_deals_count") or 0)
    if count <= 0:
        return
    _create(
        db,
        recipient=full_name,
        title="Связь со сделками",
        body=f"По вашему ФИО найдено сделок: {count}. Новые уведомления по ним будут приходить в этот аккаунт.",
        event_type="user.linked",
        entity_id=payload.get("user_id"),
        recipient_user_id=user_id,
    )


HANDLERS = {
    "property.published": handle_property_published,
    "deal.created": handle_deal_created,
    "deal.status_changed": handle_deal_status_changed,
    "user.registered": handle_user_registered,
    "user.role_changed": handle_user_role_changed,
    "user.linked": handle_user_linked,
}


async def dispatch_event(db: AsyncSession, routing_key: str, payload: dict) -> None:
    handler = HANDLERS.get(routing_key)
    if handler is None:
        return
    await handler(db, payload)
    await db.commit()
