import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

CONTRACT_CONTEXT = """Authoritative source facts for this project's AgentAuthorization.sol:
- The constructor sets owner to msg.sender.
- authorizedAgents is a mapping from address to bool; its public getter exposes a value for a supplied address, not a full list.
- authorizeAgent(address) is owner-only, rejects address(0), sets the mapping value to true, and emits AgentAuthorized.
- revokeAgent(address) is owner-only, sets the mapping value to false, and emits AgentRevoked.
- isAuthorized(address) returns the mapping value.
- This contract does not implement ownership transfer/renunciation, multisig, roles, timelock, or on-chain enumeration.
Use these as the implementation facts. Do not invent other functions or claim hypothetical limitations as facts. Label optional hardening ideas as recommendations.
"""


def research_agent(query: str) -> dict:
    client = OpenAI(
        timeout=120.0,
        max_retries=0,
    )

    response = client.responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-5-mini"),
        reasoning={"effort": "minimal"},
        max_output_tokens=1500,
        instructions=(
            "You are a blockchain and financial research agent. "
            "Analyze blockchain technology, market risks, and smart contract security. "
            "Never execute transactions. "
            "Use supplied source facts as authoritative. Separate verified facts, "
            "assumptions, and recommendations. Do not invent contract functions, "
            "features, or missing safeguards."
        ),
        input=f"{CONTRACT_CONTEXT}\nUser question:\n{query}",
    )

    return {
        "agent": "Blockchain Research Agent",
        "status": "success",
        "analysis": response.output_text,
    }
