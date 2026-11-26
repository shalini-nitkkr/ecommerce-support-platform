from sqlalchemy import select

from app.models import AuditLog
from tests.conftest import login, order_id


def test_unauthenticated_requests_blocked(client):
    for path in ("/api/orders", "/api/tickets", "/api/refunds", "/api/auth/me", "/api/escalations", "/api/admin/dashboard"):
        r = client.get(path)
        assert r.status_code == 401, path
        assert r.json()["error"]["code"] == "NOT_AUTHENTICATED"


def test_valid_login_and_me(client):
    h = login(client, "aarav@example.com")
    me = client.get("/api/auth/me", headers=h).json()
    assert me["email"] == "aarav@example.com" and me["role"] == "CUSTOMER"
    assert "password_hash" not in me


def test_invalid_login(client):
    r = client.post("/api/auth/login", json={"email": "aarav@example.com", "password": "wrong"})
    assert r.status_code == 401
    r2 = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "wrong"})
    assert r2.status_code == 401 and r2.json() == r.json()  # no user enumeration


def test_register_creates_customer_only(client):
    r = client.post("/api/auth/register", json={"name": "New User", "email": "newuser@example.com", "password": "Passw0rdX", "role": "ADMIN"})
    assert r.status_code == 201
    assert r.json()["user"]["role"] == "CUSTOMER"
    assert client.post("/api/auth/register", json={"name": "Dup", "email": "newuser@example.com", "password": "Passw0rdX"}).status_code == 409
    assert client.post("/api/auth/register", json={"name": "Weak", "email": "weak@example.com", "password": "short"}).status_code == 422


def test_customer_cannot_access_another_customers_order(client, db, aarav, priya):
    other = order_id(db, "Smartwatch Active")  # Priya's order
    r = client.get(f"/api/orders/{other}", headers=aarav)
    assert r.status_code == 404  # same as a missing order: no information leak
    assert "Smartwatch" not in r.text
    assert client.get(f"/api/orders/{other}", headers=priya).status_code == 200
    assert all(o["customer_id"] != 4 for o in client.get("/api/orders", headers=aarav).json())


def test_customer_cannot_access_another_customers_ticket_or_refund(client, aarav, priya, support):
    # ticket 3 + refund 2 belong to Rohan
    assert client.get("/api/tickets/3", headers=aarav).status_code == 404
    assert client.get("/api/tickets/3/messages", headers=aarav).status_code == 404
    assert client.get("/api/refunds/2", headers=aarav).status_code == 404
    assert client.post("/api/tickets/3/chat", json={"message": "hi"}, headers=aarav).status_code == 404
    assert client.get("/api/tickets/3", headers=support).status_code == 200


def test_customer_cannot_use_staff_or_admin_apis(client, aarav, support):
    for path in ("/api/admin/dashboard", "/api/admin/tickets", "/api/admin/refunds", "/api/admin/customers",
                 "/api/admin/audit-logs", "/api/escalations", "/api/escalations/1"):
        assert client.get(path, headers=aarav).status_code == 403, path
    assert client.patch("/api/escalations/1", json={"decision": "APPROVED"}, headers=aarav).status_code == 403
    assert client.patch("/api/refunds/2/review", json={"decision": "APPROVED"}, headers=aarav).status_code == 403
    assert client.post("/api/tickets/1/notes", json={"content": "x"}, headers=aarav).status_code == 403
    assert client.get("/api/admin/audit-logs", headers=support).status_code == 403  # admin only
    assert client.post("/api/auth/staff-login", json={"email": "aarav@example.com", "password": "Customer@123"}).status_code == 403


def test_internal_notes_never_visible_to_customer(client, db, support):
    rohan = login(client, "rohan@example.com")
    ticket = client.get("/api/tickets/3", headers=rohan).json()
    assert ticket["internal_notes"] == [] and ticket["escalations"] == [] and ticket["customer"] is None
    assert "genuine defect" not in client.get("/api/tickets/3", headers=rohan).text
    staff_view = client.get("/api/tickets/3", headers=support).json()
    assert len(staff_view["internal_notes"]) == 1 and len(staff_view["escalations"]) == 1


def test_token_role_cannot_be_forged(client):
    import jwt
    forged = jwt.encode({"sub": "3", "role": "ADMIN"}, "wrong-secret", algorithm="HS256")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_login_is_audited_without_password(client, db):
    login(client, "aarav@example.com")
    rows = db.execute(select(AuditLog).where(AuditLog.action == "auth.login")).scalars().all()
    assert rows and "Customer@123" not in str(rows[0].details)
