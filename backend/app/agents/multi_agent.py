import os
from dotenv import load_dotenv
from openai import OpenAI
from langgraph.graph import StateGraph, START, END
from typing import TypedDict

load_dotenv()

client = OpenAI(timeout=60.0, max_retries=0)
MODEL = os.getenv("OPENAI_MODEL", "gpt-5-mini")

class AgentState(TypedDict, total=False):
    query: str
    research: str
    risk: str
    decision: str

def ask_agent(role, prompt):
    response = client.responses.create(
        model=MODEL,
        instructions=role,
        input=prompt,
        max_output_tokens=1500
    )
    return response.output_text

def research(state: AgentState):
    return {"research": ask_agent(
        "You are a blockchain research engineer.",
        state["query"]
    )}

def risk(state: AgentState):
    return {"risk": ask_agent(
        "You are a blockchain security and risk analyst.",
        state["research"]
    )}

def supervisor(state: AgentState):
    return {"decision": ask_agent(
        "Summarize findings and risks. Provide recommendations only. Never authorize transactions.",
        state["research"] + "\n" + state["risk"]
    )}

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
