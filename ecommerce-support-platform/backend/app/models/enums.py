"""String enums shared by models, schemas and services."""
from enum import Enum


class Role(str, Enum):
    CUSTOMER = "CUSTOMER"
    SUPPORT_AGENT = "SUPPORT_AGENT"
    ADMIN = "ADMIN"


class OrderStatus(str, Enum):
    PROCESSING = "PROCESSING"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class TicketStatus(str, Enum):
    OPEN = "OPEN"
    PENDING = "PENDING"  # waiting for the customer
    ESCALATED = "ESCALATED"  # waiting for a human decision
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class Priority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"


class TicketCategory(str, Enum):
    ORDER = "ORDER"
    REFUND = "REFUND"
    DELIVERY = "DELIVERY"
    PAYMENT = "PAYMENT"
    PRODUCT = "PRODUCT"
    ACCOUNT = "ACCOUNT"
    OTHER = "OTHER"


class SenderType(str, Enum):
    CUSTOMER = "CUSTOMER"
    AI_AGENT = "AI_AGENT"
    SUPPORT_AGENT = "SUPPORT_AGENT"


class RefundStatus(str, Enum):
    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    PROCESSED = "PROCESSED"


# Refund statuses that "use up" an order's refundable amount.
ACTIVE_REFUND_STATUSES = (
    RefundStatus.PENDING_REVIEW.value,
    RefundStatus.APPROVED.value,
    RefundStatus.PROCESSED.value,
)


class EscalationDecision(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    MORE_INFO_REQUESTED = "MORE_INFO_REQUESTED"


STAFF_ROLE_VALUES = (Role.SUPPORT_AGENT.value, Role.ADMIN.value)
