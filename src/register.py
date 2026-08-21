"""
Reusable client self-registration helper module for A2A specialist agents.
Allows agents to dynamically register themselves with the Registry Service upon startup with exponential backoff retries.
"""

import os
import asyncio
import httpx
import logging

logger = logging.getLogger("a2a.self_registration")


async def register_with_registry(
    agent_url: str,
    registry_url: str = None,
    max_retries: int = 5,
    initial_delay: float = 2.0
) -> bool:
    """
    Self-registers an A2A agent with the dynamic registry service.
    
    Args:
        agent_url: Base URL of the registering agent (e.g. http://paper-search-agent:8000)
        registry_url: Base URL of the registry service (defaults to REGISTRY_URL env or http://127.0.0.1:8003)
        max_retries: Maximum number of registration retry attempts
        initial_delay: Initial retry delay in seconds
        
    Returns:
        bool: True if registration succeeded, False otherwise
    """
    if not registry_url:
        registry_url = os.getenv("REGISTRY_URL", "http://127.0.0.1:8003").rstrip("/")

    endpoint = f"{registry_url}/agents/register"
    payload = {"url": agent_url}

    delay = initial_delay
    for attempt in range(1, max_retries + 1):
        try:
            logger.info(f"Attempting self-registration with Registry ({endpoint}). Attempt {attempt}/{max_retries}...")
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(endpoint, json=payload)
                if response.status_code in [200, 201]:
                    data = response.json()
                    logger.info(f"✅ Successfully self-registered agent '{data.get('name')}' with Registry!")
                    return True
                else:
                    logger.warning(f"Registration returned HTTP {response.status_code}: {response.text}")
        except Exception as exc:
            logger.warning(f"Self-registration attempt {attempt} failed: {exc}")

        if attempt < max_retries:
            logger.info(f"Retrying registration in {delay}s...")
            await asyncio.sleep(delay)
            delay *= 1.5

    logger.error(f"❌ Failed to register agent '{agent_url}' with Registry after {max_retries} attempts.")
    return False
