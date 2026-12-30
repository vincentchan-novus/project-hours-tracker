"""Append-only SHA-256 hash-chained audit logging service."""
from __future__ import annotations

import hashlib
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models import AuditLog

GENESIS_HASH = "0" * 64


def _compute_row_hash(prev_hash: str, action: str, entity_type: str, entity_id: str, actor_name: str, summary: str) -> str:
    payload = f"{prev_hash}|{action}|{entity_type}|{entity_id}|{actor_name}|{summary}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def record_audit(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: str,
    summary: str,
    actor_name: str = "System",
) -> AuditLog:
    last = db.execute(select(AuditLog).order_by(desc(AuditLog.id)).limit(1)).scalar_one_or_none()
    prev_hash = last.row_hash if last else GENESIS_HASH
    row_hash = _compute_row_hash(prev_hash, action, entity_type, entity_id, actor_name, summary)
    log = AuditLog(
        actor_name=actor_name,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        summary=summary,
        prev_hash=prev_hash,
        row_hash=row_hash,
    )
    db.add(log)
    db.flush()
    return log


def verify_audit_chain(db: Session) -> dict[str, object]:
    rows = db.execute(select(AuditLog).order_by(AuditLog.id.asc())).scalars().all()
    prev_hash = GENESIS_HASH
    for row in rows:
        expected = _compute_row_hash(
            prev_hash, row.action, row.entity_type, row.entity_id, row.actor_name, row.summary
        )
        if row.prev_hash != prev_hash or row.row_hash != expected:
            return {"valid": False, "checked_rows": len(rows), "broken_at_id": row.id}
        prev_hash = row.row_hash
    return {"valid": True, "checked_rows": len(rows), "head_hash": prev_hash}
