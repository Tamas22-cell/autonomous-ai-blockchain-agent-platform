from fastapi import Depends, Query
from sqlalchemy import func, select

from backend.app.core.database import SessionLocal
from backend.app.models.audit_event import AuditEvent
from backend.app.security.authentication import authenticate_agent


def read_audit_events(
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _authenticated_address: str = Depends(authenticate_agent),
) -> dict:
    """Read persisted audit records. Never expose this route without authentication."""
    with SessionLocal() as session:
        total = session.scalar(select(func.count()).select_from(AuditEvent)) or 0
        events = session.scalars(
            select(AuditEvent)
            .order_by(AuditEvent.id.desc())
            .offset(offset)
            .limit(limit)
        ).all()

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "events": [
                {
                    "event_id": entry.event_id,
                    "timestamp": entry.timestamp.isoformat(),
                    "action": entry.action,
                    "allowed": entry.allowed,
                    "reason": entry.reason,
                    "entry_hash": entry.entry_hash,
                }
                for entry in events
            ],
        }
