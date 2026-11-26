from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit import AuditLog
from app.models.enums import Role
from app.models.order import Order
from app.models.refund import Refund
from app.models.ticket import Ticket
from app.models.user import User
from app.routers.refunds import list_refunds
from app.routers.tickets import list_tickets
from app.schemas.auth import UserOut
from app.schemas.refunds import RefundPage
from app.schemas.tickets import TicketOut, TicketPage
from app.security.deps import require_admin, require_staff

router = APIRouter(prefix="/api/admin", tags=["Admin / Support dashboard"])


class DashboardOut(BaseModel):
    total_tickets: int
    open_tickets: int
    pending_tickets: int
    escalated_tickets: int
    resolved_tickets: int
    refund_requests: int
    approved_refunds: int
    rejected_refunds: int
    pending_refunds: int
    recent_tickets: list[TicketOut]


class CustomerOut(UserOut):
    order_count: int = 0
    ticket_count: int = 0


class AuditOut(BaseModel):
    id: int
    actor_id: int | None
    action: str
    entity_type: str | None
    entity_id: int | None
    details: dict | None
    created_at: str


def _count(db: Session, model, *conds) -> int:
    return db.execute(select(func.count()).select_from(model).where(*conds)).scalar_one()


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(user: User = Depends(require_staff), db: Session = Depends(get_db)):
    recent = db.execute(select(Ticket).order_by(Ticket.updated_at.desc()).limit(6)).scalars().all()
    recent_out = []
    for t in recent:
        o = TicketOut.model_validate(t)
        o.customer_name, o.customer_email = t.customer.name, t.customer.email
        recent_out.append(o)
    return DashboardOut(
        total_tickets=_count(db, Ticket),
        open_tickets=_count(db, Ticket, Ticket.status == "OPEN"),
        pending_tickets=_count(db, Ticket, Ticket.status == "PENDING"),
        escalated_tickets=_count(db, Ticket, Ticket.status == "ESCALATED"),
        resolved_tickets=_count(db, Ticket, Ticket.status.in_(("RESOLVED", "CLOSED"))),
        refund_requests=_count(db, Refund),
        approved_refunds=_count(db, Refund, Refund.status.in_(("APPROVED", "PROCESSED"))),
        rejected_refunds=_count(db, Refund, Refund.status == "REJECTED"),
        pending_refunds=_count(db, Refund, Refund.status == "PENDING_REVIEW"),
        recent_tickets=recent_out,
    )


@router.get("/tickets", response_model=TicketPage, dependencies=[Depends(require_staff)])
def admin_tickets(page_result: TicketPage = Depends(list_tickets)):
    """Search + filter + paginate every ticket (same query params as GET /api/tickets)."""
    return page_result


@router.get("/refunds", response_model=RefundPage, dependencies=[Depends(require_staff)])
def admin_refunds(page_result: RefundPage = Depends(list_refunds)):
    return page_result


@router.get("/customers", response_model=list[CustomerOut])
def customers(user: User = Depends(require_staff), db: Session = Depends(get_db)):
    rows = db.execute(select(User).where(User.role == Role.CUSTOMER.value).order_by(User.id)).scalars().all()
    out = []
    for u in rows:
        c = CustomerOut.model_validate(u)
        c.order_count = _count(db, Order, Order.customer_id == u.id)
        c.ticket_count = _count(db, Ticket, Ticket.customer_id == u.id)
        out.append(c)
    return out


@router.get("/audit-logs", response_model=list[AuditOut])
def audit_logs(limit: int = Query(50, ge=1, le=200), user: User = Depends(require_admin), db: Session = Depends(get_db)):
    """ADMIN only."""
    rows = db.execute(select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)).scalars()
    return [AuditOut(id=r.id, actor_id=r.actor_id, action=r.action, entity_type=r.entity_type,
                     entity_id=r.entity_id, details=r.details, created_at=r.created_at.isoformat()) for r in rows]
