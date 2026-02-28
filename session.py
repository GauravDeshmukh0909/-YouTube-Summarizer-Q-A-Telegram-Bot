import time
import logging
from typing import Optional
from config import CACHE_TTL_SECONDS

logger = logging.getLogger(__name__)

# Per-user session store
# { user_id: { "transcript": str, "video_id": str, "language": str, "updated_at": float } }
_sessions: dict = {}


def set_session(user_id: int, data: dict):
    """Merge data into the user's session."""
    existing = _sessions.get(user_id, {})
    _sessions[user_id] = {**existing, **data, "updated_at": time.time()}
    logger.debug(f"[session] Updated for user {user_id}: keys={list(data.keys())}")


def get_session(user_id: int) -> Optional[dict]:
    """Return session if it exists and hasn't expired."""
    session = _sessions.get(user_id)
    if not session:
        return None
    if time.time() - session.get("updated_at", 0) > CACHE_TTL_SECONDS:
        logger.info(f"[session] Expired for user {user_id}")
        del _sessions[user_id]
        return None
    return session


def clear_session(user_id: int):
    """Delete a user's session."""
    _sessions.pop(user_id, None)
    logger.info(f"[session] Cleared for user {user_id}")


def active_session_count() -> int:
    """Count non-expired sessions (for monitoring)."""
    now = time.time()
    return sum(
        1 for s in _sessions.values()
        if now - s.get("updated_at", 0) <= CACHE_TTL_SECONDS
    )
