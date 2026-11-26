from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    customer_id: int
    status: str
    delivery_date: date | None
    total_amount: float
    item_name: str
    category: str
    item_price: float
    details: str | None
    created_at: datetime
    # computed by order_service
    return_window_days: int = 0
    return_window_ends: date | None = None
    refundable: bool = False
    refund_status: str | None = None
    customer_name: str | None = None  # staff views only
