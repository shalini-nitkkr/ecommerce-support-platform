import hashlib

from fastapi import APIRouter, Depends, Header, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.refund import Refund
from app.models.user import User
from app.schemas.refunds import RefundCreate, RefundOut, RefundPage, RefundRequestOut, RefundReview
from app.security.deps import get_current_user, rate_limit, require_customer, require_staff
from app.services import refund_service
from app.utils.errors import AppError

router = APIRouter(prefix="/api/refunds", tags=["Refunds"])


def refund_out(r: Refund, staff: bool = False) -> RefundOut:
    out = RefundOut.model_validate(r)
    out.item_name = r.order.item_name if r.order else None
    if staff and r.order and r.order.customer:
        out.customer_name = r.order.customer.name
    return out


_STATUS_FOR_CODE = {
    "INVALID_ORDER": 404, "EXPIRED": 422, "ALREADY_REFUNDED": 409, "AMOUNT_EXCEEDS": 422,
    "NOT_DELIVERED": 422, "NOT_RETURNABLE": 422, "INVALID_AMOUNT": 422,
}


@router.post("", response_model=RefundRequestOut, status_code=201, dependencies=[Depends(rate_limit("refund", 10))])
def create_refund(
    data: RefundCreate,
    response: Response,
    user: User = Depends(require_customer),
    db: Session = Depends(get_db),
    idempotency_header: str | None = Header(default=None, alias="Idempotency-Key", min_length=8, max_length=100),
):
    """Request a refund. Same Idempotency-Key => same single refund (200 + duplicate=true on replays).
    Refunds above the threshold are NOT processed: they are created PENDING_REVIEW with an escalation (202)."""
    key = data.idempotency_key or idempotency_header
    if not key:  # server-side fallback so double-clicks can never create two refunds
        raw = f"{user.id}:{data.order_id}:{data.amount}:{data.ticket_id}"
        key = "auto-" + hashlib.sha256(raw.encode()).hexdigest()[:40]
    else:
        key = f"u{user.id}:{key}"  # namespace per user: keys can't collide across customers
    result = refund_service.request_refund(
        db, customer=user, order_id=data.order_id, amount=data.amount, reason=data.reason,
        ticket_id=data.ticket_id, idempotency_key=key)
    if not result.ok:
        raise AppError(_STATUS_FOR_CODE.get(result.code, 422), result.code, result.message)
    if result.duplicate:
        response.status_code = 200
    elif result.code == "ESCALATED":
        response.status_code = 202
    return RefundRequestOut(ok=True, code=result.code, message=result.message, duplicate=result.duplicate,
                            refund=refund_out(result.refund), escalation_id=result.escalation.id if result.escalation else None)


@router.get("", response_model=RefundPage)
def list_refunds(
    status: str | None = Query(None, pattern="^(PENDING_REVIEW|APPROVED|REJECTED|PROCESSED)$"),
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    stmt = select(Refund)
    if not user.is_staff:
        stmt = stmt.where(Refund.requested_by == user.id)
    if status:
        stmt = stmt.where(Refund.status == status)
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    rows = db.execute(stmt.order_by(Refund.id.desc()).offset((page - 1) * page_size).limit(page_size)).scalars().all()
    return RefundPage(items=[refund_out(r, user.is_staff) for r in rows], total=total, page=page, page_size=page_size)


@router.get("/{refund_id}", response_model=RefundOut)
def get_refund(refund_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = db.get(Refund, refund_id)
    if r is None or (not user.is_staff and r.requested_by != user.id):
        raise AppError(404, "REFUND_NOT_FOUND", "Refund not found.")
    return refund_out(r, user.is_staff)


@router.patch("/{refund_id}/review", response_model=RefundOut)
def review(refund_id: int, data: RefundReview, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    """Staff approve/reject a refund that is waiting for human review."""
    return refund_out(refund_service.review_refund(db, refund_id, user, data.decision, data.note), True)
