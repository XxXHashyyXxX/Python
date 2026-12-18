from fastapi import APIRouter, HTTPException, status

from app.dependencies import CurrentUser, DbConn
from app.repositories import friendships
from app.repositories import users as users_repo
from app.schemas.friends import (
    FriendOut,
    FriendRequestCreate,
    FriendRequestResult,
    FriendRequestsOut,
)

router = APIRouter(prefix="/friends", tags=["friends"])


@router.get("", response_model=list[FriendOut])
def list_friends(user: CurrentUser, conn: DbConn):
    with conn, conn.cursor() as cur:
        return friendships.list_friends(cur, user["id"])


@router.get("/requests", response_model=FriendRequestsOut)
def list_requests(user: CurrentUser, conn: DbConn, include_hidden: bool = False):
    with conn, conn.cursor() as cur:
        incoming, outgoing = friendships.list_requests(cur, user["id"], include_hidden)
    return FriendRequestsOut(incoming=incoming, outgoing=outgoing)


@router.post("/requests", response_model=FriendRequestResult, status_code=status.HTTP_201_CREATED)
def send_request(body: FriendRequestCreate, user: CurrentUser, conn: DbConn):
    me = user["id"]
    with conn, conn.cursor() as cur:
        target = users_repo.get_active_by_username(cur, body.username)
        if target is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
        them = target["id"]
        if them == me:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "You can't befriend yourself")
        if friendships.get_block_status(cur, me, them):
            raise HTTPException(status.HTTP_409_CONFLICT, "You blocked this user; unblock them first")
        # A shadow block is deliberately not checked here: the request goes through
        # as usual, it just never shows up for the person who blocked.
        if friendships.get_block_status(cur, them, me) == "blocked":
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You can't send a friend request to this user")

        existing = friendships.get_friendship(cur, me, them)
        if existing is None:
            friendships.create_request(cur, me, them)
            result = "pending"
        elif existing["status"] == "accepted":
            raise HTTPException(status.HTTP_409_CONFLICT, "You are already friends")
        elif existing["user_a"] == me:
            raise HTTPException(status.HTTP_409_CONFLICT, "Friend request already sent")
        else:  # they already asked us: sending one back accepts it
            friendships.accept_request(cur, them, me)
            result = "accepted"

    return FriendRequestResult(id=them, username=target["username"], status=result)


@router.post("/requests/{user_id}/accept", response_model=FriendRequestResult)
def accept_request(user_id: int, user: CurrentUser, conn: DbConn):
    with conn, conn.cursor() as cur:
        if not friendships.accept_request(cur, user_id, user["id"]):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "No pending request from this user")
        other = users_repo.get_active_by_id(cur, user_id)
    return FriendRequestResult(id=user_id, username=other["username"], status="accepted")


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_friend(user_id: int, user: CurrentUser, conn: DbConn):
    """Unfriend, cancel your request, or decline theirs."""
    with conn, conn.cursor() as cur:
        if not friendships.delete_friendship(cur, user["id"], user_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "No friendship or request with this user")
