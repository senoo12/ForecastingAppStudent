import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: uuid.UUID, role: str) -> tuple[str, int, str]:
    """Kembalikan (token, expires_in_detik, jti)."""
    now = datetime.now(timezone.utc)
    expires_in = settings.access_token_expire_seconds
    jti = str(uuid.uuid4())
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
        "jti": jti,
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, expires_in, jti


def decode_access_token(token: str) -> dict:
    """Lempar jwt.PyJWTError bila token tidak valid/kedaluwarsa; pemanggil menanganinya."""
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
