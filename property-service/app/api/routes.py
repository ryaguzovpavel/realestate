from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.property import Property
from app.messaging.contracts import ROUTING_PROPERTY_PUBLISHED
from app.messaging.publisher import publish_event
from app.schemas.property import PropertyCreate, PropertyOut

router = APIRouter(prefix="/api/v1/properties", tags=["properties"])


@router.get("", response_model=list[PropertyOut])
def list_properties(
    status: str | None = Query(default=None, description="draft | published | archived"),
    type: str | None = Query(default=None, alias="type"),
    district: str | None = None,
    db: Session = Depends(get_db),
) -> list[Property]:
    query = db.query(Property).order_by(Property.created_at.desc())
    if status:
        query = query.filter(Property.status == status)
    if type:
        query = query.filter(Property.type == type)
    if district:
        query = query.filter(Property.district.ilike(f"%{district}%"))
    return query.all()


@router.get("/{property_id}", response_model=PropertyOut)
def get_property(property_id: UUID, db: Session = Depends(get_db)) -> Property:
    prop = db.get(Property, property_id)
    if prop is None:
        raise HTTPException(status_code=404, detail="Объект не найден")
    return prop


@router.post("", response_model=PropertyOut, status_code=201)
def create_property(data: PropertyCreate, db: Session = Depends(get_db)) -> Property:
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
    db.commit()
    db.refresh(prop)
    return prop


@router.post("/{property_id}/publish", response_model=PropertyOut)
def publish_property(property_id: UUID, db: Session = Depends(get_db)) -> Property:
    prop = db.get(Property, property_id)
    if prop is None:
        raise HTTPException(status_code=404, detail="Объект не найден")
    if prop.status == "archived":
        raise HTTPException(status_code=400, detail="Архивный объект нельзя опубликовать")
    prop.status = "published"
    prop.published_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(prop)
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