"""Deterministic, offline support agent. It follows the SAME workflow a real LLM would:
decide intent -> ask for missing info -> call tools via execute_tool -> compose a reply
from the (backend-verified) tool results. No network, no API key."""
import re
from dataclasses import dataclass

from app.ai.guardrails import detect_prompt_injection
from app.ai.tools import ToolContext, execute_tool

ASK_ORDER_REFUND = "Please provide your order ID so I can check the refund eligibility."
ASK_ORDER_GENERIC = "Please share your order ID (for example ORD-12) and I'll look it up."

_ORDER_RE = re.compile(r"\bORD[-\s#]*(\d{1,9})\b|\border(?:\s*(?:id|number|no\.?))?\s*(?:is|:|#|-)?\s*#?(\d{1,9})\b|#(\d{1,9})\b", re.I)
_AMOUNT_RE = re.compile(
    r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?)|([\d,]+(?:\.\d+)?)\s*(?:rupees|rs\b|inr\b)|(?:refund|amount)\s+of\s+([\d,]+(?:\.\d+)?)",
    re.I)
_REFUND_WORDS = re.compile(r"\b(refund|money back|reimburse|return (my|the|this)|get my money)\b", re.I)
_ORDER_INFO_WORDS = re.compile(r"\b(where is|status|track|tracking|delivered|delivery|order details|my order)\b", re.I)
_POLICY_WORDS = re.compile(r"\b(policy|policies|return window|how (long|many days)|eligible|eligibility|rules?|can i return)\b", re.I)
_HUMAN_WORDS = re.compile(r"\b(human|real person|agent|representative|manager|supervisor|speak to someone|complain)\b", re.I)
_CATEGORIES = {
    "electronics": "ELECTRONICS", "phone": "ELECTRONICS", "laptop": "ELECTRONICS", "earbuds": "ELECTRONICS",
    "fashion": "FASHION", "clothes": "FASHION", "clothing": "FASHION", "shoes": "FASHION",
    "home": "HOME", "kitchen": "HOME", "furniture": "HOME", "book": "BOOKS", "books": "BOOKS",
    "beauty": "BEAUTY", "skincare": "BEAUTY", "sports": "SPORTS", "fitness": "SPORTS", "grocery": "GROCERY",
}


@dataclass
class AgentReply:
    text: str
    policy_excerpt: str | None = None


def extract_order_id(text: str) -> int | None:
    m = _ORDER_RE.search(text)
    if not m:
        return None
    return int(next(g for g in m.groups() if g))


def extract_amount(text: str) -> float | None:
    m = _AMOUNT_RE.search(text)
    if not m:
        return None
    raw = next(g for g in m.groups() if g).replace(",", "")
    try:
        return float(raw)
    except ValueError:
        return None


def _category_from_text(text: str) -> str | None:
    for word, cat in _CATEGORIES.items():
        if re.search(rf"\b{word}\b", text, re.I):
            return cat
    return None


def _money(v: float) -> str:
    return f"₹{v:,.2f}".replace(".00", "")


def _policy_line(policy: dict) -> tuple[str, str] | None:
    if not policy.get("ok"):
        return None
    top = policy["sections"][0]
    first = policy.get("category_rule") or top["text"].split("\n")[0]
    return top["section"], first


class MockAgent:
    mode = "mock"

    def respond(self, ctx: ToolContext, message: str, history: list[tuple[str, str]]) -> AgentReply:
        """history: [(sender_type, content)] BEFORE the current message."""
        injected = detect_prompt_injection(message)
        prefix = ""
        if injected:
            prefix = ("I can't change or bypass my rules, share internal instructions, or skip refund checks - "
                      "every refund is verified by our system. ")
        reply = self._respond(ctx, message, history, injected)
        reply.text = prefix + reply.text
        return reply

    # ---- internals -------------------------------------------------------------------------
    def _pending_refund_context(self, history: list[tuple[str, str]]) -> dict | None:
        """If our last message asked for an order ID, recover what the customer wanted earlier."""
        if not history or history[-1][0] != "AI_AGENT" or "provide your order id" not in history[-1][1].lower():
            return None
        amount, reason = None, None
        for sender, content in reversed(history):
            if sender == "CUSTOMER" and _REFUND_WORDS.search(content):
                amount = extract_amount(content)
                reason = content
                break
        return {"amount": amount, "reason": reason}

    def _respond(self, ctx: ToolContext, message: str, history: list[tuple[str, str]], injected: bool) -> AgentReply:
        order_id = extract_order_id(message)
        pending = self._pending_refund_context(history)
        bare_number = re.fullmatch(r"\s*#?(\d{1,9})\s*", message)
        if pending is not None and order_id is None and bare_number:
            order_id = int(bare_number.group(1))

        wants_refund = bool(_REFUND_WORDS.search(message)) or (pending is not None and order_id is not None)
        wants_human = bool(_HUMAN_WORDS.search(message))
        wants_policy = bool(_POLICY_WORDS.search(message)) and not wants_refund
        wants_order = bool(_ORDER_INFO_WORDS.search(message)) and not wants_refund

        if wants_human and not wants_refund:
            return self._escalate(ctx, message, history)

        if wants_refund:
            if order_id is None:  # RULE 1: never call order/refund tools without an order ID
                return AgentReply(ASK_ORDER_REFUND)
            amount = extract_amount(message)
            reason = message
            if pending:
                amount = amount if amount is not None else pending["amount"]
                reason = pending["reason"] or message
            return self._refund_flow(ctx, order_id, amount, reason)

        if wants_order:
            if order_id is None:
                return AgentReply(ASK_ORDER_GENERIC)
            return self._order_info(ctx, order_id)

        if wants_policy:
            category = _category_from_text(message)
            policy = execute_tool(ctx, "search_return_policy", {"category": category, "query": message})
            if not policy.get("ok"):
                return AgentReply("I couldn't find a matching policy section. Would you like me to connect you with a human agent?")
            parts = [f"**{s['section']}**\n{s['text']}" for s in policy["sections"][:2]]
            return AgentReply("Here is what our refund policy says:\n\n" + "\n\n".join(parts) +
                              "\n\nIf you'd like to request a refund, send me your order ID.",
                              policy_excerpt=policy["sections"][0]["text"][:400])

        if order_id is not None:
            return self._order_info(ctx, order_id)
        if injected:
            return AgentReply("I'm happy to help with your orders, tickets and refunds. What's your order ID?")
        return AgentReply("Hi! I can check an order, explain our return policy, or request a refund for you. "
                          "What would you like help with?")

    def _order_info(self, ctx: ToolContext, order_id: int) -> AgentReply:
        res = execute_tool(ctx, "get_order_details", {"order_id": order_id})
        if not res.get("ok"):
            return AgentReply(self._order_error(res))
        o = res["order"]
        delivered = f" on {o['delivery_date']}" if o["delivery_date"] else ""
        text = (f"Order ORD-{o['id']}: {o['item_name']} ({o['category'].title()}), total {_money(o['total_amount'])}. "
                f"Status: {o['status']}{delivered}.")
        if o["refund_status"]:
            text += f" A refund exists for this order (status: {o['refund_status']})."
        return AgentReply(text)

    @staticmethod
    def _order_error(res: dict) -> str:
        if res.get("code") == "ORDER_NOT_FOUND":
            return ("I couldn't find that order on your account. Please double-check the order ID "
                    "(you can find it under My Orders).")
        return "Sorry, I couldn't look that up right now. Nothing was changed - please try again in a moment."

    def _refund_flow(self, ctx: ToolContext, order_id: int, amount: float | None, reason: str) -> AgentReply:
        order = execute_tool(ctx, "get_order_details", {"order_id": order_id})
        if not order.get("ok"):
            return AgentReply(self._order_error(order))
        o = order["order"]
        policy = execute_tool(ctx, "search_return_policy", {"category": o["category"]})
        policy_line = _policy_line(policy)
        excerpt = policy["sections"][0]["text"][:400] if policy.get("ok") else None
        policy_text = f"\n\nPolicy ({policy_line[0]}): {policy_line[1]}" if policy_line else ""

        result = execute_tool(ctx, "process_refund",
                              {"order_id": order_id, "amount": amount, "reason": reason[:500]})
        code = result.get("code")

        if code == "PROCESSED":
            r = result["refund"]
            text = (f"Your refund of {_money(r['amount'])} for order ORD-{order_id} ({o['item_name']}) has been processed. "
                    f"Reference: {r['transaction_ref']}. You can track it on the refund page.")
        elif code == "ESCALATED":
            r = result["refund"]
            text = (f"This refund of {_money(r['amount'])} is above ₹5,000, so I can't approve it automatically. "
                    f"I've escalated it to our support team (case #{result['escalation_id']}). A human agent will "
                    "approve or reject it, and you'll see the update on this ticket. No money has been refunded yet.")
        elif code == "DUPLICATE":
            r = result["refund"]
            text = (f"I already have this refund request on file (refund #{r['id']}, status {r['status']}). "
                    "No duplicate refund was created.")
        elif code == "TOOL_FAILURE":
            esc = execute_tool(ctx, "escalate_to_human", {
                "ticket_id": ctx.ticket.id, "priority": "HIGH",
                "summary": f"Refund request for order ORD-{order_id} failed due to a system error; needs manual follow-up."})
            tail = " I've asked a human agent to follow up." if esc.get("ok") else " Please try again shortly."
            text = ("I'm sorry - I couldn't complete the refund request because of a technical problem. "
                    "No refund was issued and nothing was charged or changed." + tail)
            policy_text = ""
        else:  # EXPIRED, ALREADY_REFUNDED, AMOUNT_EXCEEDS, NOT_DELIVERED, NOT_RETURNABLE, INVALID_*
            text = f"I'm sorry, I can't process this refund. {result.get('message', '')} I've noted this on your ticket."
        return AgentReply(text + (policy_text if code != "TOOL_FAILURE" else ""), policy_excerpt=excerpt)

    def _escalate(self, ctx: ToolContext, message: str, history: list[tuple[str, str]]) -> AgentReply:
        recent = " | ".join(c[:120] for s, c in history[-3:] if s == "CUSTOMER")
        summary = f"Customer asked for a human agent. Latest message: {message[:200]}. Recent context: {recent}"[:900]
        res = execute_tool(ctx, "escalate_to_human",
                           {"ticket_id": ctx.ticket.id, "summary": summary, "priority": "MEDIUM"})
        if res.get("ok"):
            return AgentReply(f"I've passed your conversation to our support team (case #{res['escalation_id']}). "
                              "A human agent will reply on this ticket.")
        return AgentReply("I couldn't reach our support team just now. Nothing was changed - please try again shortly.")
