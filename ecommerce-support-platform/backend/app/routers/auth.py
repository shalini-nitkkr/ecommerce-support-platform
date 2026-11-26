from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import Role
from app.models.user import User
from app.schemas.auth import LoginIn, RegisterIn, TokenOut, UserOut
from app.security.deps import get_current_user, rate_limit
from app.security.passwords import hash_password, verify_password
from app.security.tokens import create_access_token
from app.services import audit
from app.utils.errors import AppError

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

# Pre-computed hash so failed logins for unknown emails take the same time as wrong passwords.
_DUMMY_HASH = hash_password("not-a-real-password-1")


def _authenticate(db: Session, data: LoginIn) -> User:
    user = db.execute(select(User).where(func.lower(User.email) == data.email.strip().lower())).scalar_one_or_none()
    ok = verify_password(data.password, user.password_hash if user else _DUMMY_HASH)
    if not user or not ok:
        audit.log_event(db, "auth.login_failed", None, "user", None)
        db.commit()
        raise AppError(401, "INVALID_CREDENTIALS", "Incorrect email or password.")
    return user


@router.post("/register", response_model=TokenOut, status_code=201, dependencies=[Depends(rate_limit("register", 10))])
def register(data: RegisterIn, db: Session = Depends(get_db)):
    """Public self-registration. Always creates a CUSTOMER - staff accounts can't be self-created."""
    email = data.email.lower()
    if db.execute(select(User).where(func.lower(User.email) == email)).scalar_one_or_none():
        raise AppError(409, "EMAIL_TAKEN", "An account with this email already exists.")
    user = User(name=data.name, email=email, password_hash=hash_password(data.password), role=Role.CUSTOMER.value)
    db.add(user)
    db.flush()
    audit.log_event(db, "auth.registered", user.id, "user", user.id)
    db.commit()
    return TokenOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut, dependencies=[Depends(rate_limit("login", 10))])
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = _authenticate(db, data)
    audit.log_event(db, "auth.login", user.id, "user", user.id)
    db.commit()
    return TokenOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


@router.post("/staff-login", response_model=TokenOut, dependencies=[Depends(rate_limit("login", 10))])
def staff_login(data: LoginIn, db: Session = Depends(get_db)):
    """Login for the internal dashboard. Customers get 403 even with a correct password."""
    user = _authenticate(db, data)
    if not user.is_staff:
        audit.log_event(db, "auth.staff_login_denied", user.id, "user", user.id)
        db.commit()
        raise AppError(403, "FORBIDDEN", "This account doesn't have access to the support dashboard.")
    audit.log_event(db, "auth.staff_login", user.id, "user", user.id)
    db.commit()
    return TokenOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


@router.post("/logout", status_code=204)
def logout(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Tokens are stateless; the client discards its token. We record the event for the audit trail."""
    audit.log_event(db, "auth.logout", user.id, "user", user.id)
    db.commit()


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
