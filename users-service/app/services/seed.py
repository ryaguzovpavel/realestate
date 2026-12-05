from app.core.config import settings
from app.core.security import hash_password
from app.models.user import User
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def ensure_admin(db: AsyncSession) -> None:
    existing = await db.scalar(select(User).where(User.email == settings.admin_email))
    if existing is not None:
        return
    db.add(
        User(
            email=settings.admin_email,
            password_hash=hash_password(settings.admin_password),
            full_name=settings.admin_full_name,
            role="admin",
            is_active=True,
        )
    )
    await db.commit()
