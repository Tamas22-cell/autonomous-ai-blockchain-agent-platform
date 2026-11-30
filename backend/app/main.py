from fastapi import Depends
from backend.app.security.authentication import authenticate_agent
from backend.app.security.gateway import enforce_policy

from fastapi import FastAPI

app = FastAPI(
    title="Autonomous AI Blockchain Agent Platform",
    version="1.0.0",
    description="Cloud-native AI and blockchain infrastructure"
)

@app.get("/")
def root():
    return {
        "platform": "Autonomous AI Blockchain",
        "version": "1.0.0",
        "status": "online"
    }

@app.get("/health")
def health():
    return {"status": "healthy"}

from pydantic import BaseModel, Field
from backend.app.agents.research_agent import research_agent

class ResearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=4000)

@app.post("/api/v1/agents/research")
def run_research(
    request: ResearchRequest,
    agent_address: str = Depends(authenticate_agent)
):
    enforce_policy(agent_address, "research")
    return research_agent(request.query)

from backend.app.agents.multi_agent import run_multi_agent

@app.post("/api/v1/agents/multi")
def execute_multi_agent(
    request: ResearchRequest,
    agent_address: str = Depends(authenticate_agent)
):
    enforce_policy(agent_address, "research")
    return run_multi_agent(request.query)


from backend.app.blockchain.engine import network_status

@app.get("/api/v1/blockchain/status")
def blockchain_status():
    return network_status()


from fastapi import HTTPException
from web3 import Web3
from backend.app.blockchain.authorization import get_network_info, get_owner, is_authorized

@app.get("/api/v1/blockchain/authorization/{address}")
def check_agent_authorization(address: str):
    if not Web3.is_address(address):
        raise HTTPException(
            status_code=400,
            detail="Invalid Ethereum address"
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
            detail="Blockchain unavailable"
        )

from pydantic import BaseModel
from backend.app.security.policy_engine import evaluate_policy


class PolicyRequest(BaseModel):
    agent_address: str
    action: str


@app.post("/api/v1/security/evaluate")
def security_evaluate(request: PolicyRequest):
    return evaluate_policy(
        request.agent_address,
        request.action
    )

from backend.app.core.redis import redis_health

@app.get("/health/redis")
def health_redis():
    return redis_health()
