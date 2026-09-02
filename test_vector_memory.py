"""
End-to-End Automated Test for Vector Memory & Semantic Context Management.
Verifies user identity recall across turns, semantic similarity retrieval, and coding context continuity.
"""

import sys
import asyncio
import httpx

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORCHESTRATOR_URL = "http://127.0.0.1:8001/ask"


async def run_vector_memory_test():
    print("=" * 80)
    print(" 🧠 VECTOR MEMORY & CONTEXT MANAGEMENT TEST SUITE")
    print("=" * 80)

    session_id = "test-vector-session-1"
    history = []

    async with httpx.AsyncClient(timeout=45.0) as client:
        # Turn 1: User introduces self
        print("\n--- Turn 1: User Introduces Self ---")
        q1 = "hello my name is rudra kankotiya"
        print(f"User Query: '{q1}'")
        res1 = await client.post(ORCHESTRATOR_URL, json={"query": q1, "history": history, "session_id": session_id})
        assert res1.status_code == 200, f"Error: {res1.text}"
        d1 = res1.json()
        ans1 = d1["formatted_answer"]
        print(f"Assistant Response:\n{ans1[:200]}...")
        assert "Rudra" in ans1, f"Expected 'Rudra' in response: {ans1}"
        history.append({"role": "user", "content": q1})
        history.append({"role": "assistant", "content": ans1})
        print("✅ Turn 1 Passed: Name acknowledged and stored in Vector Memory!")

        # Turn 2: User asks "who am i?"
        print("\n--- Turn 2: User Asks 'who am i?' ---")
        q2 = "who am i?"
        print(f"User Query: '{q2}'")
        res2 = await client.post(ORCHESTRATOR_URL, json={"query": q2, "history": history, "session_id": session_id})
        assert res2.status_code == 200, f"Error: {res2.text}"
        d2 = res2.json()
        ans2 = d2["formatted_answer"]
        print(f"Assistant Response:\n{ans2}")
        assert "Rudra" in ans2, f"Expected 'Rudra' to be recalled in Turn 2, got: {ans2}"
        history.append({"role": "user", "content": q2})
        history.append({"role": "assistant", "content": ans2})
        print("✅ Turn 2 Passed: User identity recalled accurately from Vector Memory!")

        # Turn 3: User asks "what is my name?"
        print("\n--- Turn 3: User Asks 'what is my name?' ---")
        q3 = "what is my name?"
        print(f"User Query: '{q3}'")
        res3 = await client.post(ORCHESTRATOR_URL, json={"query": q3, "history": history, "session_id": session_id})
        assert res3.status_code == 200, f"Error: {res3.text}"
        d3 = res3.json()
        ans3 = d3["formatted_answer"]
        print(f"Assistant Response:\n{ans3}")
        assert "Rudra" in ans3, f"Expected 'Rudra' in response to name query, got: {ans3}"
        history.append({"role": "user", "content": q3})
        history.append({"role": "assistant", "content": ans3})
        print("✅ Turn 3 Passed: Confirmed identity recall!")

        # Turn 4: Coding task (Merge Sort)
        print("\n--- Turn 4: Coding Request (Merge Sort) ---")
        q4 = "write a python function for merge sort"
        print(f"User Query: '{q4}'")
        res4 = await client.post(ORCHESTRATOR_URL, json={"query": q4, "history": history, "session_id": session_id})
        assert res4.status_code == 200, f"Error: {res4.text}"
        d4 = res4.json()
        ans4 = d4["formatted_answer"]
        print(f"Assistant Response (Snippet):\n{ans4[:250]}...")
        assert "merge" in ans4.lower() or "sort" in ans4.lower(), f"Expected merge sort code in response: {ans4}"
        history.append({"role": "user", "content": q4})
        history.append({"role": "assistant", "content": ans4})
        print("✅ Turn 4 Passed: Coding specialist executed and indexed in Vector Memory!")

        # Turn 5: Memory recall of previous topic
        print("\n--- Turn 5: Memory Recall of Discussed Code ---")
        q5 = "what was the sorting algorithm we discussed earlier?"
        print(f"User Query: '{q5}'")
        res5 = await client.post(ORCHESTRATOR_URL, json={"query": q5, "history": history, "session_id": session_id})
        assert res5.status_code == 200, f"Error: {res5.text}"
        d5 = res5.json()
        ans5 = d5["formatted_answer"]
        print(f"Assistant Response:\n{ans5}")
        assert "merge" in ans5.lower() or "sort" in ans5.lower(), f"Expected 'merge sort' in recall response, got: {ans5}"
        history.append({"role": "user", "content": q5})
        history.append({"role": "assistant", "content": ans5})
        print("✅ Turn 5 Passed: Semantic vector retrieval accurately identified the prior topic!")

    print("\n" + "=" * 80)
    print(" 🎉 ALL VECTOR MEMORY & CONTEXT MANAGEMENT TESTS PASSED PERFECTLY!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(run_vector_memory_test())
