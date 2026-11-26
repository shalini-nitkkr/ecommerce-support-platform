"""Idempotent demo data. Run with: python -m app.seed   (skips if users already exist)

Dates are relative to 'today' so the eligible/expired scenarios stay valid whenever you run it."""
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.models import AuditLog, Escalation, InternalNote, Message, Order, Refund, Ticket, User
from app.security.passwords import hash_password


def _d(days_ago: int) -> date:
    return date.today() - timedelta(days=days_ago)


def run_seed(db: Session) -> bool:
    if db.execute(select(User.id).limit(1)).first():
        print("Seed skipped: database already has users.")
        return False
    cust_pw = settings.seed_customer_password or "Customer@123"
    sup_pw = settings.seed_support_password or "Support@123"
    adm_pw = settings.seed_admin_password or "Admin@123"

    def user(name, email, pw, role):
        u = User(name=name, email=email, password_hash=hash_password(pw), role=role)
        db.add(u)
        db.flush()
        return u

    admin = user("Meera Admin", "admin@example.com", adm_pw, "ADMIN")
    agent = user("Sanjay Support", "support@example.com", sup_pw, "SUPPORT_AGENT")
    aarav = user("Aarav Sharma", "aarav@example.com", cust_pw, "CUSTOMER")
    priya = user("Priya Patel", "priya@example.com", cust_pw, "CUSTOMER")
    rohan = user("Rohan Mehta", "rohan@example.com", cust_pw, "CUSTOMER")
    ananya = user("Ananya Iyer", "ananya@example.com", cust_pw, "CUSTOMER")

    def order(cust, item, cat, price, status, delivered_days_ago, details):
        o = Order(customer_id=cust.id, item_name=item, category=cat, item_price=Decimal(price),
                  total_amount=Decimal(price), status=status,
                  delivery_date=_d(delivered_days_ago) if delivered_days_ago is not None else None, details=details)
        db.add(o)
        db.flush()
        return o

    # Aarav: eligible, expired, high-value, already refunded, not delivered
    o_earbuds = order(aarav, "Wireless Earbuds Pro", "ELECTRONICS", "2499", "DELIVERED", 3, "Black, 1 year warranty")
    o_shoes = order(aarav, "Trail Running Shoes", "FASHION", "3299", "DELIVERED", 45, "Size 9, blue")
    o_headphones = order(aarav, "Studio Headphones X2", "ELECTRONICS", "7999", "DELIVERED", 2, "Over-ear, noise cancelling")
    o_bedsheet = order(aarav, "Cotton Bedsheet Set", "HOME", "1899", "DELIVERED", 5, "Queen size, 400 thread count")
    o_mixer = order(aarav, "Mixer Grinder 750W", "HOME", "4200", "SHIPPED", None, "3 jars, stainless steel")
    # Priya
    order(priya, "Smartwatch Active", "ELECTRONICS", "5999", "DELIVERED", 4, "AMOLED, 44mm")
    order(priya, "Mystery Novel Collection", "BOOKS", "799", "DELIVERED", 3, "Set of 4 paperbacks")
    order(priya, "Cotton Kurta", "FASHION", "1499", "DELIVERED", 10, "Size M, mustard")
    # Rohan
    order(rohan, "Gaming Mouse G5", "ELECTRONICS", "1799", "DELIVERED", 6, "RGB, 16000 DPI")
    order(rohan, "Skincare Starter Kit", "BEAUTY", "1250", "DELIVERED", 2, "Sealed")
    o_chair = order(rohan, "Ergonomic Office Chair", "HOME", "9500", "DELIVERED", 8, "Mesh back, adjustable arms")
    # Ananya
    order(ananya, "Yoga Mat Premium", "SPORTS", "1299", "DELIVERED", 12, "6mm, purple")
    o_tablet = order(ananya, "Tablet 10-inch", "ELECTRONICS", "24999", "PROCESSING", None, "128GB, Wi-Fi")

    def ticket(cust, order_, cat, subject, desc, status, priority, msgs):
        t = Ticket(customer_id=cust.id, order_id=order_.id if order_ else None, subject=subject, description=desc,
                   category=cat, status=status, priority=priority)
        db.add(t)
        db.flush()
        for sender, content in msgs:
            db.add(Message(ticket_id=t.id, sender_type=sender, content=content))
        db.flush()
        return t

    t1 = ticket(aarav, o_earbuds, "REFUND", "Earbuds stopped charging", "The right earbud doesn't charge. Can I get a refund?",
                "OPEN", "HIGH", [
                    ("CUSTOMER", "The right earbud doesn't charge. Can I get a refund?"),
                    ("AI_AGENT", "Please provide your order ID so I can check the refund eligibility."),
                ])
    t2 = ticket(aarav, o_bedsheet, "REFUND", "Wrong colour bedsheet", "I received a grey bedsheet instead of white.",
                "RESOLVED", "MEDIUM", [
                    ("CUSTOMER", "I received a grey bedsheet instead of white."),
                    ("AI_AGENT", "Sorry about that! Your refund of ₹1,899 for order ORD-%d has been processed." % o_bedsheet.id),
                    ("CUSTOMER", "Thank you!"),
                ])
    db.add(Refund(order_id=o_bedsheet.id, ticket_id=t2.id, amount=Decimal("1899"), reason="Wrong colour delivered",
                  status="PROCESSED", requested_by=aarav.id, idempotency_key="seed-refund-bedsheet",
                  transaction_ref="SIM-SEED-0001"))
    t3 = ticket(rohan, o_chair, "REFUND", "Chair arm is broken", "The arm rest snapped on day two. I want my money back for order #%d." % o_chair.id,
                "ESCALATED", "HIGH", [
                    ("CUSTOMER", "The arm rest snapped on day two. I want my money back for order #%d." % o_chair.id),
                    ("AI_AGENT", "This refund of ₹9,500 is above ₹5,000, so I can't approve it automatically. "
                                 "I've escalated it to our support team. No money has been refunded yet."),
                ])
    r3 = Refund(order_id=o_chair.id, ticket_id=t3.id, amount=Decimal("9500"), reason="Arm rest broke after two days",
                status="PENDING_REVIEW", requested_by=rohan.id, idempotency_key="seed-refund-chair")
    db.add(r3)
    db.flush()
    db.add(Escalation(ticket_id=t3.id, refund_id=r3.id, priority="HIGH",
                      summary="Customer requests a refund of ₹9,500 for order ORD-%d (Ergonomic Office Chair). Reason: arm rest broke." % o_chair.id,
                      reason="Refund amount ₹9,500 exceeds the ₹5,000 auto-approval limit.",
                      context='[{"from":"CUSTOMER","text":"The arm rest snapped on day two."}]'))
    db.add(InternalNote(ticket_id=t3.id, author_id=agent.id, content="Photos requested from customer earlier; looks like a genuine defect."))
    ticket(priya, None, "DELIVERY", "Delivery partner never called", "My parcel was marked delivered but I never received a call.",
           "OPEN", "MEDIUM", [("CUSTOMER", "My parcel was marked delivered but I never received a call.")])
    ticket(ananya, o_tablet, "ORDER", "Can I change the delivery address?", "Please deliver the tablet to my office instead.",
           "PENDING", "LOW", [
               ("CUSTOMER", "Please deliver the tablet to my office instead."),
               ("SUPPORT_AGENT", "We need a bit more information: please share the full office address and a contact number."),
           ])
    db.add(AuditLog(actor_id=None, action="system.seeded", details={"users": 6}))
    db.commit()
    print("Seed complete: 6 users, 13 orders, 5 tickets, 2 refunds, 1 escalation.")
    return True


if __name__ == "__main__":
    with SessionLocal() as session:
        run_seed(session)
