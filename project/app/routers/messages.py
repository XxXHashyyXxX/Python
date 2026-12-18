from fastapi import APIRouter, HTTPException, Path, Query, status

from app.dependencies import CurrentUser, DbConn
from app.repositories import chats, messages
from app.routers.chats import require_member
from app.schemas.messages import MessageCreate, MessageOut

router = APIRouter(tags=["messages"])

Emoji = Path(min_length=1, max_length=16)


@router.get("/chats/{chat_id}/messages", response_model=list[MessageOut])
def list_messages(
    chat_id: int,
    user: CurrentUser,
    conn: DbConn,
    before_id: int | None = None,
    limit: int = Query(50, ge=1, le=100),
    include_hidden: bool = False,
):
    """Messages oldest-first. Page back with `before_id` = the first id you got.

    Messages from users you blocked (normal or shadow) are left out unless
    `include_hidden=true`, in which case they come back with `hidden: true`.
    """
    with conn, conn.cursor() as cur:
        require_member(cur, chat_id, user["id"])
        return messages.list_messages(cur, chat_id, user["id"], before_id, limit, include_hidden)


@router.post("/chats/{chat_id}/messages", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def send_message(chat_id: int, body: MessageCreate, user: CurrentUser, conn: DbConn):
    me = user["id"]
    with conn, conn.cursor() as cur:
        require_member(cur, chat_id, me)
        # A normal block stops you from messaging someone. In a group you can still
        # talk to everyone else, so it only bites when *every* other member blocked
        # you (e.g. a DM). Shadow blocks are intentionally ignored here.
        others, blocking = chats.count_members_blocking(cur, chat_id, me)
        if others and others == blocking:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You can't send messages to this chat")
        message_id = messages.create(cur, chat_id, me, body.content)
        chats.mark_read(cur, chat_id, me)
        return messages.get_view(cur, message_id, me)


@router.delete("/messages/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_message(message_id: int, user: CurrentUser, conn: DbConn):
    with conn, conn.cursor() as cur:
        message = messages.get_if_member(cur, message_id, user["id"])
        if message is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Message not found")
        if message["author_id"] != user["id"]:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only delete your own messages")
        messages.delete(cur, message_id)


@router.put("/messages/{message_id}/reactions/{emoji}", response_model=MessageOut)
def add_reaction(message_id: int, user: CurrentUser, conn: DbConn, emoji: str = Emoji):
    with conn, conn.cursor() as cur:
        if messages.get_if_member(cur, message_id, user["id"]) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Message not found")
        messages.add_reaction(cur, message_id, user["id"], emoji)
        return messages.get_view(cur, message_id, user["id"])


@router.delete("/messages/{message_id}/reactions/{emoji}", response_model=MessageOut)
def remove_reaction(message_id: int, user: CurrentUser, conn: DbConn, emoji: str = Emoji):
    with conn, conn.cursor() as cur:
        if messages.get_if_member(cur, message_id, user["id"]) is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Message not found")
        if not messages.remove_reaction(cur, message_id, user["id"], emoji):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "You haven't reacted with this emoji")
        return messages.get_view(cur, message_id, user["id"])
