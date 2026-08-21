"""
Dynamic Agent Registry module for capability-to-agent-URL resolution.
Queries the Dynamic Agent Registry Service (http://127.0.0.1:8003/discover?capability=...) to discover healthy agents.
"""

import os
import httpx
import logging
from typing import Optional

logger = logging.getLogger("orchestrator.registry")

REGISTRY_URL = os.getenv("REGISTRY_URL", "http://127.0.0.1:8003").rstrip("/")


async def get_agent_url_for_capability_async(capability: str) -> str:
    """
    Asynchronously queries the Dynamic Agent Registry to discover a HEALTHY agent URL
    providing the specified capability.
    
    Args:
        capability: Required capability string (e.g. 'paper-search', 'code-debugging', 'weather-information')
        
    Returns:
        Base URL of the discovered specialist agent (e.g. 'http://127.0.0.1:8000')
    """
    discover_endpoint = f"{REGISTRY_URL}/discover?capability={capability}"
    logger.info(f"Querying Dynamic Registry at: {discover_endpoint}")

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(discover_endpoint)
            if response.status_code == 200:
                data = response.json()
                urls = data.get("urls", [])
                if urls:
                    selected_url = urls[0]
                    logger.info(f"Dynamically discovered Agent URL '{selected_url}' for capability '{capability}'")
                    return selected_url
                else:
                    logger.warning(f"No healthy agents found in Registry for capability '{capability}'.")
            else:
                logger.warning(f"Registry returned HTTP {response.status_code} for discovery query.")
    except Exception as exc:
        logger.warning(f"Failed to reach Dynamic Registry at {REGISTRY_URL}: {exc}")

    # Fallback mappings if Registry is unavailable or unreachable
    fallback_map = {
        "paper-search": os.getenv("PAPER_SEARCH_AGENT_URL", "http://127.0.0.1:8000"),
        "citation-lookup": os.getenv("PAPER_SEARCH_AGENT_URL", "http://127.0.0.1:8000"),
        "topic-research": os.getenv("PAPER_SEARCH_AGENT_URL", "http://127.0.0.1:8000"),
        "code-generation": os.getenv("CODING_AGENT_URL", "http://127.0.0.1:8002"),
        "code-debugging": os.getenv("CODING_AGENT_URL", "http://127.0.0.1:8002"),
        "code-review": os.getenv("CODING_AGENT_URL", "http://127.0.0.1:8002"),
        "code-explanation": os.getenv("CODING_AGENT_URL", "http://127.0.0.1:8002"),
        "algorithm-analysis": os.getenv("CODING_AGENT_URL", "http://127.0.0.1:8002"),
        "weather-information": os.getenv("WEATHER_AGENT_URL", "http://127.0.0.1:8004")
    }

    fallback_url = fallback_map.get(capability, os.getenv("PAPER_SEARCH_AGENT_URL", "http://127.0.0.1:8000"))
    logger.info(f"Using fallback Agent URL '{fallback_url}' for capability '{capability}'")
    return fallback_url


def get_agent_url_for_capability(capability: str, registry_path: str = "") -> str:
    """
    Synchronous wrapper for get_agent_url_for_capability_async.
    Maintains backwards compatibility with existing call sites.
    """
    import asyncio
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # In running event loop context, execute via httpx sync request or fallback
            discover_endpoint = f"{REGISTRY_URL}/discover?capability={capability}"
            try:
                response = httpx.get(discover_endpoint, timeout=3.0)
                if response.status_code == 200:
                    urls = response.json().get("urls", [])
                    if urls:
                        return urls[0]
            except Exception:
                pass
            
            fallback_map = {
                "paper-search": os.getenv("PAPER_SEARCH_AGENT_URL", "http://127.0.0.1:8000"),
                "citation-lookup": os.getenv("PAPER_SEARCH_AGENT_URL", "http://127.0.0.1:8000"),
                "topic-research": os.getenv("PAPER_SEARCH_AGENT_URL", "http://127.0.0.1:8000"),
                "code-generation": os.getenv("CODING_AGENT_URL", "http://127.0.0.1:8002"),
                "code-debugging": os.getenv("CODING_AGENT_URL", "http://127.0.0.1:8002"),
                "weather-information": os.getenv("WEATHER_AGENT_URL", "http://127.0.0.1:8004")
            }
            return fallback_map.get(capability, "http://127.0.0.1:8000")

        return loop.run_until_complete(get_agent_url_for_capability_async(capability))
    except Exception:
        return asyncio.run(get_agent_url_for_capability_async(capability))
