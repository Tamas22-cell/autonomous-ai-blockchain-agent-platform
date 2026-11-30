from sqlalchemy import select
from web3 import Web3

from backend.app.blockchain.authorization import is_authorized
from backend.app.core.database import SessionLocal
from backend.app.models.policy import Policy


def evaluate_policy(agent_address: str, action: str) -> dict:

    def result(allowed: bool, reason: str):
        return {
            "allowed": allowed,
            "action": action,
            "reason": reason,
        }

    if not Web3.is_address(agent_address):
        return result(False, "Invalid agent address")

    session = SessionLocal()

    try:
        policy = session.scalar(
            select(Policy).where(
                Policy.action == action,
                Policy.active.is_(True),
            )
        )
    except Exception:
        return result(False, "Policy database unavailable")
    finally:
        session.close()

    if policy is None:
        return result(False, "Unknown action")

    if not policy.allowed:
        return result(False, policy.reason)

    try:
        if not is_authorized(agent_address):
            return result(False, "Agent not authorized")
    except Exception:
        return result(False, "Blockchain verification failed")

    return result(True, policy.reason)
