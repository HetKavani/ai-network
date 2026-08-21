"""
Main entrypoint for the Personal Orchestrator Agent.
Provides both a FastAPI server endpoint (POST /ask) and a CLI interface mode.
"""

import sys
import asyncio
import logging
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Ensure UTF-8 output encoding for terminals (Windows cp1252 fix)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from orchestrator.intent_parser import parse_intent, ParsedIntent
from orchestrator.registry import get_agent_url_for_capability
from orchestrator.a2a_client import delegate_task_to_agent
from orchestrator.formatter import format_orchestration_response

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("orchestrator.main")

# FastAPI App
app = FastAPI(
    title="Personal Orchestrator Agent",
    description="A2A Client Orchestrator for natural language intent parsing, agent discovery, and task delegation.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    query: str = Field(..., description="Natural language request or question from user")


class AskResponse(BaseModel):
    user_query: str
    parsed_intent: dict
    selected_agent_url: str
    task_state: str
    state_transitions: list
    formatted_answer: str
    raw_artifact: dict


async def process_orchestration_request(query: str) -> dict:
    """
    Core pipeline:
    1. Parse natural-language intent (topic, mode, limit, capability).
    2. Discover specialist agent URL from registry based on capability.
    3. Delegate task via A2A client protocol (resolve card, send message, stream task).
    4. Format raw JSON artifact response into clean user answer.
    """
    logger.info(f"Received Orchestration Query: '{query}'")

    # Step 1: Parse Intent
    intent: ParsedIntent = await parse_intent(query)
    logger.info(f"Parsed Intent -> Topic: '{intent.topic}', Mode: '{intent.mode}', Limit: {intent.limit}, Capability: '{intent.capability}'")

    # Step 2: Agent Discovery via Registry
    agent_url = get_agent_url_for_capability(intent.capability)
    logger.info(f"Selected Specialist Agent URL: {agent_url}")

    # Step 3: Delegate Task via A2A Client Protocol
    final_state, state_transitions, artifact_data = await delegate_task_to_agent(agent_url, intent)
    logger.info(f"Delegation completed with state '{final_state}'. Transitions: {state_transitions}")

    # Step 4: Format Response
    formatted_answer = format_orchestration_response(query, intent, artifact_data)

    return {
        "user_query": query,
        "parsed_intent": intent.model_dump(),
        "selected_agent_url": agent_url,
        "task_state": final_state,
        "state_transitions": state_transitions,
        "formatted_answer": formatted_answer,
        "raw_artifact": artifact_data
    }


@app.post("/ask", response_model=AskResponse, tags=["Orchestration"])
async def ask_orchestrator(request: AskRequest):
    """
    FastAPI endpoint for receiving user requests.
    """
    if not request.query or len(request.query.strip()) == 0:
        raise HTTPException(status_code=400, detail="Query string cannot be empty.")

    result = await process_orchestration_request(request.query)
    return result


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "agent": "personal-orchestrator-agent", "version": "1.0.0"}


def run_cli():
    """CLI mode execution."""
    if len(sys.argv) < 2:
        print("Usage: python -m orchestrator.main \"your question here\"")
        print("Example: python -m orchestrator.main \"famous papers on transformers\"")
        sys.exit(1)

    query = " ".join(sys.argv[1:])
    print(f"\n[CLI Mode] Processing user query: '{query}'\n")

    result = asyncio.run(process_orchestration_request(query))

    print("\n" + "=" * 80)
    print("  ORCHESTRATION PIPELINE SUMMARY")
    print("=" * 80)
    print(f"User Query         : {result['user_query']}")
    print(f"Parsed Intent      : Topic='{result['parsed_intent']['topic']}', Mode='{result['parsed_intent']['mode']}', Limit={result['parsed_intent']['limit']}")
    print(f"Discovered Agent   : {result['selected_agent_url']}")
    print(f"Task State         : {result['task_state']}")
    print(f"State Transitions  : {' -> '.join(result['state_transitions'])}")
    print("\n" + "=" * 80)
    print("  FORMATTED ANSWER FOR USER")
    print("=" * 80)
    print(result['formatted_answer'])
    print("=" * 80 + "\n")


if __name__ == "__main__":
    if len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
        run_cli()
    else:
        import uvicorn
        uvicorn.run("orchestrator.main:app", host="0.0.0.0", port=8001, reload=True)
