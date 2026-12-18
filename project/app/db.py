from collections.abc import Iterator
from pathlib import Path

from psycopg2.extensions import connection as Connection
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool

from app.config import get_settings

SCHEMA_PATH = Path(__file__).with_name("schema.sql")

_pool: ThreadedConnectionPool | None = None


def init_pool() -> None:
    global _pool
    settings = get_settings()
    _pool = ThreadedConnectionPool(
        settings.db_pool_min,
        settings.db_pool_max,
        dsn=settings.database_url,
        cursor_factory=RealDictCursor,
    )


def close_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.closeall()
        _pool = None


def apply_schema() -> None:
    conn = _get_pool().getconn()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(SCHEMA_PATH.read_text())
    finally:
        _get_pool().putconn(conn)


def _get_pool() -> ThreadedConnectionPool:
    if _pool is None:
        raise RuntimeError("Database pool is not initialised")
    return _pool


def get_conn() -> Iterator[Connection]:
    """FastAPI dependency: borrow a connection from the pool.

    Callers wrap their work in `with conn:` so psycopg2 commits on success
    and rolls back on an exception.
    """
    pool = _get_pool()
    conn = pool.getconn()
    try:
        yield conn
    finally:
        if not conn.closed:
            conn.rollback()  # no-op if the caller already committed
        pool.putconn(conn)
