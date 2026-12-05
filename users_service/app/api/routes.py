from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from users_service.app.core.database import get_db
from users_service.app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)
from users_service.app.messaging.contracts import (
    ROUTING_USER_LINKED,
    ROUTING_USER_REGISTERED,
    ROUTING_USER_ROLE_CHANGED,
)
from users_service.app.messaging.publisher import publish_event
from users_service.app.models.user import User
from users_service.app.schemas.user import LoginIn, RegisterIn, RoleUpdateIn, TokenOut, UserOut
from users_service.app.services.linking import count_matching_deals

router = APIRouter(tags=["users"])


@router.post("/api/v1/auth/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterIn, db: AsyncSession = Depends(get_db)) -> User:
    email = data.email.strip().lower()
    existing = await db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise HTTPException(status_code=400, detail="Email уже зарегистрирован")
    user = User(
        email=email,
        password_hash=hash_password(data.password),
        full_name=data.full_name.strip(),
        role="client",
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    publish_event(
        ROUTING_USER_REGISTERED,
        {
            "user_id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
        },
    )

    linked = count_matching_deals(user.full_name)
    if linked > 0:
        publish_event(
            ROUTING_USER_LINKED,
            {
                "user_id": str(user.id),
                "full_name": user.full_name,
                "linked_deals_count": linked,
            },
        )

    return user


@router.post("/api/v1/auth/login", response_model=TokenOut)
async def login(data: LoginIn, db: AsyncSession = Depends(get_db)) -> TokenOut:
    email = data.email.strip().lower()
    user = await db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Неверный email или пароль")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Учётная запись отключена")
    token = create_access_token(subject=user.id, role=user.role, full_name=user.full_name)
    return TokenOut(access_token=token)


@router.get("/api/v1/users/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)) -> User:
    return user


@router.get("/api/v1/users", response_model=list[UserOut])
async def list_users(
    _: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> list[User]:
    result = await db.execute(select(User).order_by(User.created_at.desc()).limit(200))
    return list(result.scalars().all())


@router.patch("/api/v1/users/{user_id}/role", response_model=UserOut)
async def update_role(
    user_id: UUID,
    data: RoleUpdateIn,
    admin: User = Depends(require_roles("admin")),
    db: AsyncSession = Depends(get_db),
) -> User:
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    if user.role == "admin":
        raise HTTPException(status_code=400, detail="Роль администратора не меняется")
    old_role = user.role
    if old_role == data.role:
        return user
    user.role = data.role
    await db.commit()
    await db.refresh(user)
    publish_event(
        ROUTING_USER_ROLE_CHANGED,
        {
            "user_id": str(user.id),
            "full_name": user.full_name,
            "old_role": old_role,
            "new_role": user.role,
            "changed_by": str(admin.id),
        },
    )
    return user
