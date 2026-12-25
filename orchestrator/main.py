"""
Main entrypoint for the Personal Orchestrator Agent.
Provides FastAPI server endpoint (POST /ask) with Vector Memory & Semantic Context support,
intelligent routing (direct conversational reasoning vs. specialist agent delegation), and a CLI interface mode.
"""

import os
import sys
import asyncio
import logging
from typing import Optional, List, Dict, Any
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
from orchestrator.conversational_engine import generate_conversational_response
from orchestrator.vector_memory import global_vector_memory
from orchestrator.context_manager import extract_context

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
    description="A2A Client Orchestrator with Vector Memory, intelligent routing, and multi-turn task delegation.",
    version="1.3.0"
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
    history: Optional[List[Dict[str, Any]]] = Field(
        default=None, 
        description="Previous conversation turns [{'role': 'user'|'assistant', 'content': '...'}]"
    )
    session_id: Optional[str] = Field(default=None, description="Optional conversation session ID")


class AskResponse(BaseModel):
    user_query: str
    parsed_intent: dict
    selected_agent_url: str
    task_state: str
    state_transitions: list
    formatted_answer: str
    raw_artifact: dict
    session_id: Optional[str] = None


async def process_orchestration_request(
    query: str, 
    history: Optional[List[Dict[str, Any]]] = None,
    session_id: Optional[str] = None
) -> dict:
    """
    Intelligent Vector-Memory Orchestration Pipeline:
    1. Ingest history and current user query into Vector Memory.
    2. Extract context and parse natural-language intent with vector memory briefing.
    3. If intent is 'general-chat' (identity, greetings, general Q&A, chit-chat, explanations):
       -> Handle directly with Orchestrator LLM reasoning engine & Vector Memory!
    4. If intent is a specialist task (papers, coding, weather):
       -> Discover healthy specialist agent URL from Registry.
       -> Delegate task via A2A client protocol with vector & multi-turn context.
       -> Format specialist artifact into user answer.
    5. Ingest generated assistant response into Vector Memory for future turns.
    """
    sid = session_id or "default-session"
    history_len = len(history) if history else 0
    logger.info(f"Received Orchestration Query: '{query}' (Context turns: {history_len}, Session: {sid})")

    # Step 1: Ingest into Vector Memory Store
    if history:
        global_vector_memory.ingest_history_if_needed(sid, history)
    global_vector_memory.add_memory(sid, "user", query)

    # Step 2: Parse Intent with Vector Memory Context
    intent: ParsedIntent = await parse_intent(query, conversation_history=history, session_id=sid)
    logger.info(f"Parsed Intent -> Topic: '{intent.topic[:100]}', Mode: '{intent.mode}', Limit: {intent.limit}, Capability: '{intent.capability}'")

    # Step 3: Handle General Conversational Queries Directly
    if intent.capability == "general-chat" or (intent.mode == "chat" and "paper" not in intent.capability and "code" not in intent.capability and "weather" not in intent.capability):
        logger.info("Executing direct Orchestrator conversational reasoning with Vector Memory...")
        formatted_answer = await generate_conversational_response(query, history=history, session_id=sid)
        
        # Save assistant answer to Vector Memory
        global_vector_memory.add_memory(sid, "assistant", formatted_answer)

        return {
            "user_query": query,
            "parsed_intent": intent.model_dump(),
            "selected_agent_url": f"http://127.0.0.1:{os.getenv('ORCHESTRATOR_PORT', '8001')}",
            "task_state": "TASK_STATE_COMPLETED",
            "state_transitions": ["TASK_STATE_WORKING", "TASK_STATE_COMPLETED"],
            "formatted_answer": formatted_answer,
            "raw_artifact": {"type": "conversational", "reply": formatted_answer},
            "session_id": sid
        }

    # Step 4: Specialist Agent Discovery via Registry
    agent_url = get_agent_url_for_capability(intent.capability)
    logger.info(f"Selected Specialist Agent URL: {agent_url} for capability '{intent.capability}'")

    # Step 5: Delegate Task via A2A Client Protocol with Vector Memory Context
    final_state, state_transitions, artifact_data = await delegate_task_to_agent(
        agent_url, 
        intent,
        conversation_history=history,
        session_id=sid
    )
    logger.info(f"Delegation completed with state '{final_state}'. Transitions: {state_transitions}")

    # Step 6: Format Response
    formatted_answer = format_orchestration_response(query, intent, artifact_data)

    # Save specialist answer to Vector Memory
    global_vector_memory.add_memory(sid, "assistant", formatted_answer, metadata={"agent_url": agent_url, "capability": intent.capability})

    return {
        "user_query": query,
        "parsed_intent": intent.model_dump(),
        "selected_agent_url": agent_url,
        "task_state": final_state,
        "state_transitions": state_transitions,
        "formatted_answer": formatted_answer,
        "raw_artifact": artifact_data,
        "session_id": sid
    }


@app.post("/ask", response_model=AskResponse, tags=["Orchestration"])
async def ask_orchestrator(request: AskRequest):
    """
    FastAPI endpoint for receiving user requests with full Vector Memory & multi-turn conversational history.
    """
    if not request.query or len(request.query.strip()) == 0:
        raise HTTPException(status_code=400, detail="Query string cannot be empty.")

    result = await process_orchestration_request(
        query=request.query, 
        history=request.history,
        session_id=request.session_id
    )
    return result


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "agent": "personal-orchestrator-agent", "version": "1.3.0", "memory_engine": "vector_memory"}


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
        uvicorn.run("orchestrator.main:app", host="0.0.0.0", port=int(os.getenv("ORCHESTRATOR_PORT", "8001")), reload=True)
