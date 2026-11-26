from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError

from app.ai.openai_agent import LLMUnavailable
from app.models import Escalation, Refund, Ticket
from tests.conftest import chat, new_ticket, order_id


def _boom(*args, **kwargs):
    raise OperationalError("INSERT", {}, Exception("connection lost"))


def test_database_failure_in_refund_tool_never_reports_success(client, db, aarav, monkeypatch):
    monkeypatch.setattr("app.ai.tools.refund_service.request_refund", _boom)
    oid = order_id(db, "Wireless Earbuds Pro")
    out = chat(client, aarav, new_ticket(client, aarav), f"Refund order {oid} please")
    text = out["ai_message"]["content"].lower()
    assert "has been processed" not in text and "no refund was issued" in text
    assert any(a["code"] == "TOOL_FAILURE" and not a["ok"] for a in out["actions"])
    assert db.execute(select(func.count()).select_from(Refund)).scalar_one() == 2  # only the 2 seeded refunds
    assert out["ticket_status"] == "ESCALATED"  # failed safely -> handed to a human


def test_unexpected_tool_exception_is_contained(client, db, aarav, monkeypatch):
    def bug(*a, **k):
        raise RuntimeError("bug")
    monkeypatch.setattr("app.ai.tools.order_service.get_customer_order", bug)
    oid = order_id(db, "Wireless Earbuds Pro")
    out = chat(client, aarav, new_ticket(client, aarav), f"Refund order {oid}")
    assert "processed" not in out["ai_message"]["content"] and "Nothing was changed" in out["ai_message"]["content"]


def test_llm_api_failure_degrades_safely_and_escalates(client, db, aarav, monkeypatch):
    class Broken:
        mode = "openai"
        def respond(self, *a, **k):
            raise LLMUnavailable("APIConnectionError")
    monkeypatch.setattr("app.services.chat_service.agent_module.get_agent", lambda: Broken())
    tid = new_ticket(client, aarav)
    out = chat(client, aarav, tid, "Refund order 1")
    assert "temporarily unavailable" in out["ai_message"]["content"] and "refund has been" not in out["ai_message"]["content"].lower()
    assert db.execute(select(Escalation).where(Escalation.ticket_id == tid)).first() is not None
    # the customer's message is still saved
    assert len(client.get(f"/api/tickets/{tid}/messages", headers=aarav).json()) == 3


def test_database_failure_on_endpoint_returns_503_not_success(client, db, aarav, monkeypatch):
    monkeypatch.setattr("app.services.ticket_service.create_ticket", _boom)
    before = db.execute(select(func.count()).select_from(Ticket)).scalar_one()
    r = client.post("/api/tickets", json={"category": "ORDER", "subject": "Hello", "description": "Hello there"}, headers=aarav)
    assert r.status_code == 503 and r.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert db.execute(select(func.count()).select_from(Ticket)).scalar_one() == before


def test_refund_endpoint_db_failure_is_503(client, db, aarav, monkeypatch):
    monkeypatch.setattr("app.routers.refunds.refund_service.request_refund", _boom)
    oid = order_id(db, "Wireless Earbuds Pro")
    assert client.post("/api/refunds", json={"order_id": oid, "reason": "Broken item"}, headers=aarav).status_code == 503
    assert db.execute(select(func.count()).select_from(Refund).where(Refund.order_id == oid)).scalar_one() == 0


def test_health_endpoint(client):
    assert client.get("/api/health").json() == {"status": "ok"}
