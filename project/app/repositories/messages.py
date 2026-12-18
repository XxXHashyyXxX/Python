"""SQL for messages and reactions."""

from psycopg2.extensions import cursor as Cursor

from app.repositories.friendships import HIDDEN_USER_IDS

# A message as seen by %(me)s: `hidden` is true when %(me)s blocked its author.
_MESSAGE_VIEW = f"""
    SELECT m.id, m.chat_id, m.author_id, u.username AS author_username,
           m.content, m.send_at,
           (m.author_id IN ({HIDDEN_USER_IDS})) AS hidden,
           COALESCE((
               SELECT json_agg(json_build_object('emoji', r.emoji, 'count', r.n, 'me', r.me)
                               ORDER BY r.emoji)
               FROM (SELECT emoji, count(*) AS n, bool_or(reactor_id = %(me)s) AS me
                     FROM message_reactions
                     WHERE message_id = m.id
                     GROUP BY emoji) r
           ), '[]') AS reactions
    FROM messages m
    JOIN users u ON u.id = m.author_id
"""


def list_messages(
    cur: Cursor, chat_id: int, me: int, before_id: int | None, limit: int, include_hidden: bool
) -> list[dict]:
    """Newest `limit` messages older than `before_id`, returned oldest first."""
    cur.execute(
        f"""
        {_MESSAGE_VIEW}
        WHERE m.chat_id = %(chat)s
          AND (%(before)s IS NULL OR m.id < %(before)s)
          AND (%(include_hidden)s OR m.author_id NOT IN ({HIDDEN_USER_IDS}))
        ORDER BY m.id DESC
        LIMIT %(limit)s
        """,
        {"chat": chat_id, "me": me, "before": before_id, "limit": limit,
         "include_hidden": include_hidden},
    )
    return list(reversed(cur.fetchall()))


def get_view(cur: Cursor, message_id: int, me: int) -> dict | None:
    cur.execute(f"{_MESSAGE_VIEW} WHERE m.id = %(id)s", {"id": message_id, "me": me})
    return cur.fetchone()


def create(cur: Cursor, chat_id: int, author_id: int, content: str) -> int:
    cur.execute(
        "INSERT INTO messages (chat_id, author_id, content) VALUES (%s, %s, %s) RETURNING id",
        (chat_id, author_id, content),
    )
    return cur.fetchone()["id"]


def get_if_member(cur: Cursor, message_id: int, user_id: int) -> dict | None:
    """The message, but only if `user_id` is a member of its chat."""
    cur.execute(
        """
        SELECT m.id, m.chat_id, m.author_id
        FROM messages m
        JOIN chat_members cm ON cm.chat_id = m.chat_id AND cm.user_id = %s
        WHERE m.id = %s
        """,
        (user_id, message_id),
    )
    return cur.fetchone()


def delete(cur: Cursor, message_id: int) -> None:
    cur.execute("DELETE FROM messages WHERE id = %s", (message_id,))


def add_reaction(cur: Cursor, message_id: int, user_id: int, emoji: str) -> None:
    cur.execute(
        """
        INSERT INTO message_reactions (message_id, reactor_id, emoji)
        VALUES (%s, %s, %s)
        ON CONFLICT (message_id, reactor_id, emoji) DO NOTHING
        """,
        (message_id, user_id, emoji),
    )


def remove_reaction(cur: Cursor, message_id: int, user_id: int, emoji: str) -> bool:
    cur.execute(
        "DELETE FROM message_reactions WHERE message_id = %s AND reactor_id = %s AND emoji = %s",
        (message_id, user_id, emoji),
    )
    return cur.rowcount == 1
