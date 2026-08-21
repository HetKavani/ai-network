"""
Main FastAPI server entrypoint for the Dynamic Agent Registry Service (Port 8003).
Exposes REST endpoints for zero-config agent registration, capability discovery, health status, and deregistration.
"""

import json
import asyncio
import logging
from typing import List
from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from dotenv import load_dotenv

from registry_service.database import init_db, get_db
from registry_service.models import (
    RegisterRequest,
    AgentResponse,
    CapabilityResponse,
    DiscoveryResponse,
    AgentDB
)
from registry_service.service import (
    register_agent_by_url,
    get_all_agents,
    get_agent_by_id,
    discover_agents_by_capability,
    deregister_agent
)
from registry_service.health_checker import start_periodic_health_checker

# Load environment variables (.env file)
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("registry_service.main")

# Initialize FastAPI app
app = FastAPI(
    title="Dynamic A2A Agent Registry Service",
    description="Centralized dynamic registration, capability discovery, and health monitoring for A2A multi-agent networks.",
    version="1.0.0"
)

# Enable CORS for cross-service and browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _to_agent_response(agent: AgentDB) -> AgentResponse:
    """Helper converting AgentDB instance to AgentResponse Pydantic model."""
    try:
        card_dict = json.loads(agent.agent_card)
    except Exception:
        card_dict = {}

    caps = [
        CapabilityResponse(capability=c.capability, description=c.description)
        for c in agent.capabilities
    ]

    return AgentResponse(
        id=agent.id,
        name=agent.name,
        description=agent.description,
        url=agent.url,
        status=agent.status,
        agent_card=card_dict,
        capabilities=caps,
        created_at=agent.created_at,
        updated_at=agent.updated_at,
        last_seen=agent.last_seen
    )


@app.on_event("startup")
async def on_startup():
    """Startup initialization: creates DB schema and starts background health checker."""
    await init_db()
    # Launch background health checker task
    asyncio.create_task(start_periodic_health_checker(interval_seconds=15))
    logger.info("Registry Service startup complete.")


@app.post("/agents/register", response_model=AgentResponse, status_code=status.HTTP_201_CREATED, tags=["Agents"])
async def register_agent(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """
    Registers an A2A agent by URL.
    Fetches /.well-known/agent-card.json from the agent, extracts skills/capabilities, and saves to DB.
    """
    try:
        agent = await register_agent_by_url(req.url, db)
        return _to_agent_response(agent)
    except Exception as exc:
        logger.error(f"Registration failed for URL {req.url}: {exc}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to register agent at '{req.url}': {str(exc)}"
        )


@app.get("/agents", response_model=List[AgentResponse], tags=["Agents"])
async def list_agents(db: AsyncSession = Depends(get_db)):
    """Lists all registered A2A agents and their health status."""
    agents = await get_all_agents(db)
    return [_to_agent_response(a) for a in agents]


@app.get("/agents/{agent_id}", response_model=AgentResponse, tags=["Agents"])
async def get_agent(agent_id: str, db: AsyncSession = Depends(get_db)):
    """Gets details for a specific registered agent by ID."""
    agent = await get_agent_by_id(agent_id, db)
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Agent '{agent_id}' not found.")
    return _to_agent_response(agent)


@app.get("/discover", response_model=DiscoveryResponse, tags=["Discovery"])
async def discover_agent(capability: str = Query(..., description="Capability or skill ID to discover"), db: AsyncSession = Depends(get_db)):
    """
    Discovers healthy agent(s) providing a specific capability.
    Returns agent details and valid base URLs for A2A delegation.
    """
    agents = await discover_agents_by_capability(capability, db)
    responses = [_to_agent_response(a) for a in agents]
    urls = [a.url for a in agents]
    
    return DiscoveryResponse(
        capability=capability,
        agents=responses,
        urls=urls
    )


@app.delete("/agents/{agent_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Agents"])
async def remove_agent(agent_id: str, db: AsyncSession = Depends(get_db)):
    """Deregisters an agent from the network by ID."""
    deleted = await deregister_agent(agent_id, db)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Agent '{agent_id}' not found.")
    return None


@app.get("/health", tags=["Health"])
async def health_check():
    """Simple registry health endpoint."""
    return {"status": "ok", "service": "dynamic-agent-registry", "version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("registry_service.main:app", host="0.0.0.0", port=8003, reload=True)
