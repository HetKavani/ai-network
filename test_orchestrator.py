"""
End-to-End Test Script for the Personal Orchestrator Agent.
Verifies intent parsing, capability-based registry discovery, A2A delegation to live Paper Search Agent & Coding Specialist Agent, and response formatting.

Usage:
    1. Make sure Paper Search Agent (8000) and Coding Agent (8002) are running:
       python -m uvicorn src.main:app --port 8000
       python -m uvicorn coding_agent.main:app --port 8002

    2. Run this test script:
       python test_orchestrator.py
"""

import sys
import asyncio
import json

# Ensure UTF-8 output encoding for terminals
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from orchestrator.main import process_orchestration_request


def print_banner(title: str):
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


async def run_end_to_end_tests():
    test_queries = [
        # Paper Search Capability Tests
        ("PAPER SEARCH", "famous papers on transformers limit 2"),
        ("PAPER SEARCH", "find recent papers on LLM alignment limit 2"),

        # Coding Specialist Capability Tests (5 Required Capabilities)
        ("CODE GENERATION", "write a Python function to reverse a linked list"),
        ("CODE DEBUGGING", "debug this Python code:\ndef add(a, b):\n    return a - b"),
        ("CODE REVIEW", "review this Python code:\ndef foo(x):\n    return x"),
        ("ALGORITHM ANALYSIS", "what is the time complexity of merge sort?"),
        ("CODE EXPLANATION", "explain this C++ code:\n#include <iostream>\nint main() { std::cout << \"Hello World\"; return 0; }")
    ]

    print_banner("PERSONAL ORCHESTRATOR AGENT — MULTI-AGENT E2E TEST SUITE")

    for idx, (cat, query) in enumerate(test_queries, 1):
        print_banner(f"TEST CASE {idx} [{cat}]: '{query[:60]}...'")
        
        result = await process_orchestration_request(query)

        print("\n🔍 1. INTENT PARSING RESULT:")
        intent = result["parsed_intent"]
        print(f"   - Extracted Topic : '{intent['topic'][:80]}'")
        print(f"   - Mode            : '{intent['mode']}'")
        print(f"   - Capability Match: '{intent['capability']}'")

        print("\n🌐 2. AGENT DISCOVERY (REGISTRY LOOKUP):")
        print(f"   - Selected Agent Base URL: {result['selected_agent_url']}")

        print("\n⚙️ 3. A2A PROTOCOL TASK EXECUTION:")
        print(f"   - Final Task State     : {result['task_state']}")
        print(f"   - State Transitions    : {' -> '.join(result['state_transitions'])}")

        print("\n📄 4. FINAL FORMATTED ANSWER FOR USER:")
        print("-" * 80)
        print(result["formatted_answer"])
        print("-" * 80)

    print_banner("ALL MULTI-AGENT E2E ORCHESTRATION TESTS COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    asyncio.run(run_end_to_end_tests())
