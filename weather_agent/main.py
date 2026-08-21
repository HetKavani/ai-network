"""
Main entrypoint for the Weather Specialist Agent (Port 8004).
Configures FastAPI, mounts A2A routes, exposes Agent Card, and self-registers with the Dynamic Registry.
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

from weather_agent.agent import build_weather_agent_card, WeatherAgentExecutor
from src.register import register_with_registry

# Load environment variables (.env file)
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("weather_agent.main")

# Initialize FastAPI app
app = FastAPI(
    title="Weather Specialist Agent",
    description="A2A-protocol-compliant specialist AI agent for weather forecasts and climate reports.",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Build A2A Protocol objects
agent_card = build_weather_agent_card()
executor = WeatherAgentExecutor()
task_store = InMemoryTaskStore()

handler = DefaultRequestHandler(
    agent_card=agent_card,
    agent_executor=executor,
    task_store=task_store
)

card_routes = create_agent_card_routes(agent_card=agent_card, card_url="/.well-known/agent-card.json")
jsonrpc_routes = create_jsonrpc_routes(request_handler=handler, rpc_url="/rpc")
rest_routes = create_rest_routes(request_handler=handler)

add_a2a_routes_to_fastapi(
    app,
    agent_card_routes=card_routes,
    jsonrpc_routes=jsonrpc_routes,
    rest_routes=rest_routes
)


@app.on_event("startup")
async def on_startup():
    """Triggers dynamic self-registration with the Agent Registry on startup."""
    agent_url = os.getenv("AGENT_URL", "http://127.0.0.1:8004")
    asyncio.create_task(register_with_registry(agent_url))


@app.get("/.well-known/agent-card.json", tags=["Agent Card"])
@app.get("/.well-known/agent.json", tags=["Agent Card"])
async def get_agent_card():
    """Exposes the A2A Agent Card manifest for the Weather Specialist Agent."""
    card_dict = MessageToDict(agent_card, preserving_proto_field_name=True)
    return JSONResponse(content=card_dict)


@app.get("/health", tags=["Health"])
async def health_check():
    """Simple health check endpoint."""
    return {"status": "ok", "agent": "weather-specialist-agent", "a2a_version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("weather_agent.main:app", host="0.0.0.0", port=8004, reload=True)
