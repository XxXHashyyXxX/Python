"""SQL for chats and chat membership."""

from psycopg2.extensions import cursor as Cursor

from app.repositories.friendships import HIDDEN_USER_IDS


def create_chat(cur: Cursor, name: str, creator: int, member_ids: list[int]) -> int:
    cur.execute("INSERT INTO chats (name) VALUES (%s) RETURNING id", (name,))
    chat_id = cur.fetchone()["id"]
    for user_id in [creator, *member_ids]:
        add_member(cur, chat_id, user_id, added_by=creator)
    return chat_id


def add_member(cur: Cursor, chat_id: int, user_id: int, added_by: int) -> bool:
    cur.execute(
        """
        INSERT INTO chat_members (chat_id, user_id, added_by)
        VALUES (%s, %s, %s)
        ON CONFLICT (chat_id, user_id) DO NOTHING
        """,
        (chat_id, user_id, added_by),
    )
    return cur.rowcount == 1


def is_member(cur: Cursor, chat_id: int, user_id: int) -> bool:
    cur.execute(
        "SELECT 1 FROM chat_members WHERE chat_id = %s AND user_id = %s",
        (chat_id, user_id),
    )
    return cur.fetchone() is not None


def get_chat(cur: Cursor, chat_id: int) -> dict | None:
    cur.execute("SELECT id, name FROM chats WHERE id = %s", (chat_id,))
    chat = cur.fetchone()
    if chat is None:
        return None
    cur.execute(
        """
        SELECT cm.user_id, u.username, cm.added_by, cm.added_at
        FROM chat_members cm
        JOIN users u ON u.id = cm.user_id
        WHERE cm.chat_id = %s
        ORDER BY cm.added_at, cm.id
        """,
        (chat_id,),
    )
    return {**chat, "members": cur.fetchall()}


def list_chats(cur: Cursor, me: int) -> list[dict]:
    """The user's chats with unread counts. Messages from users they blocked
    (normally or shadow) are not counted, so they never trigger a notification."""
    cur.execute(
        f"""
        SELECT c.id, c.name,
               (SELECT count(*) FROM chat_members x WHERE x.chat_id = c.id) AS member_count,
               (SELECT count(*) FROM messages m
                WHERE m.chat_id = c.id
                  AND m.author_id <> %(me)s
                  AND m.send_at > cm.last_read_at
                  AND m.author_id NOT IN ({HIDDEN_USER_IDS})) AS unread_count,
               (SELECT max(m.send_at) FROM messages m
                WHERE m.chat_id = c.id
                  AND m.author_id NOT IN ({HIDDEN_USER_IDS})) AS last_message_at
        FROM chat_members cm
        JOIN chats c ON c.id = cm.chat_id
        WHERE cm.user_id = %(me)s
        ORDER BY last_message_at DESC NULLS LAST, c.id DESC
        """,
        {"me": me},
    )
    return cur.fetchall()


def rename(cur: Cursor, chat_id: int, name: str) -> None:
    cur.execute("UPDATE chats SET name = %s WHERE id = %s", (name, chat_id))


def mark_read(cur: Cursor, chat_id: int, user_id: int) -> None:
    cur.execute(
        "UPDATE chat_members SET last_read_at = now() WHERE chat_id = %s AND user_id = %s",
        (chat_id, user_id),
    )


def count_members_blocking(cur: Cursor, chat_id: int, me: int) -> tuple[int, int]:
    """(other members, other members who have normally blocked `me`)."""
    cur.execute(
        """
        SELECT count(*) AS others,
               count(*) FILTER (WHERE EXISTS (
                   SELECT 1 FROM friendships f
                   WHERE f.user_a = cm.user_id AND f.user_b = %(me)s AND f.status = 'blocked'
               )) AS blocking
        FROM chat_members cm
        WHERE cm.chat_id = %(chat)s AND cm.user_id <> %(me)s
        """,
        {"chat": chat_id, "me": me},
    )
    row = cur.fetchone()
    return row["others"], row["blocking"]


def remove_member(cur: Cursor, chat_id: int, user_id: int) -> bool:
    cur.execute(
        "DELETE FROM chat_members WHERE chat_id = %s AND user_id = %s",
        (chat_id, user_id),
    )
    removed = cur.rowcount == 1
    _delete_empty(cur, [chat_id])
    return removed


def leave_all(cur: Cursor, user_id: int) -> None:
    cur.execute("DELETE FROM chat_members WHERE user_id = %s RETURNING chat_id", (user_id,))
    _delete_empty(cur, [row["chat_id"] for row in cur.fetchall()])


def _delete_empty(cur: Cursor, chat_ids: list[int]) -> None:
    if chat_ids:
        cur.execute(
            """
            DELETE FROM chats c
            WHERE c.id = ANY(%s)
              AND NOT EXISTS (SELECT 1 FROM chat_members m WHERE m.chat_id = c.id)
            """,
            (chat_ids,),
        )
