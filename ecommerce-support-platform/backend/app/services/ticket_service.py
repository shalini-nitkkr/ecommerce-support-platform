from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.enums import Priority, SenderType, TicketStatus
from app.models.ticket import Message, Ticket
from app.models.user import User
from app.schemas.tickets import TicketCreate
from app.services import audit
from app.services.order_service import get_customer_order
from app.utils.errors import AppError


def create_ticket(db: Session, customer: User, data: TicketCreate) -> Ticket:
    if data.order_id is not None and get_customer_order(db, customer, data.order_id) is None:
        # Same message whether the order is missing or belongs to someone else.
        raise AppError(404, "ORDER_NOT_FOUND", "We couldn't find that order on your account.")
    priority = Priority.HIGH.value if data.category.value in ("REFUND", "PAYMENT") else Priority.MEDIUM.value
    ticket = Ticket(
        customer_id=customer.id,
        order_id=data.order_id,
        subject=data.subject,
        description=data.description,
        category=data.category.value,
        status=TicketStatus.OPEN.value,
        priority=priority,
    )
    db.add(ticket)
    db.flush()
    # The description becomes the first message of the conversation.
    db.add(Message(ticket_id=ticket.id, sender_type=SenderType.CUSTOMER.value, content=data.description))
    audit.log_event(db, "ticket.created", customer.id, "ticket", ticket.id, {"category": ticket.category})
    db.commit()
    return ticket


def get_ticket_for_user(db: Session, user: User, ticket_id: int) -> Ticket:
    """Customers only ever see their own tickets; anything else is a 404 (no existence leak)."""
    ticket = db.get(Ticket, ticket_id)
    if ticket is None or (not user.is_staff and ticket.customer_id != user.id):
        raise AppError(404, "TICKET_NOT_FOUND", "Ticket not found.")
    return ticket


def add_message(db: Session, ticket: Ticket, sender: SenderType, content: str) -> Message:
    msg = Message(ticket_id=ticket.id, sender_type=sender.value, content=content)
    db.add(msg)
    db.flush()
    return msg


def set_status(db: Session, ticket: Ticket, status: TicketStatus, actor_id: int | None, reason: str = "") -> None:
    if ticket.status == status.value:
        return
    previous = ticket.status
    ticket.status = status.value
    audit.log_event(db, "ticket.status_updated", actor_id, "ticket", ticket.id,
                    {"from": previous, "to": status.value, "reason": reason})


def list_tickets(
    db: Session,
    user: User,
    *,
    q: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    category: str | None = None,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[Ticket], int]:
    stmt = select(Ticket)
    if not user.is_staff:
        stmt = stmt.where(Ticket.customer_id == user.id)
    if status:
        stmt = stmt.where(Ticket.status == status)
    if priority:
        stmt = stmt.where(Ticket.priority == priority)
    if category:
        stmt = stmt.where(Ticket.category == category)
    if q:
        term = q.strip().lower()
        conds = [
            func.lower(Ticket.subject).contains(term, autoescape=True),
            func.lower(Ticket.description).contains(term, autoescape=True),
        ]
        if term.lstrip("#").isdigit():
            conds.append(Ticket.id == int(term.lstrip("#")))
        if user.is_staff:
            stmt = stmt.join(User, User.id == Ticket.customer_id)
            conds += [func.lower(User.name).contains(term, autoescape=True),
                      func.lower(User.email).contains(term, autoescape=True)]
        stmt = stmt.where(or_(*conds))
    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    rows = db.execute(
        stmt.order_by(Ticket.updated_at.desc(), Ticket.id.desc()).offset((page - 1) * page_size).limit(page_size)
    ).scalars().all()
    return list(rows), total
