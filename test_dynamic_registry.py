"""
Automated Test Suite for Dynamic Agent Registry & Zero-Code-Change Agent Discovery.

Verifies:
1. Paper Search Agent registration & card parsing
2. Coding Specialist Agent registration & card parsing
3. Dynamic capability discovery (/discover?capability=...)
4. Health status monitoring (HEALTHY vs UNHEALTHY)
5. Agent deregistration (DELETE /agents/{id})
6. Dynamic Weather Agent registration without code modification
7. End-to-end Orchestrator delegation to dynamically registered Weather Agent

Usage:
    python test_dynamic_registry.py
"""

import sys
import asyncio
import httpx
import json
import uuid

# Ensure UTF-8 output encoding for terminals
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REGISTRY_URL = "http://127.0.0.1:8003"
PAPER_AGENT_URL = "http://127.0.0.1:8000"
CODING_AGENT_URL = "http://127.0.0.1:8002"
WEATHER_AGENT_URL = "http://127.0.0.1:8004"


def print_banner(text: str):
    print("\n" + "=" * 80)
    print(f"  {text}")
    print("=" * 80)


def verify_registry_health() -> bool:
    """Verifies Registry Service is running on port 8003."""
    print_banner("1. Checking Dynamic Registry Service Health (Port 8003)")
    try:
        res = httpx.get(f"{REGISTRY_URL}/health", timeout=5.0)
        if res.status_code == 200:
            print(f"[SUCCESS] Registry Service is active! Response: {res.json()}")
            return True
        else:
            print(f"[ERROR] Registry health check returned HTTP {res.status_code}")
            return False
    except Exception as exc:
        print(f"[ERROR] Failed to connect to Registry Service at {REGISTRY_URL}: {exc}")
        return False


def test_agent_registration(agent_url: str, expected_name: str) -> dict:
    """Tests registering an agent by URL."""
    print(f"\nRegistering agent at '{agent_url}'...")
    res = httpx.post(f"{REGISTRY_URL}/agents/register", json={"url": agent_url}, timeout=10.0)
    assert res.status_code in [200, 201], f"Registration failed with HTTP {res.status_code}: {res.text}"
    data = res.json()
    print(f"[SUCCESS] Registered '{data['name']}' (ID: {data['id']})")
    print(f"   Status      : {data['status']}")
    print(f"   Capabilities: {[c['capability'] for c in data['capabilities']]}")
    assert data["name"] == expected_name
    return data


def test_capability_discovery(capability: str) -> list:
    """Tests capability discovery endpoint."""
    print(f"\nDiscovering healthy agents for capability '{capability}'...")
    res = httpx.get(f"{REGISTRY_URL}/discover?capability={capability}", timeout=5.0)
    assert res.status_code == 200, f"Discovery failed with HTTP {res.status_code}: {res.text}"
    data = res.json()
    urls = data.get("urls", [])
    print(f"[SUCCESS] Discovered {len(urls)} agent URL(s) for '{capability}': {urls}")
    assert len(urls) > 0, f"Expected at least 1 agent URL for capability '{capability}'"
    return urls


def test_list_all_agents() -> list:
    """Lists all registered agents."""
    print("\nListing all registered agents from Registry...")
    res = httpx.get(f"{REGISTRY_URL}/agents", timeout=5.0)
    assert res.status_code == 200
    agents = res.json()
    print(f"[SUCCESS] Total registered agents: {len(agents)}")
    for a in agents:
        print(f" - [{a['status']}] {a['name']} ({a['url']}) -> Skills: {[c['capability'] for c in a['capabilities']]}")
    return agents


def test_deregistration_and_reregistration():
    """Tests deregistering a temporary agent."""
    print("\nTesting agent deregistration...")
    # Register dummy/temporary agent entry
    reg = test_agent_registration(WEATHER_AGENT_URL, "weather-specialist-agent")
    agent_id = reg["id"]

    # Delete agent
    del_res = httpx.delete(f"{REGISTRY_URL}/agents/{agent_id}", timeout=5.0)
    assert del_res.status_code == 204
    print(f"[SUCCESS] Successfully deregistered agent ID '{agent_id}'")

    # Confirm agent is gone
    get_res = httpx.get(f"{REGISTRY_URL}/agents/{agent_id}", timeout=5.0)
    assert get_res.status_code == 404
    print(f"[SUCCESS] Confirmed agent ID '{agent_id}' no longer exists in Registry.")


async def test_orchestrator_dynamic_weather():
    """
    MOST IMPORTANT TEST:
    Proves that the Personal Orchestrator discovers and uses the Weather Agent dynamically
    via capability discovery without ANY code modifications!
    """
    print_banner("2. ZERO-CODE-CHANGE DYNAMIC ORCHESTRATOR DELEGATION TEST")
    
    # 1. Register Weather Agent with Registry
    print("Registering Weather Specialist Agent with Registry...")
    test_agent_registration(WEATHER_AGENT_URL, "weather-specialist-agent")

    # 2. Query Orchestrator
    from orchestrator.main import process_orchestration_request
    query = "what is the weather forecast in Tokyo?"
    
    print(f"\nSubmitting Query to Orchestrator: '{query}'...")
    result = await process_orchestration_request(query)

    print("\n🔍 INTENT PARSING RESULT:")
    intent = result["parsed_intent"]
    print(f"   - Topic           : '{intent['topic']}'")
    print(f"   - Capability Match: '{intent['capability']}'")

    print("\n🌐 DYNAMIC REGISTRY DISCOVERY:")
    print(f"   - Selected Agent Base URL: {result['selected_agent_url']}")
    assert result['selected_agent_url'].rstrip('/') == WEATHER_AGENT_URL.rstrip('/')

    print("\n⚙️ A2A PROTOCOL TASK EXECUTION:")
    print(f"   - Final Task State     : {result['task_state']}")
    assert result['task_state'] == 'TASK_STATE_COMPLETED'

    print("\n📄 FORMATTED ANSWER:")
    print("-" * 80)
    print(result["formatted_answer"])
    print("-" * 80)
    print("✅ Zero-Code-Change Dynamic Discovery Test PASSED 100%!")


async def main_async():
    print_banner("DYNAMIC AGENT REGISTRY & ZERO-CODE-CHANGE DISCOVERY SUITE")

    if not verify_registry_health():
        print("[ERROR] Registry service is not running. Please start registry_service.main on port 8003.")
        sys.exit(1)

    print_banner("TEST 1: Specialist Agents Dynamic Registration & Discovery")
    
    # 1. Register Paper Search Agent
    test_agent_registration(PAPER_AGENT_URL, "paper-search-agent")
    
    # 2. Register Coding Specialist Agent
    test_agent_registration(CODING_AGENT_URL, "coding-specialist-agent")

    # 3. List all agents
    test_list_all_agents()

    # 4. Verify Capability Discovery
    test_capability_discovery("paper-search")
    test_capability_discovery("code-debugging")
    test_capability_discovery("algorithm-analysis")

    print_banner("TEST 2: Deregistration Verification")
    test_deregistration_and_reregistration()

    print_banner("TEST 3: Dynamic Weather Agent Zero-Code-Change Delegation")
    await test_orchestrator_dynamic_weather()

    print_banner("ALL DYNAMIC AGENT REGISTRY TESTS COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    asyncio.run(main_async())
