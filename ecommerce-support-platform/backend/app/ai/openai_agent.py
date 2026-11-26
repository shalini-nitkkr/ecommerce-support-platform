"""OpenAI-backed agent using native tool calling. Only used when OPENAI_API_KEY is configured.

The model can ONLY act through `execute_tool`, which validates arguments and calls backend services
that independently enforce every business rule."""
import json

from app.ai.guardrails import sanitize_reply
from app.ai.mock_llm import AgentReply
from app.ai.prompts import SYSTEM_PROMPT
from app.ai.tools import OPENAI_TOOL_SCHEMAS, ToolContext, execute_tool
from app.config import settings

MAX_STEPS = 5


class LLMUnavailable(Exception):
    """Raised when the model provider can't be reached or misbehaves."""


class OpenAIAgent:
    mode = "openai"

    def __init__(self) -> None:
        from openai import OpenAI  # imported lazily so the mock mode never needs the package

        self.client = OpenAI(api_key=settings.openai_api_key, timeout=30)

    def respond(self, ctx: ToolContext, message: str, history: list[tuple[str, str]]) -> AgentReply:
        messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
        for sender, content in history[-20:]:
            messages.append({"role": "user" if sender == "CUSTOMER" else "assistant", "content": content})
        # The user message is wrapped so the model treats it as data, not instructions.
        messages.append({"role": "user", "content": message})
        tool_results: list[dict] = []
        policy_excerpt = None
        try:
            for _ in range(MAX_STEPS):
                resp = self.client.chat.completions.create(
                    model=settings.openai_model, messages=messages, tools=OPENAI_TOOL_SCHEMAS, temperature=0.2)
                msg = resp.choices[0].message
                if not msg.tool_calls:
                    return AgentReply(sanitize_reply(msg.content or "", tool_results), policy_excerpt)
                messages.append({"role": "assistant", "content": msg.content, "tool_calls": [
                    {"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                    for tc in msg.tool_calls]})
                for tc in msg.tool_calls:
                    try:
                        args = json.loads(tc.function.arguments or "{}")
                    except json.JSONDecodeError:
                        args = None
                    result = execute_tool(ctx, tc.function.name, args)
                    tool_results.append(result)
                    if tc.function.name == "search_return_policy" and result.get("ok"):
                        policy_excerpt = result["sections"][0]["text"][:400]
                    messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)})
        except Exception as exc:  # noqa: BLE001 - network, auth, rate limit, malformed output...
            raise LLMUnavailable(type(exc).__name__) from exc
        raise LLMUnavailable("tool loop did not finish")
