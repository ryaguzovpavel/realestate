from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from notification_service.app.core.database import get_db
from notification_service.app.core.security import TokenUser, get_token_user
from notification_service.app.models.notification import InAppNotification
from notification_service.app.schemas.notification import NotificationOut, UnreadCountOut

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


def _user_conditions(user: TokenUser):
    name = user.full_name.strip()
    return or_(
        InAppNotification.recipient_user_id == user.user_id,
        InAppNotification.recipient == name,
    )


def _owns_notification(row: InAppNotification, user: TokenUser) -> bool:
    if row.recipient_user_id and row.recipient_user_id == user.user_id:
        return True
    return row.recipient.strip() == user.full_name.strip()


@router.get("", response_model=list[NotificationOut])
async def list_notifications(
    user: TokenUser = Depends(get_token_user),
    unread_only: bool = Query(default=False),
    recipient: str | None = Query(default=None, deprecated=True),
    db: AsyncSession = Depends(get_db),
) -> list[InAppNotification]:
    stmt = select(InAppNotification).where(_user_conditions(user))
    if unread_only:
        stmt = stmt.where(InAppNotification.is_read.is_(False))
    stmt = stmt.order_by(InAppNotification.created_at.desc()).limit(100)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/unread-count", response_model=UnreadCountOut)
async def unread_count(
    user: TokenUser = Depends(get_token_user),
    recipient: str | None = Query(default=None, deprecated=True),
    db: AsyncSession = Depends(get_db),
) -> UnreadCountOut:
    stmt = (
        select(func.count())
        .select_from(InAppNotification)
        .where(_user_conditions(user), InAppNotification.is_read.is_(False))
    )
    count = await db.scalar(stmt) or 0
    return UnreadCountOut(recipient=user.full_name, unread=count)


@router.post("/{notification_id}/read", response_model=NotificationOut)
async def mark_read(
    notification_id: UUID,
    user: TokenUser = Depends(get_token_user),
    db: AsyncSession = Depends(get_db),
) -> InAppNotification:
    row = await db.get(InAppNotification, notification_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Уведомление не найдено")
    if not _owns_notification(row, user):
        raise HTTPException(status_code=403, detail="Нет доступа к уведомлению")
    row.is_read = True
    await db.commit()
    await db.refresh(row)
    return row


@router.post("/read-all")
async def mark_all_read(
    user: TokenUser = Depends(get_token_user),
    recipient: str | None = Query(default=None, deprecated=True),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    stmt = (
        update(InAppNotification)
        .where(_user_conditions(user), InAppNotification.is_read.is_(False))
        .values(is_read=True)
    )
    result = await db.execute(stmt)
    await db.commit()
    return {"marked_read": result.rowcount or 0}
