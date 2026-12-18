"""SQL for the users table. Lookups ignore soft-deleted rows."""

from psycopg2.extensions import cursor as Cursor


def create_user(cur: Cursor, username: str, password_hash: str) -> dict:
    cur.execute(
        """
        INSERT INTO users (username, password_hash)
        VALUES (%s, %s)
        RETURNING id, username, created_at
        """,
        (username, password_hash),
    )
    return cur.fetchone()


def get_active_by_username(cur: Cursor, username: str) -> dict | None:
    cur.execute(
        """
        SELECT id, username, password_hash, created_at
        FROM users
        WHERE username = %s AND deleted_at IS NULL
        """,
        (username,),
    )
    return cur.fetchone()


def get_active_by_id(cur: Cursor, user_id: int) -> dict | None:
    cur.execute(
        """
        SELECT id, username, created_at
        FROM users
        WHERE id = %s AND deleted_at IS NULL
        """,
        (user_id,),
    )
    return cur.fetchone()


def search(cur: Cursor, me: int, query: str, limit: int) -> list[dict]:
    """Username prefix search. Hides users who have (normally) blocked `me`."""
    pattern = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    cur.execute(
        """
        SELECT u.id, u.username
        FROM users u
        WHERE u.deleted_at IS NULL
          AND u.id <> %(me)s
          AND u.username ILIKE %(pattern)s
          AND NOT EXISTS (
              SELECT 1 FROM friendships f
              WHERE f.user_a = u.id AND f.user_b = %(me)s AND f.status = 'blocked'
          )
        ORDER BY u.username
        LIMIT %(limit)s
        """,
        {"me": me, "pattern": pattern, "limit": limit},
    )
    return cur.fetchall()


def soft_delete(cur: Cursor, user_id: int) -> bool:
    cur.execute(
        "UPDATE users SET deleted_at = now() WHERE id = %s AND deleted_at IS NULL",
        (user_id,),
    )
    return cur.rowcount == 1
