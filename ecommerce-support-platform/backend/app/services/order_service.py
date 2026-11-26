from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import ACTIVE_REFUND_STATUSES, OrderStatus
from app.models.order import Order
from app.models.refund import Refund
from app.models.user import User
from app.schemas.orders import OrderOut

# Return windows per product category (days after delivery). Mirrors data/refund_policy.md.
RETURN_WINDOW_DAYS: dict[str, int] = {
    "ELECTRONICS": 10,
    "FASHION": 30,
    "HOME": 15,
    "BOOKS": 7,
    "BEAUTY": 7,
    "SPORTS": 15,
    "GROCERY": 0,  # non-returnable
}


def return_window_for(category: str) -> int:
    return RETURN_WINDOW_DAYS.get(category.upper(), 7)


def get_customer_order(db: Session, customer: User, order_id: int) -> Order | None:
    """Ownership is part of the query itself: another customer's order is simply 'not found'."""
    return db.execute(select(Order).where(Order.id == order_id, Order.customer_id == customer.id)).scalar_one_or_none()


def get_order_for_user(db: Session, user: User, order_id: int) -> Order | None:
    if user.is_staff:
        return db.get(Order, order_id)
    return get_customer_order(db, user, order_id)


def active_refund(db: Session, order_id: int) -> Refund | None:
    return db.execute(
        select(Refund).where(Refund.order_id == order_id, Refund.status.in_(ACTIVE_REFUND_STATUSES)).order_by(Refund.id)
    ).scalars().first()


def to_order_out(db: Session, order: Order, include_customer: bool = False, today: date | None = None) -> OrderOut:
    today = today or date.today()
    out = OrderOut.model_validate(order)
    window = return_window_for(order.category)
    out.return_window_days = window
    existing = active_refund(db, order.id)
    out.refund_status = existing.status if existing else None
    if order.delivery_date:
        out.return_window_ends = order.delivery_date + timedelta(days=window)
    out.refundable = bool(
        order.status == OrderStatus.DELIVERED.value
        and order.delivery_date
        and window > 0
        and today <= order.delivery_date + timedelta(days=window)
        and existing is None
    )
    if include_customer and order.customer:
        out.customer_name = order.customer.name
    return out
