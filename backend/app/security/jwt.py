"""JWT token creation and verification utilities."""
from datetime import datetime, timedelta, timezone
import uuid

import jwt

from app.config import JWT_ALGORITHM, JWT_EXPIRE_MINUTES, get_jwt_secret


class TokenError(Exception):
    pass


def create_access_token(
    user_id: uuid.UUID,
    role: str,
    email: str,
    expires_minutes: int | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=expires_minutes or JWT_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "role": role,
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            get_jwt_secret(),
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "exp", "role"]},
        )
        return payload
    except jwt.PyJWTError as exc:
        raise TokenError("Invalid or expired authentication token.") from exc
