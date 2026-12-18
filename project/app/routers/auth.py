from fastapi import APIRouter, HTTPException, status
from psycopg2.errors import UniqueViolation

from app import denylist
from app.dependencies import DbConn, RedisClient, unauthorized
from app.repositories import users as users_repo
from app.schemas.auth import LoginRequest, RefreshRequest, RegisterRequest, TokenPair
from app.schemas.users import UserOut
from app.security import (
    InvalidTokenError,
    create_token_pair,
    decode_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, conn: DbConn):
    try:
        with conn, conn.cursor() as cur:
            return users_repo.create_user(cur, body.username, hash_password(body.password))
    except UniqueViolation:
        raise HTTPException(status.HTTP_409_CONFLICT, "Username is already taken")


@router.post("/login", response_model=TokenPair)
def login(body: LoginRequest, conn: DbConn):
    with conn, conn.cursor() as cur:
        user = users_repo.get_active_by_username(cur, body.username)

    if not verify_password(body.password, user["password_hash"] if user else None):
        raise unauthorized("Invalid username or password")

    access, refresh = create_token_pair(user["id"])
    return TokenPair(access_token=access, refresh_token=refresh)


@router.post("/refresh", response_model=TokenPair)
def refresh(body: RefreshRequest, conn: DbConn, r: RedisClient):
    try:
        claims = decode_token(body.refresh_token, "refresh")
    except InvalidTokenError:
        raise unauthorized("Invalid or expired refresh token")

    if denylist.is_session_revoked(r, claims.session_id):
        raise unauthorized("Session has been logged out")

    # Refresh tokens are single-use (rotation). Reusing one means it leaked,
    # so the whole session is killed.
    if not denylist.consume_refresh_token(r, claims.jti, claims.seconds_left()):
        denylist.revoke_session(r, claims.session_id, claims.seconds_left())
        raise unauthorized("Refresh token reuse detected; session revoked")

    with conn, conn.cursor() as cur:
        if users_repo.get_active_by_id(cur, claims.user_id) is None:
            raise unauthorized("User no longer exists")

    access, new_refresh = create_token_pair(claims.user_id, claims.session_id)
    return TokenPair(access_token=access, refresh_token=new_refresh)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(body: RefreshRequest, r: RedisClient):
    try:
        claims = decode_token(body.refresh_token, "refresh")
    except InvalidTokenError:
        raise unauthorized("Invalid or expired refresh token")

    # Deny-listing the session id blocks this session's refresh token
    # *and* any access tokens still in flight.
    denylist.revoke_session(r, claims.session_id, claims.seconds_left())
