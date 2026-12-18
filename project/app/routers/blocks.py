"""Blocking.

blocked:        the other user can't message you in chats where everyone else
                blocked them too (i.e. your DM), can't send you friend requests,
                can't find you in search, and the friendship is removed.
shadow_blocked: nothing changes for the other user. They can still message you
                and stay your friend, but their messages and requests are hidden
                from you by default and never count as unread. You can still read
                them with ?include_hidden=true.
"""

from fastapi import APIRouter, HTTPException, status

from app.dependencies import CurrentUser, DbConn
from app.repositories import friendships
from app.repositories import users as users_repo
from app.schemas.friends import BlockOut, BlockRequest

router = APIRouter(prefix="/blocks", tags=["blocks"])


@router.get("", response_model=list[BlockOut])
def list_blocks(user: CurrentUser, conn: DbConn):
    with conn, conn.cursor() as cur:
        return friendships.list_blocks(cur, user["id"])


@router.put("/{user_id}", response_model=BlockOut)
def block(user_id: int, body: BlockRequest, user: CurrentUser, conn: DbConn):
    me = user["id"]
    if user_id == me:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You can't block yourself")
    with conn, conn.cursor() as cur:
        target = users_repo.get_active_by_id(cur, user_id)
        if target is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
        if body.status == "blocked":
            friendships.delete_friendship(cur, me, user_id)
        friendships.upsert_block(cur, me, user_id, body.status)
    return BlockOut(id=user_id, username=target["username"], status=body.status)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def unblock(user_id: int, user: CurrentUser, conn: DbConn):
    with conn, conn.cursor() as cur:
        if not friendships.delete_block(cur, user["id"], user_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "You haven't blocked this user")
