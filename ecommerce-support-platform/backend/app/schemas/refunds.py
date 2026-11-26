from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.sanitize import clean_text


class RefundCreate(BaseModel):
    order_id: int = Field(ge=1)
    amount: float | None = Field(default=None, gt=0, le=10_000_000)
    reason: str = Field(min_length=3, max_length=500)
    ticket_id: int | None = Field(default=None, ge=1)
    idempotency_key: str | None = Field(default=None, min_length=8, max_length=100, pattern=r"^[A-Za-z0-9_\-:.]+$")

    @field_validator("reason")
    @classmethod
    def _clean(cls, v: str) -> str:
        v = clean_text(v)
        if len(v) < 3:
            raise ValueError("Please describe the reason.")
        return v


class RefundReview(BaseModel):
    decision: str = Field(pattern=r"^(APPROVED|REJECTED)$")
    note: str | None = Field(default=None, max_length=1000)


class RefundOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    order_id: int
    ticket_id: int | None
    amount: float
    reason: str
    status: str
    requested_by: int
    reviewed_by: int | None
    transaction_ref: str | None
    created_at: datetime
    updated_at: datetime
    item_name: str | None = None
    customer_name: str | None = None  # staff views only


class RefundRequestOut(BaseModel):
    ok: bool
    code: str
    message: str
    duplicate: bool = False
    refund: RefundOut | None = None
    escalation_id: int | None = None


class RefundPage(BaseModel):
    items: list[RefundOut]
    total: int
    page: int
    page_size: int
