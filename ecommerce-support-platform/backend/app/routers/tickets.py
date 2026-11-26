from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import SenderType, TicketStatus
from app.models.ticket import InternalNote, Ticket
from app.models.user import User
from app.schemas.auth import UserOut
from app.schemas.escalations import EscalationOut
from app.schemas.orders import OrderOut
from app.schemas.refunds import RefundOut
from app.schemas.tickets import (
    ChatIn, ChatOut, MessageCreate, MessageOut, NoteCreate, NoteOut, TicketCreate,
    TicketDetailOut, TicketOut, TicketPage, TicketPatch,
)
from app.security.deps import get_current_user, rate_limit, require_customer, require_staff
from app.services import audit, chat_service, order_service, ticket_service
from app.utils.errors import AppError

router = APIRouter(prefix="/api/tickets", tags=["Tickets"])


def ticket_out(ticket: Ticket, staff: bool) -> TicketOut:
    out = TicketOut.model_validate(ticket)
    if staff:
        out.customer_name, out.customer_email = ticket.customer.name, ticket.customer.email
    return out


def ticket_detail(db: Session, ticket: Ticket, user: User) -> TicketDetailOut:
    detail = TicketDetailOut.model_validate(ticket_out(ticket, user.is_staff).model_dump())
    detail.messages = [MessageOut.model_validate(m) for m in ticket.messages]
    detail.escalated = any(e.decision == "PENDING" for e in ticket.escalations) or ticket.status == "ESCALATED"
    if ticket.order is not None:
        detail.order = order_service.to_order_out(db, ticket.order, include_customer=user.is_staff)
    refunds = []
    for r in ticket.refunds:
        ro = RefundOut.model_validate(r)
        ro.item_name = r.order.item_name if r.order else None
        refunds.append(ro)
    detail.refunds = refunds
    if user.is_staff:  # internal data NEVER leaves this branch
        detail.customer = UserOut.model_validate(ticket.customer)
        detail.escalations = [EscalationOut.model_validate(e) for e in ticket.escalations]
        detail.internal_notes = [
            NoteOut(id=n.id, ticket_id=n.ticket_id, author_id=n.author_id, author_name=n.author.name,
                    content=n.content, created_at=n.created_at) for n in ticket.notes
        ]
    return detail


@router.post("", response_model=TicketOut, status_code=201)
def create_ticket(data: TicketCreate, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    return ticket_out(ticket_service.create_ticket(db, user, data), False)


@router.get("", response_model=TicketPage)
def list_tickets(
    q: str | None = Query(None, max_length=100),
    status: TicketStatus | None = None,
    priority: str | None = Query(None, pattern="^(LOW|MEDIUM|HIGH|URGENT)$"),
    category: str | None = Query(None, pattern="^[A-Z]{3,12}$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows, total = ticket_service.list_tickets(
        db, user, q=q, status=status.value if status else None, priority=priority, category=category,
        page=page, page_size=page_size)
    return TicketPage(items=[ticket_out(t, user.is_staff) for t in rows], total=total, page=page, page_size=page_size)


@router.get("/{ticket_id}", response_model=TicketDetailOut)
def get_ticket(ticket_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ticket_detail(db, ticket_service.get_ticket_for_user(db, user, ticket_id), user)


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(ticket_id: int, data: TicketPatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ticket = ticket_service.get_ticket_for_user(db, user, ticket_id)
    if not user.is_staff:
        # Customers may only close their own ticket.
        if data.priority is not None or data.status not in (None, TicketStatus.CLOSED):
            raise AppError(403, "FORBIDDEN", "You can only close your own ticket.")
    if data.status is not None:
        ticket_service.set_status(db, ticket, data.status, user.id, "manual update")
    if data.priority is not None and data.priority.value != ticket.priority:
        audit.log_event(db, "ticket.priority_updated", user.id, "ticket", ticket.id,
                        {"from": ticket.priority, "to": data.priority.value})
        ticket.priority = data.priority.value
    db.commit()
    return ticket_out(ticket, user.is_staff)


@router.get("/{ticket_id}/messages", response_model=list[MessageOut])
def list_messages(ticket_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ticket = ticket_service.get_ticket_for_user(db, user, ticket_id)
    return [MessageOut.model_validate(m) for m in ticket.messages]


@router.post("/{ticket_id}/messages", response_model=MessageOut, status_code=201)
def post_message(ticket_id: int, data: MessageCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Plain message (no AI). Customers post as CUSTOMER, staff reply as SUPPORT_AGENT."""
    ticket = ticket_service.get_ticket_for_user(db, user, ticket_id)
    if ticket.status == TicketStatus.CLOSED.value and not user.is_staff:
        raise AppError(409, "TICKET_CLOSED", "This ticket is closed.")
    msg = ticket_service.add_message(db, ticket, SenderType.SUPPORT_AGENT if user.is_staff else SenderType.CUSTOMER, data.content)
    if user.is_staff and ticket.status == TicketStatus.OPEN.value:
        ticket_service.set_status(db, ticket, TicketStatus.PENDING, user.id, "staff replied")
    elif not user.is_staff and ticket.status in (TicketStatus.PENDING.value, TicketStatus.RESOLVED.value):
        ticket_service.set_status(db, ticket, TicketStatus.OPEN, user.id, "customer replied")
    db.commit()
    return MessageOut.model_validate(msg)


@router.post("/{ticket_id}/chat", response_model=ChatOut, dependencies=[Depends(rate_limit("chat", 30))])
def chat(ticket_id: int, data: ChatIn, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    """Send a message to the AI support agent. The agent's reply and every tool action are persisted."""
    ticket = ticket_service.get_ticket_for_user(db, user, ticket_id)
    return chat_service.handle_chat(db, user, ticket, data.message)


@router.post("/{ticket_id}/notes", response_model=NoteOut, status_code=201)
def add_note(ticket_id: int, data: NoteCreate, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    ticket = ticket_service.get_ticket_for_user(db, user, ticket_id)
    note = InternalNote(ticket_id=ticket.id, author_id=user.id, content=data.content)
    db.add(note)
    db.flush()
    audit.log_event(db, "ticket.note_added", user.id, "ticket", ticket.id)
    db.commit()
    return NoteOut(id=note.id, ticket_id=note.ticket_id, author_id=user.id, author_name=user.name,
                   content=note.content, created_at=note.created_at)
