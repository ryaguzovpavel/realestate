from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from property_service.app.models.property import Property

SEED_ROWS = [
    {
        "address": "г. Пермь, ул. Ленина, д. 58",
        "type": "apartment",
        "area": 62.5,
        "price": 6_500_000,
        "status": "published",
        "description": "Двушка в центре, ремонт 2023",
        "agent_name": "Иванова А.С.",
        "district": "Ленинский",
    },
    {
        "address": "г. Пермь, ул. Мира, д. 12",
        "type": "apartment",
        "area": 38.0,
        "price": 4_200_000,
        "status": "published",
        "description": "Студия рядом с парком",
        "agent_name": "Петров Д.В.",
        "district": "Свердловский",
    },
    {
        "address": "г. Пермь, ш. Космонавтов, д. 180",
        "type": "house",
        "area": 145.0,
        "price": 12_800_000,
        "status": "published",
        "description": "Коттедж с участком 8 соток",
        "agent_name": "Сидорова М.К.",
        "district": "Индустриальный",
    },
    {
        "address": "г. Пермь, ул. Комсомольский пр., д. 45",
        "type": "commercial",
        "area": 210.0,
        "price": 18_000_000,
        "status": "published",
        "description": "Помещение под офис или торговлю",
        "agent_name": "Иванова А.С.",
        "district": "Мотовилихинский",
    },
    {
        "address": "г. Пермь, ул. Гагарина, д. 9",
        "type": "apartment",
        "area": 54.0,
        "price": 5_100_000,
        "status": "draft",
        "description": "Черновик объявления",
        "agent_name": "Петров Д.В.",
        "district": "Орджоникидзевский",
    },
]


async def seed_properties(db: AsyncSession) -> None:
    count = await db.scalar(select(func.count()).select_from(Property))
    if count and count > 0:
        return
    now = datetime.now(UTC)
    for row in SEED_ROWS:
        prop = Property(**row)
        if row["status"] == "published":
            prop.published_at = now
        db.add(prop)
    await db.commit()
