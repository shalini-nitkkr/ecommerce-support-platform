"""FastAPI dependencies: authentication, role-based access control, rate limiting."""
import time
from collections import defaultdict, deque

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.enums import Role
from app.models.user import User
from app.security.tokens import decode_access_token
from app.utils.errors import AppError

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if creds is None:
        raise AppError(401, "NOT_AUTHENTICATED", "Please sign in to continue.")
    user_id = decode_access_token(creds.credentials)
    user = db.get(User, user_id) if user_id else None
    if user is None:
        raise AppError(401, "INVALID_TOKEN", "Your session has expired. Please sign in again.")
    return user


def require_roles(*roles: Role):
    allowed = {r.value for r in roles}

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed:
            raise AppError(403, "FORBIDDEN", "You don't have permission to do that.")
        return user

    return checker


require_customer = require_roles(Role.CUSTOMER)
require_staff = require_roles(Role.SUPPORT_AGENT, Role.ADMIN)
require_admin = require_roles(Role.ADMIN)


# --- naive in-memory sliding-window rate limiter (single process; see README limitations) ---
_hits: dict[str, deque] = defaultdict(deque)


def rate_limit(name: str, limit: int, window_seconds: int = 60):
    def dependency(request: Request) -> None:
        if not settings.rate_limit_enabled:
            return
        ip = request.client.host if request.client else "unknown"
        key = f"{name}:{ip}"
        now = time.monotonic()
        q = _hits[key]
        while q and now - q[0] > window_seconds:
            q.popleft()
        if len(q) >= limit:
            raise AppError(429, "RATE_LIMITED", "Too many requests. Please wait a moment and try again.")
        q.append(now)

    return dependency


def reset_rate_limits() -> None:
    _hits.clear()
