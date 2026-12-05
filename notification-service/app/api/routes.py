from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import TokenUser, get_token_user
from app.models.notification import InAppNotification
from app.schemas.notification import NotificationOut, UnreadCountOut

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


def _user_filter(query, user: TokenUser):
    name = user.full_name.strip()
    return query.filter(
        or_(
            InAppNotification.recipient_user_id == user.user_id,
            InAppNotification.recipient == name,
        )
    )


def _owns_notification(row: InAppNotification, user: TokenUser) -> bool:
    if row.recipient_user_id and row.recipient_user_id == user.user_id:
        return True
    return row.recipient.strip() == user.full_name.strip()


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    user: TokenUser = Depends(get_token_user),
    unread_only: bool = Query(default=False),
    recipient: str | None = Query(default=None, deprecated=True),
    db: Session = Depends(get_db),
) -> list[InAppNotification]:
    query = _user_filter(db.query(InAppNotification), user)
    if unread_only:
        query = query.filter(InAppNotification.is_read.is_(False))
    return query.order_by(InAppNotification.created_at.desc()).limit(100).all()


@router.get("/unread-count", response_model=UnreadCountOut)
def unread_count(
    user: TokenUser = Depends(get_token_user),
    recipient: str | None = Query(default=None, deprecated=True),
    db: Session = Depends(get_db),
) -> UnreadCountOut:
    count = (
        _user_filter(db.query(InAppNotification), user)
        .filter(InAppNotification.is_read.is_(False))
        .count()
    )
    return UnreadCountOut(recipient=user.full_name, unread=count)


@router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_read(
    notification_id: UUID,
    user: TokenUser = Depends(get_token_user),
    db: Session = Depends(get_db),
) -> InAppNotification:
    row = db.get(InAppNotification, notification_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Уведомление не найдено")
    if not _owns_notification(row, user):
        raise HTTPException(status_code=403, detail="Нет доступа к уведомлению")
    row.is_read = True
    db.commit()
    db.refresh(row)
    return row


@router.post("/read-all")
def mark_all_read(
    user: TokenUser = Depends(get_token_user),
    recipient: str | None = Query(default=None, deprecated=True),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    q = _user_filter(db.query(InAppNotification), user).filter(InAppNotification.is_read.is_(False))
    updated = q.update({"is_read": True})
    db.commit()
    return {"marked_read": updated}