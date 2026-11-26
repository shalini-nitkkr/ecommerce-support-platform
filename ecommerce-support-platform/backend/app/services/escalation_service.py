import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import EscalationDecision, Priority, SenderType, TicketStatus
from app.models.escalation import Escalation
from app.models.ticket import Ticket
from app.models.user import User
from app.services import audit, ticket_service
from app.utils.errors import AppError


def _conversation_snapshot(ticket: Ticket, limit: int = 12) -> str:
    msgs = [{"from": m.sender_type, "text": m.content[:500]} for m in ticket.messages[-limit:]]
    return json.dumps(msgs, ensure_ascii=False)


def create_escalation(
    db: Session,
    ticket: Ticket,
    *,
    summary: str,
    priority: str,
    reason: str,
    actor_id: int | None,
    refund_id: int | None = None,
) -> Escalation:
    """Creates (or returns the existing pending) escalation for this ticket + refund."""
    existing = db.execute(
        select(Escalation).where(
            Escalation.ticket_id == ticket.id,
            Escalation.refund_id == refund_id,
            Escalation.decision == EscalationDecision.PENDING.value,
        )
    ).scalars().first()
    if existing:
        return existing
    esc = Escalation(
        ticket_id=ticket.id,
        refund_id=refund_id,
        summary=summary[:1000],
        reason=reason[:500],
        context=_conversation_snapshot(ticket),
        priority=priority,
    )
    db.add(esc)
    db.flush()
    if ticket.priority not in (Priority.HIGH.value, Priority.URGENT.value):
        ticket.priority = Priority.HIGH.value
    ticket_service.set_status(db, ticket, TicketStatus.ESCALATED, actor_id, "escalated")
    audit.log_event(db, "escalation.created", actor_id, "escalation", esc.id,
                    {"ticket_id": ticket.id, "refund_id": refund_id, "priority": priority})
    return esc


def update_escalation(
    db: Session,
    esc: Escalation,
    staff: User,
    *,
    decision: EscalationDecision,
    internal_note: str | None,
    message_to_customer: str | None,
    assigned_to: int | None,
) -> Escalation:
    from app.services import refund_service  # local import: refund_service imports this module

    ticket = esc.ticket
    esc.assigned_to = assigned_to or staff.id
    if internal_note:
        esc.internal_note = internal_note

    if decision in (EscalationDecision.APPROVED, EscalationDecision.REJECTED):
        if esc.decision != EscalationDecision.PENDING.value and esc.decision != EscalationDecision.MORE_INFO_REQUESTED.value:
            raise AppError(409, "ALREADY_DECIDED", "This escalation has already been decided.")
        if esc.refund_id:
            refund_service.review_refund(db, esc.refund_id, staff, decision.value, internal_note)
        else:
            esc.decision = decision.value
            ticket_service.set_status(db, ticket, TicketStatus.RESOLVED, staff.id, "escalation decided")
            ticket_service.add_message(db, ticket, SenderType.SUPPORT_AGENT,
                                       message_to_customer or "A support specialist has reviewed your case and resolved it.")
            audit.log_event(db, f"escalation.{decision.value.lower()}", staff.id, "escalation", esc.id)
    else:  # MORE_INFO_REQUESTED
        if esc.decision in (EscalationDecision.APPROVED.value, EscalationDecision.REJECTED.value):
            raise AppError(409, "ALREADY_DECIDED", "This escalation has already been decided.")
        esc.decision = decision.value
        ticket_service.add_message(db, ticket, SenderType.SUPPORT_AGENT,
                                   f"We need a bit more information: {message_to_customer}")
        ticket_service.set_status(db, ticket, TicketStatus.PENDING, staff.id, "more information requested")
        audit.log_event(db, "escalation.more_info_requested", staff.id, "escalation", esc.id)
    db.commit()
    return esc
