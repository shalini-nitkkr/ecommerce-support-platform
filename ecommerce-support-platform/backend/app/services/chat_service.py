"""Glue between a customer's chat message, the AI agent, and the persisted conversation."""
from sqlalchemy.orm import Session

from app.ai import agent as agent_module
from app.ai.guardrails import detect_prompt_injection
from app.ai.agent import LLMUnavailable
from app.ai.tools import ToolContext, execute_tool
from app.models.enums import SenderType, TicketStatus
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.tickets import ChatOut, MessageOut, ToolTrace
from app.services import audit, ticket_service
from app.utils.errors import AppError
from app.utils.logging import get_logger

log = get_logger("app.chat")

UNAVAILABLE_TEXT = ("Our AI assistant is temporarily unavailable, so I couldn't act on your request. "
                    "Nothing was changed. I've alerted our support team and a human will follow up on this ticket.")


def handle_chat(db: Session, customer: User, ticket: Ticket, text: str) -> ChatOut:
    if ticket.status == TicketStatus.CLOSED.value:
        raise AppError(409, "TICKET_CLOSED", "This ticket is closed. Please open a new ticket.")

    # 1. Persist the customer's message first so it is never lost.
    history = [(m.sender_type, m.content) for m in ticket.messages]
    customer_msg = ticket_service.add_message(db, ticket, SenderType.CUSTOMER, text)
    if ticket.status == TicketStatus.RESOLVED.value:
        ticket_service.set_status(db, ticket, TicketStatus.OPEN, customer.id, "customer replied")
    elif ticket.status == TicketStatus.PENDING.value:
        ticket_service.set_status(db, ticket, TicketStatus.OPEN, customer.id, "customer replied")
    if detect_prompt_injection(text):
        audit.log_event(db, "ai.prompt_injection_detected", customer.id, "ticket", ticket.id)
    db.commit()

    # 2. Run the agent. Any failure becomes a safe message - never a fake success.
    ctx = ToolContext(db=db, customer=customer, ticket=ticket)
    mode, policy_excerpt = "mock", None
    try:
        agent = agent_module.get_agent()
        mode = agent.mode
        reply = agent.respond(ctx, text, history)
        reply_text, policy_excerpt = reply.text, reply.policy_excerpt
    except LLMUnavailable as exc:
        log.error("llm unavailable", extra={"error_type": str(exc)})
        db.rollback()
        execute_tool(ctx, "escalate_to_human", {
            "ticket_id": ticket.id, "priority": "HIGH",
            "summary": "AI assistant was unavailable while handling the customer's message; please follow up manually."})
        reply_text = UNAVAILABLE_TEXT
    except Exception as exc:  # noqa: BLE001
        log.error("agent failure", extra={"error_type": type(exc).__name__})
        db.rollback()
        reply_text = ("Sorry, something went wrong while handling your message. Nothing was changed. "
                      "Please try again, or ask for a human agent.")

    # 3. Persist the assistant's reply.
    ai_msg = ticket_service.add_message(db, ticket, SenderType.AI_AGENT, reply_text)
    db.commit()
    db.refresh(ticket)
    return ChatOut(
        customer_message=MessageOut.model_validate(customer_msg),
        ai_message=MessageOut.model_validate(ai_msg),
        actions=[ToolTrace(**t) for t in ctx.trace],
        ticket_status=ticket.status,
        ai_mode=mode,
        policy_excerpt=policy_excerpt,
    )
