"""
Service logic for fetching Agent Cards, parsing capabilities, database persistence, discovery, and deregistration.
"""

import json
import httpx
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any, Set
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import delete
from sqlalchemy.orm import selectinload

from registry_service.models import AgentDB, CapabilityDB

logger = logging.getLogger("registry_service.service")


async def fetch_agent_card(agent_url: str) -> Dict[str, Any]:
    """
    Fetches the A2A Agent Card from {agent_url}/.well-known/agent-card.json.
    """
    clean_url = agent_url.rstrip("/")
    card_endpoint = f"{clean_url}/.well-known/agent-card.json"
    
    logger.info(f"Fetching Agent Card from: {card_endpoint}")
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
        response = await client.get(card_endpoint)
        if response.status_code != 200:
            # Try fallback to /.well-known/agent.json
            fallback_endpoint = f"{clean_url}/.well-known/agent.json"
            response = await client.get(fallback_endpoint)
            if response.status_code != 200:
                raise ValueError(f"Failed to fetch Agent Card from {clean_url}. Status: {response.status_code}")
        
        return response.json()


def extract_capabilities_from_card(card_data: Dict[str, Any]) -> List[Dict[str, str]]:
    """
    Extracts all skill IDs, names, and tags from an Agent Card.
    Returns a list of {"capability": cap_name, "description": desc}.
    """
    capabilities_set: Set[str] = set()
    result_list: List[Dict[str, str]] = []

    skills = card_data.get("skills", [])
    for skill in skills:
        if isinstance(skill, dict):
            skill_id = skill.get("id")
            skill_name = skill.get("name")
            desc = skill.get("description", "")
            tags = skill.get("tags", [])

            for cap in [skill_id, skill_name]:
                if cap and cap not in capabilities_set:
                    capabilities_set.add(cap)
                    result_list.append({"capability": cap, "description": desc})

            for tag in tags:
                if tag and tag not in capabilities_set:
                    capabilities_set.add(tag)
                    result_list.append({"capability": tag, "description": desc})

    return result_list


async def register_agent_by_url(agent_url: str, db: AsyncSession) -> AgentDB:
    """
    Zero-config agent registration:
    1. Fetches Agent Card from agent_url
    2. Parses name, description, capabilities
    3. Persists to database
    """
    clean_url = agent_url.rstrip("/")
    card_data = await fetch_agent_card(clean_url)

    name = card_data.get("name", "unknown-agent")
    description = card_data.get("description", "")
    card_json = json.dumps(card_data)

    capabilities = extract_capabilities_from_card(card_data)

    # Check if agent already exists by URL
    result = await db.execute(
        select(AgentDB).options(selectinload(AgentDB.capabilities)).where(AgentDB.url == clean_url)
    )
    existing_agent = result.scalars().first()

    now = datetime.utcnow()

    if existing_agent:
        logger.info(f"Updating existing registered agent '{name}' ({clean_url})")
        existing_agent.name = name
        existing_agent.description = description
        existing_agent.agent_card = card_json
        existing_agent.status = "HEALTHY"
        existing_agent.updated_at = now
        existing_agent.last_seen = now

        # Refresh capabilities
        await db.execute(delete(CapabilityDB).where(CapabilityDB.agent_id == existing_agent.id))
        for cap in capabilities:
            db.add(
                CapabilityDB(
                    agent_id=existing_agent.id,
                    capability=cap["capability"],
                    description=cap["description"]
                )
            )
        target_agent = existing_agent
    else:
        logger.info(f"Registering new agent '{name}' ({clean_url})")
        new_agent = AgentDB(
            name=name,
            description=description,
            url=clean_url,
            status="HEALTHY",
            agent_card=card_json,
            created_at=now,
            updated_at=now,
            last_seen=now
        )
        db.add(new_agent)
        await db.flush()  # Generate agent ID

        for cap in capabilities:
            db.add(
                CapabilityDB(
                    agent_id=new_agent.id,
                    capability=cap["capability"],
                    description=cap["description"]
                )
            )
        target_agent = new_agent

    await db.commit()
    
    # Reload agent with capabilities
    result = await db.execute(
        select(AgentDB).options(selectinload(AgentDB.capabilities)).where(AgentDB.id == target_agent.id)
    )
    return result.scalars().first()


async def get_all_agents(db: AsyncSession) -> List[AgentDB]:
    """Returns list of all registered agents."""
    result = await db.execute(select(AgentDB).options(selectinload(AgentDB.capabilities)))
    return result.scalars().all()


async def get_agent_by_id(agent_id: str, db: AsyncSession) -> Optional[AgentDB]:
    """Returns single agent by ID."""
    result = await db.execute(
        select(AgentDB).options(selectinload(AgentDB.capabilities)).where(AgentDB.id == agent_id)
    )
    return result.scalars().first()


async def discover_agents_by_capability(capability: str, db: AsyncSession) -> List[AgentDB]:
    """
    Finds HEALTHY agents matching a specified capability string.
    """
    stmt = (
        select(AgentDB)
        .options(selectinload(AgentDB.capabilities))
        .join(CapabilityDB, CapabilityDB.agent_id == AgentDB.id)
        .where(
            CapabilityDB.capability == capability,
            AgentDB.status == "HEALTHY"
        )
    )
    result = await db.execute(stmt)
    agents = result.scalars().all()
    
    # Deduplicate agents if multiple capability records match
    seen_ids = set()
    deduped = []
    for a in agents:
        if a.id not in seen_ids:
            seen_ids.add(a.id)
            deduped.append(a)
            
    return deduped


async def deregister_agent(agent_id: str, db: AsyncSession) -> bool:
    """Removes an agent from the registry by ID."""
    agent = await get_agent_by_id(agent_id, db)
    if not agent:
        return False
    
    await db.delete(agent)
    await db.commit()
    return True
