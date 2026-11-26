from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.order import Order
from app.models.refund import Refund
from app.models.user import User
from app.schemas.orders import OrderOut
from app.schemas.refunds import RefundOut
from app.security.deps import get_current_user
from app.services import order_service
from app.utils.errors import AppError

router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.get("", response_model=list[OrderOut])
def list_orders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Customers: their own orders. Staff: all orders."""
    stmt = select(Order).order_by(Order.id.desc())
    if not user.is_staff:
        stmt = stmt.where(Order.customer_id == user.id)
    return [order_service.to_order_out(db, o, include_customer=user.is_staff) for o in db.execute(stmt).scalars()]


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = order_service.get_order_for_user(db, user, order_id)
    if order is None:  # same response for "missing" and "someone else's"
        raise AppError(404, "ORDER_NOT_FOUND", "Order not found.")
    return order_service.to_order_out(db, order, include_customer=user.is_staff)


@router.get("/{order_id}/refunds", response_model=list[RefundOut])
def order_refunds(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = order_service.get_order_for_user(db, user, order_id)
    if order is None:
        raise AppError(404, "ORDER_NOT_FOUND", "Order not found.")
    rows = db.execute(select(Refund).where(Refund.order_id == order.id).order_by(Refund.id.desc())).scalars()
    return [RefundOut.model_validate(r) for r in rows]
