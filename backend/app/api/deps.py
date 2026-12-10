import uuid

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import forbidden, unauthorized
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.token import RevokedToken
from app.models.user import User
from app.services.registry import ModelRegistry, registry

__all__ = ["get_db", "get_registry", "get_current_user", "require_role", "bearer_scheme"]

# auto_error=False supaya kita yang melempar ApiError 401 berformat spec sendiri,
# bukan 403 default FastAPI saat header Authorization tidak ada.
# Mendaftarkan dependency ini sebagai security scheme membuat Swagger UI menampilkan
# tombol "Authorize" (sesuai `bearerAuth` di educast-openapi.yaml) alih-alih field
# header biasa yang harus diisi manual per endpoint.
bearer_scheme = HTTPBearer(auto_error=False)


def get_registry() -> ModelRegistry:
    return registry


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None:
        raise unauthorized()
    token = credentials.credentials
    try:
        payload = decode_access_token(token)
    except jwt.PyJWTError:
        raise unauthorized()

    jti = payload.get("jti")
    if jti and await db.get(RevokedToken, jti):
        raise unauthorized()

    try:
        user_id = uuid.UUID(payload["sub"])
    except (KeyError, ValueError):
        raise unauthorized()

    user = await db.get(User, user_id)
    if user is None:
        raise unauthorized()
    return user


def require_role(*roles: str):
    async def _check(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise forbidden()
        return user

    return _check
