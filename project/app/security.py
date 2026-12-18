"""Password hashing and JWT encoding/decoding."""

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Literal

import bcrypt
import jwt

from app.config import get_settings

TokenType = Literal["access", "refresh"]

# Used to spend the same time on a login for an unknown username as for a wrong password.
_DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt())


class InvalidTokenError(Exception):
    pass


# --- passwords ---------------------------------------------------------------

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str | None) -> bool:
    if password_hash is None:
        bcrypt.checkpw(password.encode(), _DUMMY_HASH)
        return False
    return bcrypt.checkpw(password.encode(), password_hash.encode())


# --- JWTs --------------------------------------------------------------------

@dataclass(frozen=True)
class TokenClaims:
    user_id: int
    session_id: str  # shared by every access/refresh token of one login
    jti: str         # unique per token
    type: TokenType
    expires_at: datetime

    def seconds_left(self) -> int:
        return max(1, int((self.expires_at - datetime.now(timezone.utc)).total_seconds()))


def _ttl(token_type: TokenType) -> timedelta:
    s = get_settings()
    if token_type == "access":
        return timedelta(minutes=s.access_token_ttl_minutes)
    return timedelta(days=s.refresh_token_ttl_days)


def create_token(user_id: int, session_id: str, token_type: TokenType) -> str:
    s = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "sid": session_id,
        "jti": uuid.uuid4().hex,
        "type": token_type,
        "iat": now,
        "exp": now + _ttl(token_type),
    }
    return jwt.encode(payload, s.jwt_secret, algorithm=s.jwt_algorithm)


def create_token_pair(user_id: int, session_id: str | None = None) -> tuple[str, str]:
    session_id = session_id or uuid.uuid4().hex
    return (
        create_token(user_id, session_id, "access"),
        create_token(user_id, session_id, "refresh"),
    )


def decode_token(token: str, expected_type: TokenType) -> TokenClaims:
    s = get_settings()
    try:
        payload = jwt.decode(
            token,
            s.jwt_secret,
            algorithms=[s.jwt_algorithm],
            options={"require": ["sub", "sid", "jti", "type", "exp"]},
        )
    except jwt.PyJWTError as exc:
        raise InvalidTokenError(str(exc)) from exc

    if payload["type"] != expected_type:
        raise InvalidTokenError(f"Expected a {expected_type} token")

    return TokenClaims(
        user_id=int(payload["sub"]),
        session_id=payload["sid"],
        jti=payload["jti"],
        type=payload["type"],
        expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
    )


def refresh_ttl_seconds() -> int:
    return int(_ttl("refresh").total_seconds())
