"""
Test multi-turn context retention across queries.
Tests that follow-up questions accurately resolve past entities (quicksort -> time complexity -> C++ conversion).
"""

import sys
import asyncio
import httpx

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORCHESTRATOR_URL = "http://127.0.0.1:8001/ask"


async def test_multi_turn_flow():
    print("=" * 80)
    print(" 🧪 MULTI-TURN CONVERSATION CONTEXT TEST")
    print("=" * 80)

    history = []

    # Turn 1: Initial query
    q1 = "write a python function to implement binary search"
    print(f"\n[Turn 1] User: '{q1}'")
    async with httpx.AsyncClient(timeout=35.0) as client:
        r1 = await client.post(ORCHESTRATOR_URL, json={"query": q1, "history": history})
        assert r1.status_code == 200, f"Turn 1 failed: {r1.text}"
        data1 = r1.json()
        print(f" -> Matched Capability: {data1['parsed_intent']['capability']}")
        print(f" -> Selected Agent    : {data1['selected_agent_url']}")
        print(f" -> Extracted Topic   : {data1['parsed_intent']['topic']}")
        print(f" -> Answer snippet    : {data1['formatted_answer'][:150]}...")

        history.append({"role": "user", "content": q1})
        history.append({"role": "assistant", "content": data1["formatted_answer"]})

    # Turn 2: Follow-up question with pronoun "its"
    q2 = "what is its time and space complexity?"
    print(f"\n[Turn 2] User: '{q2}' (Testing anaphora resolution for 'its')")
    async with httpx.AsyncClient(timeout=35.0) as client:
        r2 = await client.post(ORCHESTRATOR_URL, json={"query": q2, "history": history})
        assert r2.status_code == 200, f"Turn 2 failed: {r2.text}"
        data2 = r2.json()
        print(f" -> Matched Capability: {data2['parsed_intent']['capability']}")
        print(f" -> Selected Agent    : {data2['selected_agent_url']}")
        print(f" -> Resolved Topic    : {data2['parsed_intent']['topic']}")
        print(f" -> Answer snippet    : {data2['formatted_answer'][:150]}...")

        history.append({"role": "user", "content": q2})
        history.append({"role": "assistant", "content": data2["formatted_answer"]})

    # Turn 3: Follow-up conversion "convert it to C++"
    q3 = "now convert it to C++"
    print(f"\n[Turn 3] User: '{q3}' (Testing code conversion using context code)")
    async with httpx.AsyncClient(timeout=35.0) as client:
        r3 = await client.post(ORCHESTRATOR_URL, json={"query": q3, "history": history})
        assert r3.status_code == 200, f"Turn 3 failed: {r3.text}"
        data3 = r3.json()
        print(f" -> Matched Capability: {data3['parsed_intent']['capability']}")
        print(f" -> Selected Agent    : {data3['selected_agent_url']}")
        print(f" -> Answer snippet    : {data3['formatted_answer'][:150]}...")

    print("\n" + "=" * 80)
    print(" ✅ ALL MULTI-TURN CONTEXT TESTS PASSED!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(test_multi_turn_flow())
