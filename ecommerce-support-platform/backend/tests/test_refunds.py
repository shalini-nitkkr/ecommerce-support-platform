from datetime import date, timedelta

from sqlalchemy import func, select

from app.models import AuditLog, Order, Refund
from app.services import refund_service
from tests.conftest import order_id


def count(db, oid):
    return db.execute(select(func.count()).select_from(Refund).where(Refund.order_id == oid)).scalar_one()


def test_eligible_refund_via_api(client, db, aarav):
    oid = order_id(db, "Wireless Earbuds Pro")
    r = client.post("/api/refunds", json={"order_id": oid, "reason": "Stopped charging"}, headers=aarav)
    assert r.status_code == 201 and r.json()["refund"]["status"] == "PROCESSED"
    assert count(db, oid) == 1


def test_expired_refund_rejected_with_clear_reason(client, db, aarav):
    oid = order_id(db, "Trail Running Shoes")
    r = client.post("/api/refunds", json={"order_id": oid, "reason": "Too small"}, headers=aarav)
    assert r.status_code == 422 and r.json()["error"]["code"] == "EXPIRED"
    assert "30 days" in r.json()["error"]["message"] and count(db, oid) == 0


def test_expiry_boundary_is_inclusive(db):
    from app.models import User
    cust = db.execute(select(User).where(User.email == "aarav@example.com")).scalar_one()
    oid = order_id(db, "Wireless Earbuds Pro")  # delivered 3 days ago, 10-day window
    res = refund_service.request_refund(db, customer=cust, order_id=oid, amount=None, reason="x y z",
                                        ticket_id=None, idempotency_key="k-boundary-1", today=date.today() + timedelta(days=7))
    assert res.code == "PROCESSED"  # day 10 still OK


def test_one_day_after_deadline_is_expired(db):
    from app.models import User
    cust = db.execute(select(User).where(User.email == "aarav@example.com")).scalar_one()
    oid = order_id(db, "Wireless Earbuds Pro")
    res = refund_service.request_refund(db, customer=cust, order_id=oid, amount=None, reason="x y z",
                                        ticket_id=None, idempotency_key="k-boundary-2", today=date.today() + timedelta(days=8))
    assert res.code == "EXPIRED" and not res.ok


def test_refund_above_5000_creates_escalation_and_does_not_process(client, db, aarav):
    oid = order_id(db, "Studio Headphones X2")
    r = client.post("/api/refunds", json={"order_id": oid, "amount": 6000, "reason": "Left ear is silent"}, headers=aarav)
    assert r.status_code == 202 and r.json()["code"] == "ESCALATED" and r.json()["escalation_id"]
    refund = db.execute(select(Refund).where(Refund.order_id == oid)).scalar_one()
    assert refund.status == "PENDING_REVIEW" and refund.transaction_ref is None


def test_exactly_5000_is_not_escalated(client, db, aarav):
    oid = order_id(db, "Studio Headphones X2")
    r = client.post("/api/refunds", json={"order_id": oid, "amount": 5000, "reason": "Partial refund ok"}, headers=aarav)
    assert r.status_code == 201 and r.json()["refund"]["status"] == "PROCESSED"


def test_duplicate_submission_same_key_creates_one_refund(client, db, aarav):
    oid = order_id(db, "Wireless Earbuds Pro")
    body = {"order_id": oid, "reason": "Stopped charging"}
    h = {**aarav, "Idempotency-Key": "demo-key-12345"}
    first = client.post("/api/refunds", json=body, headers=h)
    second = client.post("/api/refunds", json=body, headers=h)
    assert first.status_code == 201 and second.status_code == 200
    assert second.json()["duplicate"] is True and second.json()["refund"]["id"] == first.json()["refund"]["id"]
    assert count(db, oid) == 1


def test_duplicate_submission_without_key_and_with_new_key_still_one_refund(client, db, aarav):
    oid = order_id(db, "Wireless Earbuds Pro")
    body = {"order_id": oid, "reason": "Stopped charging"}
    assert client.post("/api/refunds", json=body, headers=aarav).status_code == 201
    assert client.post("/api/refunds", json=body, headers=aarav).status_code == 200  # server-derived key
    other = client.post("/api/refunds", json={**body, "idempotency_key": "brand-new-key-1"}, headers=aarav)
    assert other.status_code == 409 and other.json()["error"]["code"] == "ALREADY_REFUNDED"
    assert count(db, oid) == 1


def test_already_refunded_order_cannot_be_refunded_again(client, db, aarav):
    oid = order_id(db, "Cotton Bedsheet Set")
    r = client.post("/api/refunds", json={"order_id": oid, "reason": "Changed my mind"}, headers=aarav)
    assert r.status_code == 409 and r.json()["error"]["code"] == "ALREADY_REFUNDED" and count(db, oid) == 1


def test_invalid_and_unauthorized_orders(client, db, aarav):
    r = client.post("/api/refunds", json={"order_id": 99999, "reason": "Nope nope"}, headers=aarav)
    assert r.status_code == 404 and r.json()["error"]["code"] == "INVALID_ORDER"
    foreign = order_id(db, "Smartwatch Active")
    r2 = client.post("/api/refunds", json={"order_id": foreign, "reason": "Not mine"}, headers=aarav)
    assert r2.status_code == 404 and r2.json()["error"]["message"] == r.json()["error"]["message"]
    assert count(db, foreign) == 0


def test_amount_validation_and_not_delivered(client, db, aarav):
    oid = order_id(db, "Wireless Earbuds Pro")
    assert client.post("/api/refunds", json={"order_id": oid, "amount": 99999, "reason": "More!"}, headers=aarav).json()["error"]["code"] == "AMOUNT_EXCEEDS"
    assert client.post("/api/refunds", json={"order_id": oid, "amount": -5, "reason": "Negative"}, headers=aarav).status_code == 422
    shipped = order_id(db, "Mixer Grinder 750W")
    assert client.post("/api/refunds", json={"order_id": shipped, "reason": "Not here yet"}, headers=aarav).json()["error"]["code"] == "NOT_DELIVERED"


def test_non_returnable_category(client, db, aarav):
    o = Order(customer_id=3, item_name="Basmati Rice 5kg", category="GROCERY", item_price=500, total_amount=500,
              status="DELIVERED", delivery_date=date.today())
    db.add(o); db.commit()
    assert client.post("/api/refunds", json={"order_id": o.id, "reason": "Changed mind"}, headers=aarav).json()["error"]["code"] == "NOT_RETURNABLE"


def test_staff_cannot_request_refund_as_customer_and_audit_trail(client, support, admin, db, aarav):
    assert client.post("/api/refunds", json={"order_id": 1, "reason": "staff test"}, headers=support).status_code == 403
    oid = order_id(db, "Studio Headphones X2")
    client.post("/api/refunds", json={"order_id": oid, "amount": 6000, "reason": "Left ear is silent"}, headers=aarav)
    client.patch("/api/refunds/3/review", json={"decision": "APPROVED"}, headers=support)
    actions = {a["action"] for a in client.get("/api/admin/audit-logs", headers=admin).json()}
    assert {"refund.requested", "refund.escalated", "escalation.created", "refund.approved"} <= actions
