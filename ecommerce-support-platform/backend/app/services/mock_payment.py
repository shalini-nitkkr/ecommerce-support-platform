"""Simulated refund/payment gateway. It NEVER talks to a real payment provider."""
import uuid
from decimal import Decimal


def simulate_refund_payout(amount: Decimal, order_id: int) -> str:
    """Pretends to send money back and returns a fake transaction reference."""
    return f"SIM-{order_id}-{uuid.uuid4().hex[:10].upper()}"
