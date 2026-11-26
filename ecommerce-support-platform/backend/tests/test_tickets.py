from tests.conftest import new_ticket


def test_ticket_creation_and_retrieval(client, aarav, db):
    tid = new_ticket(client, aarav)
    got = client.get(f"/api/tickets/{tid}", headers=aarav).json()
    assert got["status"] == "OPEN" and got["subject"] == "Need help"
    assert [m["sender_type"] for m in got["messages"]] == ["CUSTOMER"]  # description saved as first message
    listing = client.get("/api/tickets", headers=aarav).json()
    assert any(t["id"] == tid for t in listing["items"])


def test_ticket_with_someone_elses_order_is_rejected(client, aarav, db):
    from tests.conftest import order_id
    r = client.post("/api/tickets", json={"category": "ORDER", "subject": "Mine?", "description": "not my order",
                                          "order_id": order_id(db, "Smartwatch Active")}, headers=aarav)
    assert r.status_code == 404 and "Smartwatch" not in r.text


def test_ticket_validation_errors(client, aarav):
    r = client.post("/api/tickets", json={"category": "NOPE", "subject": "x", "description": ""}, headers=aarav)
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_messages_saved_and_conversation_retrievable(client, aarav, support):
    tid = new_ticket(client, aarav)
    assert client.post(f"/api/tickets/{tid}/messages", json={"content": "Any update?"}, headers=aarav).status_code == 201
    r = client.post(f"/api/tickets/{tid}/messages", json={"content": "Looking into it"}, headers=support)
    assert r.status_code == 201 and r.json()["sender_type"] == "SUPPORT_AGENT"
    msgs = client.get(f"/api/tickets/{tid}/messages", headers=aarav).json()
    assert [m["sender_type"] for m in msgs] == ["CUSTOMER", "CUSTOMER", "SUPPORT_AGENT"]


def test_staff_search_filter_pagination(client, support):
    r = client.get("/api/admin/tickets", params={"status": "ESCALATED"}, headers=support).json()
    assert r["total"] == 1 and r["items"][0]["customer_name"] == "Rohan Mehta"
    assert client.get("/api/admin/tickets", params={"q": "rohan"}, headers=support).json()["total"] == 1
    assert client.get("/api/admin/tickets", params={"page_size": 2, "page": 2}, headers=support).json()["items"]
    assert client.get("/api/admin/tickets", params={"priority": "BOGUS"}, headers=support).status_code == 422


def test_staff_can_update_status_and_add_notes(client, support, admin):
    assert client.patch("/api/tickets/1", json={"status": "PENDING", "priority": "URGENT"}, headers=support).json()["priority"] == "URGENT"
    note = client.post("/api/tickets/1/notes", json={"content": "Called customer"}, headers=support)
    assert note.status_code == 201
    assert client.get("/api/admin/dashboard", headers=admin).json()["total_tickets"] == 5


def test_customer_can_only_close_own_ticket(client, aarav):
    assert client.patch("/api/tickets/1", json={"priority": "URGENT"}, headers=aarav).status_code == 403
    assert client.patch("/api/tickets/1", json={"status": "RESOLVED"}, headers=aarav).status_code == 403
    assert client.patch("/api/tickets/1", json={"status": "CLOSED"}, headers=aarav).status_code == 200
