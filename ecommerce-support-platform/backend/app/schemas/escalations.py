from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import EscalationDecision


class EscalationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ticket_id: int
    refund_id: int | None
    summary: str
    reason: str
    context: str
    priority: str
    assigned_to: int | None
    decision: str
    internal_note: str | None
    created_at: datetime
    updated_at: datetime
    ticket_subject: str | None = None
    customer_name: str | None = None
    refund_amount: float | None = None


class EscalationPatch(BaseModel):
    decision: EscalationDecision
    internal_note: str | None = Field(default=None, max_length=2000)
    message_to_customer: str | None = Field(default=None, max_length=1000)
    assigned_to: int | None = None

    @model_validator(mode="after")
    def _need_message(self):
        if self.decision == EscalationDecision.MORE_INFO_REQUESTED and not (self.message_to_customer or "").strip():
            raise ValueError("Tell the customer what information you need (message_to_customer).")
        return self
