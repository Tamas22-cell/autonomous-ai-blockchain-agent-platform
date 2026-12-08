import os

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from web3 import Web3

from backend.app.agents.multi_agent import IncompleteAgentResponse, run_multi_agent
from backend.app.agents.research_agent import research_agent
from backend.app.blockchain.authorization import get_network_info, get_owner, is_authorized
from backend.app.blockchain.engine import network_status
from backend.app.core.observability import readiness_status, request_logging_middleware
from backend.app.core.redis import redis_health
from backend.app.security.authentication import authenticate_agent
from backend.app.security.audit_reader import read_audit_events
from backend.app.security.gateway import enforce_policy
from backend.app.security.wallet_auth import issue_wallet_nonce, verify_wallet_signature

app = FastAPI(
    title="Autonomous AI Blockchain Agent Platform",
    version="1.0.0",
    description="Cloud-native AI and blockchain infrastructure",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        os.getenv("FRONTEND_ORIGIN", "https://autonomous-ai-agent-dashboard.onrender.com"),
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Agent-API-Key", "Authorization"],
)

app.middleware("http")(request_logging_middleware)


class ResearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=4000)


class PolicyRequest(BaseModel):
    agent_address: str
    action: str


class WalletVerifyRequest(BaseModel):
    address: str
    signature: str


@app.get("/")
def root():
    return {
        "platform": "Autonomous AI Blockchain",
        "version": "1.0.0",
        "status": "online",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/health/ready")
def health_ready():
    result = readiness_status()
    return JSONResponse(
        content=result,
        status_code=200 if result["status"] == "ready" else 503,
    )


@app.get("/api/v1/system/readiness")
def api_readiness():
    return readiness_status()


@app.get("/health/redis")
def health_redis():
    return redis_health()


@app.get("/api/v1/auth/nonce/{address}")
def wallet_nonce(address: str):
    return issue_wallet_nonce(address)


@app.post("/api/v1/auth/verify")
def wallet_verify(request: WalletVerifyRequest):
    return verify_wallet_signature(
        request.address,
        request.signature,
    )


@app.post("/api/v1/agents/research")
def run_research(
    request: ResearchRequest,
    agent_address: str = Depends(authenticate_agent),
):
    enforce_policy(agent_address, "research")
    return research_agent(request.query)


@app.post("/api/v1/agents/multi")
def execute_multi_agent(
    request: ResearchRequest,
    agent_address: str = Depends(authenticate_agent),
):
    enforce_policy(agent_address, "research")
    try:
        return run_multi_agent(request.query)
    except IncompleteAgentResponse as exc:
        raise HTTPException(
            status_code=502,
            detail="Multi-agent model response was incomplete",
        ) from exc


@app.get("/api/v1/blockchain/status")
def blockchain_status():
    infrastructure = readiness_status()
    try:
        blockchain = network_status()
    except Exception:
        return {
            "network": "Ethereum Sepolia",
            "connected": False,
            "chain_id": 11155111,
            "block_number": None,
            "gas_price_gwei": None,
            "infrastructure": infrastructure,
        }
    return {**blockchain, "infrastructure": infrastructure}


@app.get("/api/v1/blockchain/authorization/{address}")
def check_agent_authorization(address: str):
    if not Web3.is_address(address):
        raise HTTPException(
            status_code=400,
            detail="Invalid Ethereum address",
        )

    try:
        network = get_network_info()
        return {
            **network,
            "address": address,
            "owner": get_owner(),
            "authorized": is_authorized(address),
        }
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Blockchain unavailable",
        )


@app.get("/api/v1/audit/events")
def audit_events(result: dict = Depends(read_audit_events)):
    return result


@app.post("/api/v1/security/evaluate")
def security_evaluate(
    request: PolicyRequest,
    authenticated_address: str = Depends(authenticate_agent),
):
    if request.agent_address.lower() != authenticated_address.lower():
        raise HTTPException(
            status_code=403,
            detail="Agent address mismatch",
        )

    return enforce_policy(
        authenticated_address,
        request.action,
    )
