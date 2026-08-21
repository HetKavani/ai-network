"""
Background health checker service for the Dynamic Agent Registry.
Periodically verifies registered agent endpoints and updates health status (HEALTHY / UNHEALTHY).
"""

import asyncio
import httpx
import logging
from datetime import datetime
from sqlalchemy.future import select
from registry_service.database import AsyncSessionLocal
from registry_service.models import AgentDB

logger = logging.getLogger("registry_service.health_checker")


async def verify_agent_health(agent: AgentDB) -> bool:
    """Pings an individual agent's Agent Card endpoint to verify health."""
    clean_url = agent.url.rstrip("/")
    card_endpoint = f"{clean_url}/.well-known/agent-card.json"
    try:
        async with httpx.AsyncClient(timeout=4.0, follow_redirects=True) as client:
            response = await client.get(card_endpoint)
            return response.status_code == 200
    except Exception:
        return False


async def run_health_check_cycle():
    """Performs one complete health check sweep across all registered agents."""
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(AgentDB))
            agents = result.scalars().all()

            for agent in agents:
                is_healthy = await verify_agent_health(agent)
                new_status = "HEALTHY" if is_healthy else "UNHEALTHY"
                
                if agent.status != new_status:
                    logger.info(f"Health state change for '{agent.name}' ({agent.url}): {agent.status} -> {new_status}")
                    agent.status = new_status

                if is_healthy:
                    agent.last_seen = datetime.utcnow()

            await db.commit()
        except Exception as exc:
            logger.error(f"Health check cycle error: {exc}")


async def start_periodic_health_checker(interval_seconds: int = 15):
    """Async background loop running health checks periodically."""
    logger.info(f"Starting periodic health checker (Interval: {interval_seconds}s)...")
    while True:
        try:
            await run_health_check_cycle()
        except Exception as err:
            logger.error(f"Error in periodic health checker loop: {err}")
        await asyncio.sleep(interval_seconds)
