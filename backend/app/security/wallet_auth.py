import hashlib
import secrets

from eth_account import Account
from eth_account.messages import encode_defunct
from fastapi import HTTPException
from sqlalchemy import func, select
from web3 import Web3

from backend.app.core.database import SessionLocal
from backend.app.core.redis import redis_client
from backend.app.models.agent import Agent

AUTH_KEY_PREFIX = "autonomous-ai-blockchain-agent:v1:auth"
NONCE_TTL_SECONDS = 300
SESSION_TTL_SECONDS = 900


def _normalize_address(address: str) -> str:
    if not Web3.is_address(address):
        raise HTTPException(status_code=400, detail="Invalid Ethereum address")
    return Web3.to_checksum_address(address)


def _get_active_agent(address: str) -> Agent:
    normalized = _normalize_address(address)
    session = SessionLocal()

    try:
        agent = session.scalar(
            select(Agent).where(
                func.lower(Agent.address) == normalized.lower()
            )
        )

        if agent is None:
            raise HTTPException(status_code=403, detail="Agent not registered")

        if not agent.active:
            raise HTTPException(status_code=403, detail="Agent disabled")

        return agent
    finally:
        session.close()


def _nonce_key(address: str) -> str:
    return f"{AUTH_KEY_PREFIX}:nonce:{address.lower()}"


def _session_key(token: str) -> str:
    digest = hashlib.sha256(token.encode()).hexdigest()
    return f"{AUTH_KEY_PREFIX}:session:{digest}"


def build_wallet_message(address: str, nonce: str) -> str:
    normalized = _normalize_address(address)
    return (
        "Autonomous AI Blockchain Agent Platform authentication\n"
        f"Address: {normalized}\n"
        f"Nonce: {nonce}"
    )


def issue_wallet_nonce(address: str) -> dict:
    normalized = _normalize_address(address)
    _get_active_agent(normalized)

    nonce = secrets.token_urlsafe(32)

    try:
        redis_client.setex(
            _nonce_key(normalized),
            NONCE_TTL_SECONDS,
            nonce,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Authentication store unavailable",
        ) from exc

    return {
        "address": normalized,
        "message": build_wallet_message(normalized, nonce),
        "expires_in": NONCE_TTL_SECONDS,
    }


def verify_wallet_signature(address: str, signature: str) -> dict:
    normalized = _normalize_address(address)
    _get_active_agent(normalized)

    try:
        nonce = redis_client.getdel(_nonce_key(normalized))
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Authentication store unavailable",
        ) from exc

    if not nonce:
        raise HTTPException(
            status_code=401,
            detail="Nonce missing or expired",
        )

    message = build_wallet_message(normalized, nonce)

    try:
        recovered = Account.recover_message(
            encode_defunct(text=message),
            signature=signature,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=401,
            detail="Invalid wallet signature",
        ) from exc

    if recovered.lower() != normalized.lower():
        raise HTTPException(
            status_code=401,
            detail="Invalid wallet signature",
        )

    token = secrets.token_urlsafe(32)

    try:
        redis_client.setex(
            _session_key(token),
            SESSION_TTL_SECONDS,
            normalized,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Authentication store unavailable",
        ) from exc

    return {
        "authenticated": True,
        "address": normalized,
        "access_token": token,
        "token_type": "bearer",
        "expires_in": SESSION_TTL_SECONDS,
    }


def resolve_wallet_session(token: str) -> str | None:
    try:
        return redis_client.get(_session_key(token))
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Authentication store unavailable",
        ) from exc
