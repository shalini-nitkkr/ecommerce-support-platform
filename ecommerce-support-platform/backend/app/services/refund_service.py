"""Refund business rules. THIS MODULE IS THE FINAL AUTHORITY.

Neither the LLM nor the frontend decides whether a refund happens. Every path
(REST API, AI tool call) goes through `request_refund`, which independently verifies
ownership, order state, return window, amount, existing refunds and the escalation
threshold before anything is written.
"""
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models.enums import (
    EscalationDecision,
    OrderStatus,
    Priority,
    RefundStatus,
    SenderType,
    TicketCategory,
    TicketStatus,
)
from app.models.escalation import Escalation
from app.models.order import Order
from app.models.refund import Refund
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.tickets import TicketCreate
from app.services import audit, escalation_service, ticket_service
from app.services.mock_payment import simulate_refund_payout
from app.services.order_service import active_refund, return_window_for
from app.utils.errors import AppError


@dataclass
class RefundResult:
    code: str  # PROCESSED | ESCALATED | DUPLICATE | EXPIRED | ALREADY_REFUNDED | AMOUNT_EXCEEDS | ...
    ok: bool  # True only when a refund was created/processed/escalated (or is an exact duplicate)
    message: str
    refund: Refund | None = None
    escalation: Escalation | None = None
    duplicate: bool = False


def _fmt(amount: Decimal | float) -> str:
    return f"₹{Decimal(amount):,.2f}".replace(".00", "")


def _reject(db: Session, customer: User, order_id: int, code: str, message: str, ticket: Ticket | None) -> RefundResult:
    """Records the rejected attempt (audit trail) without exposing anything about the order."""
    audit.log_event(db, "refund.rejected_by_policy", customer.id, "order", order_id,
                    {"code": code, "ticket_id": ticket.id if ticket else None})
    db.commit()
    return RefundResult(code=code, ok=False, message=message)


def request_refund(
    db: Session,
    *,
    customer: User,
    order_id: int,
    amount: float | Decimal | None,
    reason: str,
    ticket_id: int | None,
    idempotency_key: str,
    today: date | None = None,
) -> RefundResult:
    today = today or date.today()
    audit.log_event(db, "refund.requested", customer.id, "order", order_id, {"ticket_id": ticket_id})

    # 0. Idempotency: the same key never creates a second record.
    existing = db.execute(select(Refund).where(Refund.idempotency_key == idempotency_key)).scalar_one_or_none()
    if existing is not None:
        return _duplicate(db, customer, existing)

    # 1. Ownership - lock the order row so concurrent requests serialise (no-op on SQLite).
    order = db.execute(
        select(Order).where(Order.id == order_id, Order.customer_id == customer.id).with_for_update()
    ).scalar_one_or_none()
    if order is None:
        return _reject(db, customer, order_id, "INVALID_ORDER",
                       "We couldn't find that order on your account. Please check the order ID.", None)

    # 2. Optional ticket must belong to the same customer.
    ticket: Ticket | None = None
    if ticket_id is not None:
        ticket = db.get(Ticket, ticket_id)
        if ticket is None or ticket.customer_id != customer.id:
            raise AppError(404, "TICKET_NOT_FOUND", "Ticket not found.")

    # 3. Order state + return window.
    if order.status != OrderStatus.DELIVERED.value or order.delivery_date is None:
        return _reject(db, customer, order_id, "NOT_DELIVERED",
                       f"Order ORD-{order.id} hasn't been delivered yet (status: {order.status}), so it isn't eligible "
                       "for a refund. Once it arrives you can request a return within the return window.", ticket)
    window = return_window_for(order.category)
    if window == 0:
        return _reject(db, customer, order_id, "NOT_RETURNABLE",
                       f"Items in the {order.category.title()} category are non-returnable under our policy.", ticket)
    deadline = order.delivery_date + timedelta(days=window)
    if today > deadline:
        late = (today - deadline).days
        return _reject(db, customer, order_id, "EXPIRED",
                       f"The return window for this order has expired. It was delivered on {order.delivery_date:%d %b %Y} "
                       f"and {order.category.title()} items can be returned within {window} days "
                       f"(deadline {deadline:%d %b %Y}, {late} day(s) ago).", ticket)

    # 4. Current refund status (one refund per order).
    prior = active_refund(db, order.id)
    if prior is not None:
        if prior.status == RefundStatus.PENDING_REVIEW.value:
            msg = "A refund for this order is already waiting for human review. No new request was created."
        else:
            msg = "This order has already been refunded, so it can't be refunded again."
        return _reject(db, customer, order_id, "ALREADY_REFUNDED", msg, ticket)

    # 5. Amount, validated on the server.
    refundable = Decimal(order.total_amount)
    value = refundable if amount is None else Decimal(str(amount)).quantize(Decimal("0.01"))
    if value <= 0:
        return _reject(db, customer, order_id, "INVALID_AMOUNT", "The refund amount must be greater than zero.", ticket)
    if value > refundable:
        return _reject(db, customer, order_id, "AMOUNT_EXCEEDS",
                       f"The requested amount ({_fmt(value)}) is more than the refundable amount for this order "
                       f"({_fmt(refundable)}).", ticket)

    # 6. Make sure there is a ticket to attach the refund / escalation to.
    if ticket is None:
        ticket = ticket_service.create_ticket(
            db, customer,
            TicketCreate(category=TicketCategory.REFUND, subject=f"Refund request for order ORD-{order.id}",
                         description=reason, order_id=order.id),
        )

    needs_human = value > Decimal(str(settings.refund_escalation_threshold))
    refund = Refund(
        order_id=order.id, ticket_id=ticket.id, amount=value, reason=reason,
        status=RefundStatus.PENDING_REVIEW.value if needs_human else RefundStatus.PROCESSED.value,
        requested_by=customer.id, idempotency_key=idempotency_key,
    )
    try:
        db.add(refund)
        db.flush()
    except IntegrityError:  # lost a race with an identical request
        db.rollback()
        winner = db.execute(select(Refund).where(Refund.idempotency_key == idempotency_key)).scalar_one_or_none()
        if winner is not None:
            return _duplicate(db, customer, winner)
        raise

    escalation = None
    if needs_human:
        escalation = escalation_service.create_escalation(
            db, ticket,
            summary=f"Customer requests a refund of {_fmt(value)} for order ORD-{order.id} ({order.item_name}). "
                    f"Reason: {reason[:300]}",
            priority=Priority.HIGH.value,
            reason=f"Refund amount {_fmt(value)} exceeds the {_fmt(settings.refund_escalation_threshold)} auto-approval limit.",
            actor_id=customer.id, refund_id=refund.id,
        )
        audit.log_event(db, "refund.escalated", customer.id, "refund", refund.id, {"amount": float(value)})
        db.commit()
        return RefundResult(
            "ESCALATED", True,
            f"Refunds above {_fmt(settings.refund_escalation_threshold)} need human approval. Your request for "
            f"{_fmt(value)} has been sent to our support team.", refund, escalation,
        )

    refund.transaction_ref = simulate_refund_payout(value, order.id)
    ticket_service.set_status(db, ticket, TicketStatus.RESOLVED, customer.id, "refund processed")
    audit.log_event(db, "refund.processed", customer.id, "refund", refund.id, {"amount": float(value)})
    db.commit()
    return RefundResult("PROCESSED", True, f"Refund of {_fmt(value)} processed.", refund)


def _duplicate(db: Session, customer: User, existing: Refund) -> RefundResult:
    if existing.requested_by != customer.id:
        # Someone else's key: behave as if nothing exists.
        raise AppError(409, "IDEMPOTENCY_CONFLICT", "This idempotency key can't be used.")
    audit.log_event(db, "refund.duplicate_blocked", customer.id, "refund", existing.id)
    db.commit()
    return RefundResult("DUPLICATE", True,
                        f"This refund request was already received (refund #{existing.id}, status {existing.status}). "
                        "No duplicate was created.", existing, duplicate=True)


def review_refund(db: Session, refund_id: int, reviewer: User, decision: str, note: str | None) -> Refund:
    """Human approval/rejection of a PENDING_REVIEW refund (staff only - enforced in the router)."""
    refund = db.execute(select(Refund).where(Refund.id == refund_id).with_for_update()).scalar_one_or_none()
    if refund is None:
        raise AppError(404, "REFUND_NOT_FOUND", "Refund not found.")
    if refund.status != RefundStatus.PENDING_REVIEW.value:
        raise AppError(409, "NOT_PENDING", "Only refunds that are waiting for review can be approved or rejected.")
    ticket = refund.ticket
    approve = decision == RefundStatus.APPROVED.value
    refund.status = RefundStatus.APPROVED.value if approve else RefundStatus.REJECTED.value
    refund.reviewed_by = reviewer.id
    if approve:
        refund.transaction_ref = simulate_refund_payout(Decimal(refund.amount), refund.order_id)

    for esc in db.execute(select(Escalation).where(Escalation.refund_id == refund.id)).scalars():
        esc.decision = EscalationDecision.APPROVED.value if approve else EscalationDecision.REJECTED.value
        esc.assigned_to = esc.assigned_to or reviewer.id
        if note:
            esc.internal_note = note
    if ticket is not None:
        text = (f"Good news - your refund of {_fmt(refund.amount)} has been approved by our team."
                if approve else
                f"We've reviewed your refund request of {_fmt(refund.amount)} and unfortunately can't approve it.")
        ticket_service.add_message(db, ticket, SenderType.SUPPORT_AGENT, text)
        ticket_service.set_status(db, ticket, TicketStatus.RESOLVED, reviewer.id, f"refund {refund.status.lower()}")
    audit.log_event(db, "refund.approved" if approve else "refund.rejected", reviewer.id, "refund", refund.id,
                    {"amount": float(refund.amount)})
    db.commit()
    return refund
