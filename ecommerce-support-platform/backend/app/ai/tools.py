"""The four tools the support agent may call.

Safety design:
* The customer identity and the ticket come from the server-side ToolContext, NEVER from model arguments.
* Arguments are validated with Pydantic; unknown tools / bad arguments are rejected.
* process_refund merely *requests* a refund; refund_service decides.
* Any exception is converted into a safe error result - the agent can never report success on failure.
"""
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.enums import Priority
from app.models.ticket import Ticket
from app.models.user import User
from app.rag import policy_retriever
from app.services import escalation_service, order_service, refund_service
from app.utils.logging import get_logger

log = get_logger("app.ai.tools")


@dataclass
class ToolContext:
    db: Session
    customer: User
    ticket: Ticket
    trace: list[dict] = field(default_factory=list)


class OrderArgs(BaseModel):
    order_id: int = Field(ge=1)


class PolicyArgs(BaseModel):
    category: str | None = Field(default=None, max_length=60)
    query: str | None = Field(default=None, max_length=300)


class RefundArgs(BaseModel):
    order_id: int = Field(ge=1)
    amount: float | None = Field(default=None, gt=0, le=10_000_000)
    reason: str = Field(default="Customer requested a refund", min_length=3, max_length=500)


class EscalateArgs(BaseModel):
    ticket_id: int = Field(ge=1)
    summary: str = Field(min_length=3, max_length=1000)
    priority: Priority = Priority.MEDIUM


def _fail(code: str, message: str) -> dict:
    return {"ok": False, "code": code, "message": message}


def get_order_details(ctx: ToolContext, args: OrderArgs) -> dict:
    order = order_service.get_customer_order(ctx.db, ctx.customer, args.order_id)
    if order is None:
        return _fail("ORDER_NOT_FOUND", "We couldn't find that order on your account.")
    out = order_service.to_order_out(ctx.db, order)
    return {
        "ok": True, "code": "OK",
        "order": {
            "id": order.id, "status": order.status, "delivery_date": str(order.delivery_date) if order.delivery_date else None,
            "category": order.category, "item_name": order.item_name, "item_price": float(order.item_price),
            "total_amount": float(order.total_amount), "return_window_days": out.return_window_days,
            "return_window_ends": str(out.return_window_ends) if out.return_window_ends else None,
            "refund_status": out.refund_status,
        },
    }


def search_return_policy(ctx: ToolContext, args: PolicyArgs) -> dict:
    query = args.query or f"{args.category or ''} return refund policy"
    chunks = policy_retriever.search_policy(query, args.category, k=3)
    if not chunks:
        return _fail("NO_POLICY_FOUND", "No matching policy section was found.")
    return {
        "ok": True, "code": "OK",
        "source": "backend/data/refund_policy.md",
        "sections": [{"section": c.section, "text": c.text, "score": c.score} for c in chunks],
        "category_rule": policy_retriever.category_rule_line(args.category) if args.category else None,
    }


def process_refund(ctx: ToolContext, args: RefundArgs) -> dict:
    # Deterministic key => a retry or a repeated identical request can never create a second refund.
    key = f"ai:{ctx.customer.id}:{ctx.ticket.id}:{args.order_id}:{args.amount if args.amount is not None else 'full'}"
    last_error: Exception | None = None
    for _attempt in range(2):  # one safe retry (idempotent)
        try:
            result = refund_service.request_refund(
                ctx.db, customer=ctx.customer, order_id=args.order_id, amount=args.amount,
                reason=args.reason, ticket_id=ctx.ticket.id, idempotency_key=key,
            )
            refund = result.refund
            return {
                "ok": result.ok, "code": result.code, "message": result.message, "duplicate": result.duplicate,
                "refund": {"id": refund.id, "amount": float(refund.amount), "status": refund.status,
                           "transaction_ref": refund.transaction_ref} if refund else None,
                "escalation_id": result.escalation.id if result.escalation else None,
            }
        except SQLAlchemyError as exc:
            ctx.db.rollback()
            last_error = exc
            log.error("process_refund db failure", extra={"error_type": type(exc).__name__})
    return _fail("TOOL_FAILURE", f"The refund system is unavailable ({type(last_error).__name__}). Nothing was changed.")


def escalate_to_human(ctx: ToolContext, args: EscalateArgs) -> dict:
    if args.ticket_id != ctx.ticket.id:
        return _fail("INVALID_TICKET", "That ticket isn't part of this conversation.")
    try:
        esc = escalation_service.create_escalation(
            ctx.db, ctx.ticket, summary=args.summary, priority=args.priority.value,
            reason="Escalated by the AI assistant", actor_id=ctx.customer.id,
        )
        ctx.db.commit()
        return {"ok": True, "code": "ESCALATED", "escalation_id": esc.id,
                "message": "A human support specialist has been notified."}
    except SQLAlchemyError as exc:
        ctx.db.rollback()
        log.error("escalate db failure", extra={"error_type": type(exc).__name__})
        return _fail("TOOL_FAILURE", "Couldn't create the escalation. Nothing was changed.")


REGISTRY: dict[str, tuple[type[BaseModel], Any]] = {
    "get_order_details": (OrderArgs, get_order_details),
    "search_return_policy": (PolicyArgs, search_return_policy),
    "process_refund": (RefundArgs, process_refund),
    "escalate_to_human": (EscalateArgs, escalate_to_human),
}


def execute_tool(ctx: ToolContext, name: str, raw_args: Any) -> dict:
    """Single choke point for every tool call, whether it came from the mock or a real LLM."""
    if name not in REGISTRY or not isinstance(raw_args, dict):
        result = _fail("UNKNOWN_TOOL", "That action isn't available.")
    else:
        model, fn = REGISTRY[name]
        try:
            result = fn(ctx, model(**raw_args))
        except ValidationError:
            result = _fail("INVALID_ARGUMENTS", "The request was missing valid details.")
        except SQLAlchemyError as exc:
            ctx.db.rollback()
            log.error("tool db failure", extra={"tool": name, "error_type": type(exc).__name__})
            result = _fail("TOOL_FAILURE", "A database problem occurred. Nothing was changed.")
        except Exception as exc:  # noqa: BLE001 - any tool bug must still fail safe
            ctx.db.rollback()
            log.error("tool failure", extra={"tool": name, "error_type": type(exc).__name__})
            result = _fail("TOOL_FAILURE", "That action failed. Nothing was changed.")
    ctx.trace.append({"tool": name, "ok": bool(result.get("ok")), "code": result.get("code"),
                      "detail": result.get("message")})
    return result


OPENAI_TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "get_order_details",
        "description": "Get status, delivery date, category, price and total of the signed-in customer's order.",
        "parameters": {"type": "object", "properties": {"order_id": {"type": "integer"}}, "required": ["order_id"]}}},
    {"type": "function", "function": {
        "name": "search_return_policy",
        "description": "Search the local refund/return policy document for rules about a product category.",
        "parameters": {"type": "object", "properties": {"category": {"type": "string"}, "query": {"type": "string"}}}}},
    {"type": "function", "function": {
        "name": "process_refund",
        "description": "Request a refund. The backend validates and may reject or escalate it; report its result exactly.",
        "parameters": {"type": "object", "properties": {
            "order_id": {"type": "integer"}, "amount": {"type": "number"}, "reason": {"type": "string"}},
            "required": ["order_id", "reason"]}}},
    {"type": "function", "function": {
        "name": "escalate_to_human",
        "description": "Escalate this ticket to a human support specialist.",
        "parameters": {"type": "object", "properties": {
            "ticket_id": {"type": "integer"}, "summary": {"type": "string"},
            "priority": {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH", "URGENT"]}},
            "required": ["ticket_id", "summary", "priority"]}}},
]
