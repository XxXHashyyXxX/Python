from fastapi import APIRouter, Query, status

from app import denylist
from app.dependencies import AccessClaims, CurrentUser, DbConn, RedisClient
from app.repositories import chats, friendships
from app.repositories import users as users_repo
from app.schemas.users import UserOut, UserPublic
from app.security import refresh_ttl_seconds

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserPublic])
def search_users(
    user: CurrentUser,
    conn: DbConn,
    q: str = Query(min_length=1, max_length=32),
    limit: int = Query(20, ge=1, le=100),
):
    with conn, conn.cursor() as cur:
        return users_repo.search(cur, user["id"], q, limit)


@router.get("/me", response_model=UserOut)
def read_me(user: CurrentUser):
    return user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(user: CurrentUser, claims: AccessClaims, conn: DbConn, r: RedisClient):
    with conn, conn.cursor() as cur:
        users_repo.soft_delete(cur, user["id"])
        friendships.delete_all_for(cur, user["id"])
        chats.leave_all(cur, user["id"])  # their messages stay in the chats
    # Other sessions die on their next request because the user lookup
    # filters out deleted rows; this one is revoked right away too.
    denylist.revoke_session(r, claims.session_id, refresh_ttl_seconds())
