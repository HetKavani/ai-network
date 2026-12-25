"""
Test intelligent routing across all query types:
1. Greeting & self-introduction (General Conversational Reasoning)
2. Research Paper Search
3. Coding Task
4. Weather Task
"""

import os
import sys
import asyncio
import httpx

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PORT = os.getenv("ORCHESTRATOR_PORT", "8001")
ORCHESTRATOR_URL = f"http://127.0.0.1:{PORT}/ask"

TEST_CASES = [
    ("GREETING / INTRODUCTION", "hello i am rudra kankotiya", "general-chat", PORT),
    ("GENERAL KNOWLEDGE", "why is the sky blue?", "general-chat", PORT),
    ("RESEARCH PAPERS", "find research papers on transformers limit 2", "citation-lookup", "8000"),
    ("CODING TASK", "write a python function to check if a number is prime", "code-generation", "8002"),
    ("WEATHER TASK", "what is the weather in London?", "weather-information", "8004"),
]


async def run_tests():
    print("=" * 80)
    print(" 🧪 INTELLIGENT ROUTING & CONVERSATIONAL REASONING TEST")
    print("=" * 80)

    async with httpx.AsyncClient(timeout=35.0) as client:
        for idx, (label, query, expected_cap_prefix, expected_port) in enumerate(TEST_CASES, 1):
            print(f"\n[Test {idx} - {label}] Query: '{query}'")
            res = await client.post(ORCHESTRATOR_URL, json={"query": query})
            assert res.status_code == 200, f"HTTP Error {res.status_code}: {res.text}"
            data = res.json()

            cap = data["parsed_intent"]["capability"]
            url = data["selected_agent_url"]
            ans = data["formatted_answer"]

            print(f" -> Capability    : {cap}")
            print(f" -> Discovered URL: {url}")
            print(f" -> Answer Snippet: {ans[:160]}...")

            assert expected_port in url, f"Expected port {expected_port} in {url}"
            print(f" ✅ PASS: Routed correctly!")

    print("\n" + "=" * 80)
    print(" 🎉 ALL ROUTING & CONVERSATIONAL REASONING TESTS PASSED!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(run_tests())
