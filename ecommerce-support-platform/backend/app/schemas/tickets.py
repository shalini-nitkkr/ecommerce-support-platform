from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import Priority, TicketCategory, TicketStatus
from app.schemas.auth import UserOut
from app.schemas.orders import OrderOut
from app.utils.sanitize import clean_text


class TicketCreate(BaseModel):
    category: TicketCategory
    subject: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=3, max_length=5000)
    order_id: int | None = Field(default=None, ge=1)

    @field_validator("subject", "description")
    @classmethod
    def _clean(cls, v: str) -> str:
        v = clean_text(v)
        if len(v) < 3:
            raise ValueError("Must be at least 3 characters.")
        return v


class TicketPatch(BaseModel):
    status: TicketStatus | None = None
    priority: Priority | None = None


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def _clean(cls, v: str) -> str:
        v = clean_text(v)
        if not v:
            raise ValueError("Message cannot be empty.")
        return v


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ticket_id: int
    sender_type: str
    content: str
    created_at: datetime


class NoteCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def _clean(cls, v: str) -> str:
        v = clean_text(v)
        if not v:
            raise ValueError("Note cannot be empty.")
        return v


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ticket_id: int
    author_id: int
    author_name: str | None = None
    content: str
    created_at: datetime


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    customer_id: int
    order_id: int | None
    subject: str
    description: str
    category: str
    status: str
    priority: str
    created_at: datetime
    updated_at: datetime
    customer_name: str | None = None  # staff views only
    customer_email: str | None = None  # staff views only


class TicketPage(BaseModel):
    items: list[TicketOut]
    total: int
    page: int
    page_size: int


# Imported late to avoid circular imports between schema modules.
from app.schemas.refunds import RefundOut  # noqa: E402
from app.schemas.escalations import EscalationOut  # noqa: E402


class TicketDetailOut(TicketOut):
    messages: list[MessageOut] = []
    order: OrderOut | None = None
    refunds: list[RefundOut] = []
    escalated: bool = False
    # Staff-only. For customers these are always empty / None.
    customer: UserOut | None = None
    escalations: list[EscalationOut] = []
    internal_notes: list[NoteOut] = []


class ToolTrace(BaseModel):
    tool: str
    ok: bool
    code: str | None = None
    detail: str | None = None


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def _clean(cls, v: str) -> str:
        v = clean_text(v)
        if not v:
            raise ValueError("Message cannot be empty.")
        return v


class ChatOut(BaseModel):
    customer_message: MessageOut
    ai_message: MessageOut
    actions: list[ToolTrace]
    ticket_status: str
    ai_mode: str
    policy_excerpt: str | None = None
