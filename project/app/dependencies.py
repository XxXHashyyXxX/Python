from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg2.extensions import connection as Connection
from redis import Redis

from app import denylist
from app.db import get_conn
from app.redis_client import get_redis
from app.repositories import users as users_repo
from app.security import InvalidTokenError, TokenClaims, decode_token

bearer = HTTPBearer(auto_error=False)

DbConn = Annotated[Connection, Depends(get_conn)]
RedisClient = Annotated[Redis, Depends(get_redis)]


def unauthorized(detail: str = "Not authenticated") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_access_claims(
    r: RedisClient,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> TokenClaims:
    if credentials is None:
        raise unauthorized()
    try:
        claims = decode_token(credentials.credentials, "access")
    except InvalidTokenError:
        raise unauthorized("Invalid or expired token")
    if denylist.is_session_revoked(r, claims.session_id):
        raise unauthorized("Session has been logged out")
    return claims


AccessClaims = Annotated[TokenClaims, Depends(get_access_claims)]


def get_current_user(conn: DbConn, claims: AccessClaims) -> dict:
    with conn, conn.cursor() as cur:
        user = users_repo.get_active_by_id(cur, claims.user_id)
    if user is None:  # deleted after the token was issued
        raise unauthorized("User no longer exists")
    return user


CurrentUser = Annotated[dict, Depends(get_current_user)]
