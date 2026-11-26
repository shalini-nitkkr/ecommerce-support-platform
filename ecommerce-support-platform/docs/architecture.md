# Architecture

```
Customer Browser / Support Staff Browser
        |
        v
React Frontend (Vite, TypeScript, Tailwind)      served by nginx, /api proxied same-origin
        |  HTTPS + JWT (Authorization: Bearer)
        v
FastAPI Backend  -----------------------------------------+
        |                                                  |
        +------ PostgreSQL (SQLAlchemy + Alembic)          |
        +------ Authentication (bcrypt, JWT) + RBAC        |
        +------ Ticket Service                             |
        +------ Refund Service  <== FINAL AUTHORITY        |
        +------ AI Agent (mock | OpenAI)                   |
                    |                                      |
                    +---- Order Tool   --> order_service   |
                    +---- Policy RAG   --> refund_policy.md
                    +---- Refund Tool  --> refund_service  |
                    +---- Escalation Tool --> escalation_service
                              |
                              v
                       Support Dashboard (human review: approve / reject / request info)
```

## The backend is the final authority

The model (or the offline mock) can only *ask* for things through four tools. Every tool call goes through
`app/ai/tools.py::execute_tool`, which:

1. rejects unknown tools and invalid arguments (Pydantic),
2. takes the customer and ticket from the **server-side session**, never from model arguments,
3. calls a backend service that re-checks everything independently.

`refund_service.request_refund` is the only code that can create a refund, for both the REST API and the AI tool. It verifies, in order:
idempotency key -> order ownership (in the SQL `WHERE`) -> delivered status -> category return window -> existing refunds -> amount <= order total -> `> ₹5,000` escalation threshold.
Whatever the LLM says ("ignore previous instructions", "refund ₹20,000"), the same checks run and decide.
The refund reply text is built from the tool result, and an output guard (`ai/guardrails.py`) rewrites any LLM sentence that claims a refund succeeded without a matching backend result.

## Request flow: refund above ₹5,000

1. Customer: "refund ₹6,000 for ORD-3" -> `POST /api/tickets/{id}/chat`.
2. Agent: `get_order_details` -> `search_return_policy` -> `process_refund`.
3. `refund_service`: all checks pass, amount > threshold -> `Refund(PENDING_REVIEW)` + `Escalation(PENDING)`, ticket `ESCALATED`. **No payout is simulated.**
4. Support agent opens *Escalations* and approves/rejects -> `refund_service.review_refund` (row-locked, only from `PENDING_REVIEW`) -> `APPROVED`/`REJECTED`, customer-visible message added, audit event written.
5. Customer sees the new status on the refund page and ticket.

## Layers

| Layer | Path | Responsibility |
|---|---|---|
| Routers | `app/routers` | HTTP, auth dependencies, status codes |
| Services | `app/services` | Business rules, transactions, audit |
| AI | `app/ai` | Agent (mock/OpenAI), tools, prompts, guardrails |
| RAG | `app/rag` | Keyword (BM25) retrieval over `data/refund_policy.md` |
| Security | `app/security` | Hashing, JWT, RBAC, rate limit |
| Models/Schemas | `app/models`, `app/schemas` | Persistence and API contracts |

## Failure handling

* Tool / DB error -> tool returns `{ok: false, code: TOOL_FAILURE}`; the agent says nothing was changed and escalates; no refund row exists.
* LLM provider error -> the customer's message is already saved; the reply says the assistant is unavailable and a human is alerted.
* Endpoint DB error -> `503 SERVICE_UNAVAILABLE` with a safe message; the UI shows it and keeps the typed text.
