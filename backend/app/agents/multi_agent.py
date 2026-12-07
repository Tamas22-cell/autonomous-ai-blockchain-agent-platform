import os
from typing import TypedDict

from dotenv import load_dotenv
from langgraph.graph import END, START, StateGraph
from openai import OpenAI

load_dotenv()

client = OpenAI(timeout=60.0, max_retries=0)
MODEL = os.getenv("OPENAI_MODEL", "gpt-5-mini")

CONTRACT_CONTEXT = """Authoritative source facts for this project's AgentAuthorization.sol:
- The constructor sets owner to msg.sender.
- authorizedAgents is a mapping from address to bool; its public getter exposes a value for a supplied address, not a full list.
- authorizeAgent(address) is owner-only, rejects address(0), sets the mapping value to true, and emits AgentAuthorized.
- revokeAgent(address) is owner-only, sets the mapping value to false, and emits AgentRevoked.
- isAuthorized(address) returns the mapping value.
- This contract does not implement ownership transfer/renunciation, multisig, roles, timelock, or on-chain enumeration.
Use these as the implementation facts. Do not invent other functions or claim hypothetical limitations as facts. Label optional hardening ideas as recommendations.
"""


class IncompleteAgentResponse(RuntimeError):
    """The model did not return a complete answer."""


class AgentState(TypedDict, total=False):
    query: str
    research: str
    risk: str
    decision: str


def ask_agent(role: str, prompt: str) -> str:
    instructions = (
        f"{role} Keep the answer focused on the user's question and under "
        "200 words. Finish every sentence and omit repeated background."
    )
    for token_budget in (3000, 6000):
        response = client.responses.create(
            model=MODEL,
            instructions=instructions,
            input=prompt,
            max_output_tokens=token_budget,
        )
        if response.status == "completed" and response.output_text.strip():
            return response.output_text

        if (
            response.status != "incomplete"
            or response.incomplete_details is None
            or response.incomplete_details.reason != "max_output_tokens"
        ):
            break

    raise IncompleteAgentResponse("The model did not return a complete answer")


def research(state: AgentState):
    return {
        "research": ask_agent(
            (
                "You are a blockchain research engineer. Explain only what the "
                "provided source facts support. Separate facts from assumptions "
                "and recommendations. Never authorize transactions."
            ),
            f"{CONTRACT_CONTEXT}\nUser question:\n{state['query']}",
        )
    }


def risk(state: AgentState):
    return {
        "risk": ask_agent(
            (
                "You are a blockchain security and risk analyst. Check the research "
                "against the authoritative contract facts. Do not repeat unsupported "
                "claims. Put hypothetical hardening ideas under recommendations."
            ),
            (
                f"{CONTRACT_CONTEXT}\nUser question:\n{state['query']}"
                f"\nResearch draft:\n{state['research']}"
            ),
        )
    }


def supervisor(state: AgentState):
    return {
        "decision": ask_agent(
            (
                "Synthesize the findings and risks. Correct any claim that is not "
                "supported by the supplied contract facts. Clearly separate "
                "implemented behavior from optional recommendations. Never authorize "
                "transactions."
            ),
            (
                f"{CONTRACT_CONTEXT}\nUser question:\n{state['query']}"
                f"\nResearch findings:\n{state['research']}"
                f"\nRisk review:\n{state['risk']}"
            ),
        )
    }


graph = StateGraph(AgentState)
graph.add_node("research", research)
graph.add_node("risk", risk)
graph.add_node("supervisor", supervisor)

graph.add_edge(START, "research")
graph.add_edge("research", "risk")
graph.add_edge("risk", "supervisor")
graph.add_edge("supervisor", END)

multi_agent_engine = graph.compile()


def run_multi_agent(query: str):
    return multi_agent_engine.invoke({"query": query})
