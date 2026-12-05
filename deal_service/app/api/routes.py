from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from deal_service.app.clients.property_client import (
    PropertyBrokerClient,
    PropertyNotFoundError,
    PropertyNotPublishedError,
    PropertyServiceUnavailableError,
)
from deal_service.app.core.database import get_db
from deal_service.app.domain.commission import strategy_for
from deal_service.app.domain.status import advance_status
from deal_service.app.messaging.contracts import ROUTING_DEAL_CREATED, ROUTING_DEAL_STATUS_CHANGED
from deal_service.app.messaging.publisher import publish_event
from deal_service.app.models.deal import Deal, DealHistory
from deal_service.app.schemas.deal import DealCreate, DealOut

router = APIRouter(prefix="/api/v1/deals", tags=["deals"])
property_client = PropertyBrokerClient()


async def _load_deal(db: AsyncSession, deal_id: UUID) -> Deal:
    stmt = select(Deal).options(joinedload(Deal.history)).where(Deal.id == deal_id)
    result = await db.execute(stmt)
    deal = result.unique().scalar_one_or_none()
    if deal is None:
        raise HTTPException(status_code=404, detail="Сделка не найдена")
    return deal


@router.get("", response_model=list[DealOut])
async def list_deals(db: AsyncSession = Depends(get_db)) -> list[Deal]:
    stmt = select(Deal).options(joinedload(Deal.history)).order_by(Deal.created_at.desc())
    result = await db.execute(stmt)
    return list(result.unique().scalars().all())


@router.get("/{deal_id}", response_model=DealOut)
async def get_deal(deal_id: UUID, db: AsyncSession = Depends(get_db)) -> Deal:
    return await _load_deal(db, deal_id)


@router.post("", response_model=DealOut, status_code=201)
async def create_deal(data: DealCreate, db: AsyncSession = Depends(get_db)) -> Deal:
    try:
        prop = property_client.get_published_property(data.property_id)
    except PropertyNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PropertyNotPublishedError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except PropertyServiceUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    try:
        strategy = strategy_for(data.commission_strategy)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    deal = Deal(
        property_id=data.property_id,
        property_address=prop["address"],
        client_name=data.client_name.strip(),
        client_user_id=data.client_user_id,
        agent_name=prop["agent_name"],
        amount=data.amount,
        commission=strategy.calculate(data.amount),
        commission_strategy=strategy.name,
        status="new",
    )
    db.add(deal)
    await db.flush()
    db.add(
        DealHistory(
            deal_id=deal.id,
            old_status="",
            new_status="new",
            comment="Сделка создана",
        )
    )
    await db.commit()
    deal = await _load_deal(db, deal.id)
    publish_event(
        ROUTING_DEAL_CREATED,
        {
            "deal_id": str(deal.id),
            "property_id": str(deal.property_id),
            "property_address": deal.property_address,
            "client_name": deal.client_name,
            "client_user_id": str(deal.client_user_id) if deal.client_user_id else None,
            "agent_name": deal.agent_name,
            "amount": float(deal.amount),
            "status": deal.status,
        },
    )
    return deal


@router.post("/{deal_id}/advance", response_model=DealOut)
async def advance_deal(deal_id: UUID, db: AsyncSession = Depends(get_db)) -> Deal:
    deal = await db.get(Deal, deal_id)
    if deal is None:
        raise HTTPException(status_code=404, detail="Сделка не найдена")
    try:
        new_status = advance_status(deal.status)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    old_status = deal.status
    history = DealHistory(
        deal_id=deal.id,
        old_status=old_status,
        new_status=new_status,
        comment="Смена статуса",
    )
    deal.status = new_status
    if new_status == "closed":
        deal.closed_at = datetime.now(UTC)
    db.add(history)
    await db.commit()
    publish_event(
        ROUTING_DEAL_STATUS_CHANGED,
        {
            "deal_id": str(deal.id),
            "property_address": deal.property_address,
            "client_name": deal.client_name,
            "client_user_id": str(deal.client_user_id) if deal.client_user_id else None,
            "agent_name": deal.agent_name,
            "old_status": old_status,
            "new_status": new_status,
        },
    )
    return await _load_deal(db, deal.id)
