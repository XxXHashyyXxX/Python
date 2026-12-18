"""Redis deny list for logged-out sessions and used refresh tokens.

Keys expire on their own once the tokens they block would have expired anyway,
so the deny list never grows without bound.
"""

from redis import Redis

SESSION_PREFIX = "denylist:session:"
REFRESH_PREFIX = "denylist:refresh:"


def revoke_session(r: Redis, session_id: str, ttl_seconds: int) -> None:
    """Kill every access and refresh token issued for this login."""
    r.set(SESSION_PREFIX + session_id, "1", ex=ttl_seconds)


def is_session_revoked(r: Redis, session_id: str) -> bool:
    return r.exists(SESSION_PREFIX + session_id) == 1


def consume_refresh_token(r: Redis, jti: str, ttl_seconds: int) -> bool:
    """Mark a refresh token as used.

    Returns False if it had already been used, which means someone is
    replaying an old refresh token (SET NX makes the check-and-mark atomic).
    """
    return bool(r.set(REFRESH_PREFIX + jti, "1", ex=ttl_seconds, nx=True))
