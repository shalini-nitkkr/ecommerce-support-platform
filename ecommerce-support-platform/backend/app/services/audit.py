"""Audit trail. Writes to the audit_logs table and emits a structured log line.
Only identifiers and outcomes are recorded - never passwords, tokens or message bodies."""
from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.utils.logging import get_logger

log = get_logger("app.audit")


def log_event(
    db: Session,
    action: str,
    actor_id: int | None = None,
    entity_type: str | None = None,
    entity_id: int | None = None,
    details: dict | None = None,
) -> None:
    """Adds the audit row to the current transaction (caller commits)."""
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details=details))
    log.info("audit", extra={"action": action, "actor_id": actor_id, "entity_type": entity_type, "entity_id": entity_id})
