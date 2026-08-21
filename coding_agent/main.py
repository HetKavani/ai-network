"""
Main application entrypoint for the Coding Specialist Agent.
Configures FastAPI web server on port 8002, mounts A2A protocol routes, and exposes Agent Card endpoints.
"""

import os
import asyncio
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from google.protobuf.json_format import MessageToDict
from dotenv import load_dotenv

from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.server.routes import (
    add_a2a_routes_to_fastapi,
    create_agent_card_routes,
    create_jsonrpc_routes,
    create_rest_routes
)

from coding_agent.agent import build_coding_agent_card, CodingAgentExecutor
from src.register import register_with_registry

# Load environment variables (.env file)
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("coding_agent.main")

# Initialize FastAPI app
app = FastAPI(
    title="Coding Specialist Agent",
    description="A2A-protocol-compliant specialist AI agent for software development, code generation, debugging, code review, and algorithm analysis.",
    version="1.0.0"
)

# Enable CORS for local testing and orchestration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Build A2A Protocol objects
agent_card = build_coding_agent_card()
executor = CodingAgentExecutor()
task_store = InMemoryTaskStore()

# DefaultRequestHandler links the AgentCard, Executor, and TaskStore
handler = DefaultRequestHandler(
    agent_card=agent_card,
    agent_executor=executor,
    task_store=task_store
)

# Build A2A routes for Agent Card, JSON-RPC, and REST task execution
card_routes = create_agent_card_routes(agent_card=agent_card, card_url="/.well-known/agent-card.json")
jsonrpc_routes = create_jsonrpc_routes(request_handler=handler, rpc_url="/rpc")
rest_routes = create_rest_routes(request_handler=handler)

# Mount A2A routes onto FastAPI application
add_a2a_routes_to_fastapi(
    app,
    agent_card_routes=card_routes,
    jsonrpc_routes=jsonrpc_routes,
    rest_routes=rest_routes
)


@app.on_event("startup")
async def on_startup():
    """Triggers dynamic self-registration with the Agent Registry on startup."""
    agent_url = os.getenv("AGENT_URL", "http://127.0.0.1:8002")
    asyncio.create_task(register_with_registry(agent_url))


@app.get("/.well-known/agent-card.json", tags=["Agent Card"])
@app.get("/.well-known/agent.json", tags=["Agent Card"])
async def get_agent_card():
    """
    Exposes the A2A Agent Card manifest for the Coding Specialist Agent.
    Standard A2A discovery endpoint for orchestrators.
    """
    card_dict = MessageToDict(agent_card, preserving_proto_field_name=True)
    return JSONResponse(content=card_dict)


@app.get("/health", tags=["Health"])
async def health_check():
    """Simple health check endpoint."""
    return {"status": "ok", "agent": "coding-specialist-agent", "a2a_version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("coding_agent.main:app", host="0.0.0.0", port=8002, reload=True)
