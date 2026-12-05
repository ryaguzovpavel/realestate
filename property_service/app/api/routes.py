from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from property_service.app.core.database import get_db
from property_service.app.messaging.contracts import ROUTING_PROPERTY_PUBLISHED
from property_service.app.messaging.publisher import publish_event
from property_service.app.models.property import Property
from property_service.app.schemas.property import PropertyCreate, PropertyOut

router = APIRouter(prefix="/api/v1/properties", tags=["properties"])


@router.get("", response_model=list[PropertyOut])
async def list_properties(
    status: str | None = Query(default=None, description="draft | published | archived"),
    type: str | None = Query(default=None, alias="type"),
    district: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[Property]:
    stmt = select(Property).order_by(Property.created_at.desc())
    if status:
        stmt = stmt.where(Property.status == status)
    if type:
        stmt = stmt.where(Property.type == type)
    if district:
        stmt = stmt.where(Property.district.ilike(f"%{district}%"))
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/{property_id}", response_model=PropertyOut)
async def get_property(property_id: UUID, db: AsyncSession = Depends(get_db)) -> Property:
    prop = await db.get(Property, property_id)
    if prop is None:
        raise HTTPException(status_code=404, detail="Объект не найден")
    return prop


@router.post("", response_model=PropertyOut, status_code=201)
async def create_property(data: PropertyCreate, db: AsyncSession = Depends(get_db)) -> Property:
    prop = Property(
        address=data.address,
        type=data.type,
        area=data.area,
        price=data.price,
        description=data.description,
        agent_name=data.agent_name,
        district=data.district,
        status="draft",
    )
    db.add(prop)
    await db.commit()
    await db.refresh(prop)
    return prop


@router.post("/{property_id}/publish", response_model=PropertyOut)
async def publish_property(property_id: UUID, db: AsyncSession = Depends(get_db)) -> Property:
    prop = await db.get(Property, property_id)
    if prop is None:
        raise HTTPException(status_code=404, detail="Объект не найден")
    if prop.status == "archived":
        raise HTTPException(status_code=400, detail="Архивный объект нельзя опубликовать")
    prop.status = "published"
    prop.published_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(prop)
    publish_event(
        ROUTING_PROPERTY_PUBLISHED,
        {
            "id": str(prop.id),
            "address": prop.address,
            "agent_name": prop.agent_name,
            "status": prop.status,
            "type": prop.type,
            "price": float(prop.price),
        },
    )
    return prop
