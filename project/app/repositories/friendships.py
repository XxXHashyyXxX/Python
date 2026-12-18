"""SQL for friend requests, friendships and blocks (all live in `friendships`)."""

from psycopg2.extensions import cursor as Cursor

# Subquery: ids of users that %(me)s has blocked in any way. Their messages and
# requests are hidden from %(me)s and don't count as unread.
HIDDEN_USER_IDS = """
    SELECT hb.user_b FROM friendships hb
    WHERE hb.user_a = %(me)s AND hb.status IN ('blocked', 'shadow_blocked')
"""


# --- friendships (pending / accepted) -----------------------------------------

def get_friendship(cur: Cursor, x: int, y: int) -> dict | None:
    cur.execute(
        """
        SELECT id, user_a, user_b, status
        FROM friendships
        WHERE status IN ('pending', 'accepted')
          AND LEAST(user_a, user_b) = LEAST(%(x)s, %(y)s)
          AND GREATEST(user_a, user_b) = GREATEST(%(x)s, %(y)s)
        """,
        {"x": x, "y": y},
    )
    return cur.fetchone()


def create_request(cur: Cursor, sender: int, recipient: int) -> None:
    cur.execute(
        "INSERT INTO friendships (user_a, user_b, status) VALUES (%s, %s, 'pending')",
        (sender, recipient),
    )


def accept_request(cur: Cursor, sender: int, recipient: int) -> bool:
    cur.execute(
        """
        UPDATE friendships SET status = 'accepted'
        WHERE user_a = %s AND user_b = %s AND status = 'pending'
        """,
        (sender, recipient),
    )
    return cur.rowcount == 1


def delete_friendship(cur: Cursor, x: int, y: int) -> bool:
    """Unfriend, cancel an outgoing request or decline an incoming one."""
    cur.execute(
        """
        DELETE FROM friendships
        WHERE status IN ('pending', 'accepted')
          AND LEAST(user_a, user_b) = LEAST(%(x)s, %(y)s)
          AND GREATEST(user_a, user_b) = GREATEST(%(x)s, %(y)s)
        """,
        {"x": x, "y": y},
    )
    return cur.rowcount == 1


def friend_ids_among(cur: Cursor, me: int, ids: list[int]) -> set[int]:
    cur.execute(
        """
        SELECT CASE WHEN user_a = %(me)s THEN user_b ELSE user_a END AS id
        FROM friendships
        WHERE status = 'accepted'
          AND ((user_a = %(me)s AND user_b = ANY(%(ids)s))
            OR (user_b = %(me)s AND user_a = ANY(%(ids)s)))
        """,
        {"me": me, "ids": ids},
    )
    return {row["id"] for row in cur.fetchall()}


def list_friends(cur: Cursor, me: int) -> list[dict]:
    cur.execute(
        """
        SELECT u.id, u.username,
               EXISTS (
                   SELECT 1 FROM friendships b
                   WHERE b.user_a = %(me)s AND b.user_b = u.id AND b.status = 'shadow_blocked'
               ) AS shadow_blocked
        FROM friendships f
        JOIN users u ON u.id = CASE WHEN f.user_a = %(me)s THEN f.user_b ELSE f.user_a END
        WHERE f.status = 'accepted' AND %(me)s IN (f.user_a, f.user_b)
        ORDER BY u.username
        """,
        {"me": me},
    )
    return cur.fetchall()


def list_requests(cur: Cursor, me: int, include_hidden: bool) -> tuple[list[dict], list[dict]]:
    params = {"me": me, "include_hidden": include_hidden}
    cur.execute(
        f"""
        SELECT u.id, u.username, (u.id IN ({HIDDEN_USER_IDS})) AS hidden
        FROM friendships f
        JOIN users u ON u.id = f.user_a
        WHERE f.status = 'pending' AND f.user_b = %(me)s
          AND (%(include_hidden)s OR f.user_a NOT IN ({HIDDEN_USER_IDS}))
        ORDER BY f.id
        """,
        params,
    )
    incoming = cur.fetchall()
    cur.execute(
        """
        SELECT u.id, u.username, false AS hidden
        FROM friendships f
        JOIN users u ON u.id = f.user_b
        WHERE f.status = 'pending' AND f.user_a = %(me)s
        ORDER BY f.id
        """,
        params,
    )
    return incoming, cur.fetchall()


# --- blocks ---------------------------------------------------------------------

def get_block_status(cur: Cursor, blocker: int, blocked: int) -> str | None:
    cur.execute(
        """
        SELECT status FROM friendships
        WHERE user_a = %s AND user_b = %s AND status IN ('blocked', 'shadow_blocked')
        """,
        (blocker, blocked),
    )
    row = cur.fetchone()
    return row["status"] if row else None


def upsert_block(cur: Cursor, blocker: int, blocked: int, status: str) -> None:
    cur.execute(
        """
        INSERT INTO friendships (user_a, user_b, status)
        VALUES (%s, %s, %s)
        ON CONFLICT (user_a, user_b) WHERE status IN ('blocked', 'shadow_blocked')
        DO UPDATE SET status = EXCLUDED.status
        """,
        (blocker, blocked, status),
    )


def delete_block(cur: Cursor, blocker: int, blocked: int) -> bool:
    cur.execute(
        """
        DELETE FROM friendships
        WHERE user_a = %s AND user_b = %s AND status IN ('blocked', 'shadow_blocked')
        """,
        (blocker, blocked),
    )
    return cur.rowcount == 1


def list_blocks(cur: Cursor, me: int) -> list[dict]:
    cur.execute(
        """
        SELECT u.id, u.username, f.status
        FROM friendships f
        JOIN users u ON u.id = f.user_b
        WHERE f.user_a = %s AND f.status IN ('blocked', 'shadow_blocked')
        ORDER BY u.username
        """,
        (me,),
    )
    return cur.fetchall()


def delete_all_for(cur: Cursor, user_id: int) -> None:
    cur.execute("DELETE FROM friendships WHERE %s IN (user_a, user_b)", (user_id,))
