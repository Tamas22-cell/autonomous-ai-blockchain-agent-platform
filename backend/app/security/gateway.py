from fastapi import HTTPException

from backend.app.core.database import SessionLocal
from backend.app.models.execution import Execution
from backend.app.security.audit import audit_event
from backend.app.security.policy_engine import evaluate_policy


def _persist_execution(
    agent_address: str,
    action: str,
    allowed: bool,
    reason: str,
) -> None:
    session = SessionLocal()

    try:
        row = Execution(
            agent_address=agent_address,
            action=action,
            allowed=allowed,
            status="allowed" if allowed else "blocked",
            result=reason,
        )

        session.add(row)
        session.commit()

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


def enforce_policy(agent_address: str, action: str):
    decision = evaluate_policy(agent_address, action)

    allowed = decision.get("allowed") is True
    reason = decision.get("reason", "Access denied")

    audit_event(action, allowed, reason)

    _persist_execution(
        agent_address,
        action,
        allowed,
        reason,
    )

    if not allowed:
        raise HTTPException(
            status_code=403,
            detail=reason,
        )

    return decision
