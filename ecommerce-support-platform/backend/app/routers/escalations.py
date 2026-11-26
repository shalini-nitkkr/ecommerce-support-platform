import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.escalation import Escalation
from app.models.user import User
from app.schemas.escalations import EscalationOut, EscalationPatch
from app.security.deps import require_staff
from app.services import escalation_service
from app.utils.errors import AppError

router = APIRouter(prefix="/api/escalations", tags=["Escalations (staff only)"])


def esc_out(e: Escalation) -> EscalationOut:
    out = EscalationOut.model_validate(e)
    out.ticket_subject = e.ticket.subject
    out.customer_name = e.ticket.customer.name
    out.refund_amount = float(e.refund.amount) if e.refund else None
    return out


@router.get("", response_model=list[EscalationOut])
def list_escalations(
    decision: str | None = Query(None, pattern="^(PENDING|APPROVED|REJECTED|MORE_INFO_REQUESTED)$"),
    user: User = Depends(require_staff), db: Session = Depends(get_db),
):
    stmt = select(Escalation).order_by(Escalation.id.desc())
    if decision:
        stmt = stmt.where(Escalation.decision == decision)
    return [esc_out(e) for e in db.execute(stmt).scalars()]


@router.get("/{escalation_id}", response_model=EscalationOut)
def get_escalation(escalation_id: int, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    e = db.get(Escalation, escalation_id)
    if e is None:
        raise AppError(404, "ESCALATION_NOT_FOUND", "Escalation not found.")
    return esc_out(e)


@router.patch("/{escalation_id}", response_model=EscalationOut)
def decide_escalation(escalation_id: int, data: EscalationPatch, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    """Approve / reject (applies the decision to the linked refund) or request more information."""
    e = db.get(Escalation, escalation_id)
    if e is None:
        raise AppError(404, "ESCALATION_NOT_FOUND", "Escalation not found.")
    if data.assigned_to is not None:
        assignee = db.get(User, data.assigned_to)
        if assignee is None or not assignee.is_staff:
            raise AppError(422, "INVALID_ASSIGNEE", "Escalations can only be assigned to staff.")
    escalation_service.update_escalation(
        db, e, user, decision=data.decision, internal_note=data.internal_note,
        message_to_customer=data.message_to_customer, assigned_to=data.assigned_to)
    db.refresh(e)
    return esc_out(e)
