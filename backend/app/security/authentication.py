import os
import secrets

from dotenv import load_dotenv
from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader
from sqlalchemy import select

from backend.app.core.database import SessionLocal
from backend.app.models.agent import Agent

load_dotenv()

api_key_header = APIKeyHeader(
    name="X-Agent-API-Key",
    auto_error=False,
)

AGENT_ADDRESS = "0x0000000000000000000000000000000000001234"


def authenticate_agent(
    api_key: str = Security(api_key_header),
) -> str:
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

    session = SessionLocal()

    try:
        agent = session.scalar(
            select(Agent).where(
                Agent.address == AGENT_ADDRESS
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
