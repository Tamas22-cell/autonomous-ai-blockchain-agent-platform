import os
import secrets

from dotenv import load_dotenv
from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select

from backend.app.core.database import SessionLocal
from backend.app.models.agent import Agent
from backend.app.security.wallet_auth import resolve_wallet_session

load_dotenv()

api_key_header = APIKeyHeader(
    name="X-Agent-API-Key",
    auto_error=False,
)

bearer_scheme = HTTPBearer(auto_error=False)

AGENT_ADDRESS = "0x0000000000000000000000000000000000001234"


def _get_active_agent(address: str) -> str:
    session = SessionLocal()

    try:
        agent = session.scalar(
            select(Agent).where(
                func.lower(Agent.address) == address.lower()
            )
        )

        if agent is None:
            raise HTTPException(
                status_code=403,
                detail="Agent not registered",
            )

        if not agent.active:
            raise HTTPException(
                status_code=403,
                detail="Agent disabled",
            )

        return agent.address

    finally:
        session.close()


def authenticate_agent(
    api_key: str | None = Security(api_key_header),
    bearer: HTTPAuthorizationCredentials | None = Security(bearer_scheme),
) -> str:
    if bearer is not None:
        if bearer.scheme.lower() != "bearer":
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication scheme",
            )

        address = resolve_wallet_session(bearer.credentials)

        if not address:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired session",
            )

        return _get_active_agent(address)

    expected_key = os.getenv("AGENT_API_KEY")

    if not expected_key:
        raise HTTPException(
            status_code=503,
            detail="Authentication unavailable",
        )

    if not api_key or not secrets.compare_digest(
        api_key.encode(),
        expected_key.encode(),
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid agent credentials",
        )

    return _get_active_agent(AGENT_ADDRESS)
