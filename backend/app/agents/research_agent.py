import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

def research_agent(query: str) -> dict:
    client = OpenAI(
        timeout=120.0,
        max_retries=0
    )

    response = client.responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-5-mini"),
        reasoning={"effort": "minimal"},
        max_output_tokens=1500,
        instructions=(
            "You are a blockchain and financial research agent. "
            "Analyze blockchain technology, market risks, "
            "and smart contract security. "
            "Never execute transactions. "
            "Distinguish facts from assumptions."
        ),
        input=query
    )

    return {
        "agent": "Blockchain Research Agent",
        "status": "success",
        "analysis": response.output_text
    }
