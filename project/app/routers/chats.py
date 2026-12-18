from fastapi import APIRouter, HTTPException, status
from psycopg2.extensions import cursor as Cursor

from app.dependencies import CurrentUser, DbConn
from app.repositories import chats, friendships
from app.schemas.chats import ChatCreate, ChatDetail, ChatRename, ChatSummary, MemberAdd

router = APIRouter(prefix="/chats", tags=["chats"])


def require_member(cur: Cursor, chat_id: int, user_id: int) -> None:
    # 404 rather than 403 so non-members can't probe which chat ids exist.
    if not chats.is_member(cur, chat_id, user_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Chat not found")


@router.get("", response_model=list[ChatSummary])
def list_chats(user: CurrentUser, conn: DbConn):
    with conn, conn.cursor() as cur:
        return chats.list_chats(cur, user["id"])


@router.post("", response_model=ChatDetail, status_code=status.HTTP_201_CREATED)
def create_chat(body: ChatCreate, user: CurrentUser, conn: DbConn):
    me = user["id"]
    member_ids = sorted(set(body.member_ids) - {me})
    with conn, conn.cursor() as cur:
        not_friends = set(member_ids) - friendships.friend_ids_among(cur, me, member_ids)
        if not_friends:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f"You can only add friends to a chat (not friends: {sorted(not_friends)})",
            )
        chat_id = chats.create_chat(cur, body.name, me, member_ids)
        return chats.get_chat(cur, chat_id)


@router.get("/{chat_id}", response_model=ChatDetail)
def get_chat(chat_id: int, user: CurrentUser, conn: DbConn):
    with conn, conn.cursor() as cur:
        require_member(cur, chat_id, user["id"])
        return chats.get_chat(cur, chat_id)


@router.patch("/{chat_id}", response_model=ChatDetail)
def rename_chat(chat_id: int, body: ChatRename, user: CurrentUser, conn: DbConn):
    with conn, conn.cursor() as cur:
        require_member(cur, chat_id, user["id"])
        chats.rename(cur, chat_id, body.name)
        return chats.get_chat(cur, chat_id)


@router.post("/{chat_id}/members", response_model=ChatDetail, status_code=status.HTTP_201_CREATED)
def add_member(chat_id: int, body: MemberAdd, user: CurrentUser, conn: DbConn):
    me = user["id"]
    with conn, conn.cursor() as cur:
        require_member(cur, chat_id, me)
        if not friendships.friend_ids_among(cur, me, [body.user_id]):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "You can only add your friends")
        if not chats.add_member(cur, chat_id, body.user_id, added_by=me):
            raise HTTPException(status.HTTP_409_CONFLICT, "User is already a member")
        return chats.get_chat(cur, chat_id)


@router.delete("/{chat_id}/members/me", status_code=status.HTTP_204_NO_CONTENT)
def leave_chat(chat_id: int, user: CurrentUser, conn: DbConn):
    """Leave the chat. The chat is deleted when its last member leaves."""
    with conn, conn.cursor() as cur:
        require_member(cur, chat_id, user["id"])
        chats.remove_member(cur, chat_id, user["id"])


@router.post("/{chat_id}/read", status_code=status.HTTP_204_NO_CONTENT)
def mark_read(chat_id: int, user: CurrentUser, conn: DbConn):
    """Reset the chat's unread count."""
    with conn, conn.cursor() as cur:
        require_member(cur, chat_id, user["id"])
        chats.mark_read(cur, chat_id, user["id"])
