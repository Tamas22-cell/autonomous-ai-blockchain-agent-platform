from fastapi import HTTPException

from backend.app.core.database import SessionLocal
from backend.app.core.redis import redis_client
from backend.app.models.execution import Execution
from backend.app.security.audit import audit_event
from backend.app.security.policy_engine import evaluate_policy

RATE_LIMIT = 60
RATE_WINDOW_SECONDS = 60

# Increment and attach expiry atomically; repair keys without a TTL.
_RATE_LIMIT_SCRIPT = """
local current = redis.call("INCR", KEYS[1])
if redis.call("TTL", KEYS[1]) < 0 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end
return current
"""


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


def _enforce_rate_limit(
    agent_address: str,
    action: str,
) -> None:
    key = f"autonomous-ai-blockchain-agent:v1:rate:{agent_address.lower()}:{action}"

    try:
        current = redis_client.eval(_RATE_LIMIT_SCRIPT, 1, key, RATE_WINDOW_SECONDS)

        if current > RATE_LIMIT:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded",
            )

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Rate limiter unavailable",
        )


def enforce_policy(agent_address: str, action: str):
    _enforce_rate_limit(agent_address, action)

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
