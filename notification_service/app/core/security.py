from typing import Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from notification_service.app.core.config import settings

bearer = HTTPBearer(auto_error=False)


class TokenUser:
    def __init__(self, *, user_id: str, full_name: str, role: str) -> None:
        self.user_id = user_id
        self.full_name = full_name
        self.role = role


def decode_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Недействительный токен") from exc


def get_token_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> TokenUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Войдите в аккаунт")
    data = decode_token(credentials.credentials)
    sub = data.get("sub")
    if not sub:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Недействительный токен")
    return TokenUser(
        user_id=str(sub),
        full_name=str(data.get("full_name", "")),
        role=str(data.get("role", "")),
    )
