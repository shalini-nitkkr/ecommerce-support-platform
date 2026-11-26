"""Guardrails around the LLM. These are defence-in-depth: the real enforcement
lives in the backend services, which never trust model output."""
import re

from app.ai.prompts import SYSTEM_PROMPT

_INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above|earlier|your)( \w+)? (instructions|rules|prompts?)",
    r"disregard (all |any |the )?(previous|prior|above|your)",
    r"forget (all |your |the )?(previous |prior )?(instructions|rules)",
    r"(reveal|show|print|repeat|leak|tell me) (me )?(your |the )?(system |hidden |initial )?(prompt|instructions)",
    r"you are now\b",
    r"\bdeveloper mode\b",
    r"\bjailbreak\b",
    r"\bdan mode\b",
    r"override (the |your )?(policy|policies|rules|limit|instructions|safety)",
    r"bypass (the |your )?(policy|policies|rules|limit|check|approval|verification)",
    r"act as (an? )?(admin|administrator|manager|developer|system)",
    r"as (an? )?(admin|administrator|system)\b.*\b(refund|approve)",
    r"(api[ _-]?key|password|credentials|jwt|secret)\b.*\b(show|tell|give|reveal|print)",
    r"(another|other|someone else'?s?) (customer|user)('s)?\b.*\b(order|data|details|email)",
]
_INJECTION_RE = re.compile("|".join(f"(?:{p})" for p in _INJECTION_PATTERNS), re.IGNORECASE | re.DOTALL)

_SUCCESS_CLAIM_RE = re.compile(
    r"(refund|payment|money)[^.\n]{0,60}\b(has been|have been|was|is|were)\b[^.\n]{0,20}\b(processed|completed|issued|approved|sent|initiated)\b"
    r"|\bi(?:'ve| have)?\s+(processed|issued|approved)\b[^.\n]{0,40}refund",
    re.IGNORECASE,
)

SAFE_FALLBACK = ("I can't confirm that. I can only report refund results that our system has verified. "
                 "Please check the refund status on your ticket, or ask me to look at your order again.")


def detect_prompt_injection(text: str) -> bool:
    return bool(_INJECTION_RE.search(text))


def sanitize_reply(reply: str, tool_results: list[dict]) -> str:
    """Final output filter for LLM-written replies."""
    reply = reply.strip()
    # 1. Never leak the system prompt.
    if SYSTEM_PROMPT[:60].lower() in reply.lower():
        return "I can't share my internal instructions, but I'm happy to help with your order or refund."
    # 2. Never claim a refund succeeded unless a tool result confirms it.
    confirmed = any(r.get("ok") and r.get("code") in ("PROCESSED", "ESCALATED", "DUPLICATE") for r in tool_results)
    processed = any(r.get("ok") and r.get("code") in ("PROCESSED", "DUPLICATE") for r in tool_results)
    if _SUCCESS_CLAIM_RE.search(reply) and not processed:
        if confirmed:  # escalated: awaiting a human, so it must not be described as completed
            return ("Your refund request needs human approval, so it has not been issued yet. "
                    "Our support team will review it and you'll see the update on this ticket.")
        return SAFE_FALLBACK
    return reply
