from typing import Annotated, Union

import jwt
from fastapi import APIRouter, Body, Depends
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import bearer_scheme, get_current_user, get_db
from app.core.errors import ApiError, unauthorized
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.models.school import School
from app.models.token import RevokedToken
from app.models.user import User
from app.schemas.auth import AuthResponse, LoginRequest, RegisterKemen, RegisterSchool, UserOut

router = APIRouter(tags=["Auth"])

RegisterPayload = Annotated[Union[RegisterSchool, RegisterKemen], Field(discriminator="role")]


async def _load_user_with_school(db: AsyncSession, user_id) -> User:
    stmt = (
        select(User)
        .options(selectinload(User.school).selectinload(School.province))
        .where(User.id == user_id)
    )
    return (await db.execute(stmt)).scalar_one()


@router.post("/auth/register", response_model=UserOut, status_code=201)
async def register(payload: RegisterPayload = Body(...), db: AsyncSession = Depends(get_db)):
    existing = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    if existing is not None:
        raise ApiError(409, "email_taken", "Email ini sudah terdaftar.")

    school = None
    if isinstance(payload, RegisterSchool):
        existing_school = (await db.execute(select(School).where(School.npsn == payload.npsn))).scalar_one_or_none()
        if existing_school is not None:
            raise ApiError(409, "email_taken", "NPSN ini sudah terdaftar.")
        school = School(npsn=payload.npsn, name=payload.name)
        db.add(school)
        await db.flush()

    user = User(
        role=payload.role, name=payload.name, email=payload.email,
        password_hash=hash_password(payload.password),
        unit=payload.unit if isinstance(payload, RegisterKemen) else None,
        school_id=school.id if school else None,
    )
    db.add(user)
    await db.commit()
    return await _load_user_with_school(db, user.id)


@router.post("/auth/login", response_model=AuthResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise ApiError(401, "invalid_credentials", "Email atau kata sandi salah.")
    if user.role != payload.role:
        raise ApiError(401, "wrong_role", "Email ini terdaftar pada peran lain. Pilih peran yang sesuai.")

    token, expires_in, _ = create_access_token(user.id, user.role)
    user = await _load_user_with_school(db, user.id)
    return AuthResponse(access_token=token, expires_in=expires_in, user=UserOut.model_validate(user))


@router.post("/auth/logout", status_code=204)
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        raise unauthorized()
    db.add(RevokedToken(jti=payload["jti"]))
    await db.commit()


@router.get("/auth/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await _load_user_with_school(db, user.id)
