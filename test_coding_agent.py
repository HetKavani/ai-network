"""
Direct Verification Test Script for the Coding Specialist Agent (Port 8002).
Verifies Agent Card discovery and sends sample A2A task requests directly to the Coding Agent server.

Usage:
    1. Start Coding Agent server on port 8002:
       python -m uvicorn coding_agent.main:app --port 8002

    2. Run this test script:
       python test_coding_agent.py
"""

import sys
import json
import httpx
import uuid
from typing import Dict, Any

# Ensure UTF-8 output encoding for terminals
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DEFAULT_CODING_AGENT_URL = "http://127.0.0.1:8002"


def print_banner(text: str):
    print("\n" + "=" * 80)
    print(f"  {text}")
    print("=" * 80)


def verify_coding_agent_card(base_url: str) -> bool:
    """Fetches and verifies the A2A Agent Card from the Coding Agent server."""
    card_url = f"{base_url}/.well-known/agent-card.json"
    print_banner(f"1. Fetching Coding Agent Card from {card_url}")

    try:
        response = httpx.get(card_url, timeout=5.0)
        if response.status_code != 200:
            print(f"[ERROR] Failed to fetch Agent Card. Status code: {response.status_code}")
            return False

        card = response.json()
        print("[SUCCESS] Successfully retrieved Coding Agent Card!")
        print(f"   Name        : {card.get('name')}")
        print(f"   Version     : {card.get('version')}")
        print(f"   Description : {card.get('description')}")

        skills = card.get("skills", [])
        print(f"   Skills ({len(skills)}):")
        for s in skills:
            print(f"     - [{s.get('id')}] {s.get('name')}: {s.get('description')}")

        return True
    except Exception as exc:
        print(f"[ERROR] Error connecting to Coding Agent at {base_url}: {exc}")
        return False


def send_coding_task(base_url: str, prompt: str) -> Dict[str, Any]:
    """Sends an A2A task message to the Coding Agent server."""
    endpoint = f"{base_url}/message:send"
    headers = {
        "Content-Type": "application/json",
        "a2a-version": "1.0"
    }

    message_id = f"msg-coding-{uuid.uuid4().hex[:8]}"
    payload = {
        "message": {
            "message_id": message_id,
            "role": "ROLE_USER",
            "parts": [
                {
                    "text": prompt
                }
            ]
        }
    }

    print(f"\nSubmitting A2A Task Prompt: '{prompt}'...")
    try:
        response = httpx.post(endpoint, json=payload, headers=headers, timeout=30.0)
        if response.status_code != 200:
            print(f"[ERROR] Task request failed with HTTP {response.status_code}: {response.text}")
            return {}

        return response.json()
    except Exception as exc:
        print(f"[ERROR] Exception sending task: {exc}")
        return {}


def display_coding_artifact(task_response: Dict[str, Any]):
    """Parses and displays the returned A2A task artifact payload."""
    if not task_response:
        print("[ERROR] Empty response received.")
        return

    task = task_response.get("task", {})
    task_id = task.get("id")
    status = task.get("status", {}).get("state", "UNKNOWN")

    print(f"[INFO] Task ID: {task_id}")
    print(f"[INFO] Task State: {status}")

    artifacts = task.get("artifacts", [])
    if not artifacts:
        print("[WARNING] No A2A artifacts returned.")
        return

    for idx, artifact in enumerate(artifacts, 1):
        print(f"\n--- Artifact #{idx}: {artifact.get('name')} ---")
        parts = artifact.get("parts", [])
        for part in parts:
            if part.get("mediaType") == "application/json" and part.get("text"):
                try:
                    data = json.loads(part.get("text"))
                    print(f"Task Type  : {data.get('task_type')}")
                    print(f"Language   : {data.get('language')}")
                    print(f"Analysis   : {data.get('analysis')}")

                    if data.get("solution"):
                        print(f"Solution   : {data.get('solution')}")

                    if data.get("issues"):
                        print("Issues     :")
                        for issue in data.get("issues"):
                            print(f"  - [{issue.get('severity')}] {issue.get('description')}")

                    if data.get("corrected_code"):
                        print("Code       :")
                        print(data.get("corrected_code"))

                    if data.get("complexity"):
                        c = data.get("complexity")
                        print(f"Complexity : Time {c.get('time')}, Space {c.get('space')}")

                except json.JSONDecodeError:
                    print(f"Raw Text:\n{part.get('text')}")


def main():
    agent_url = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CODING_AGENT_URL

    print_banner("CODING SPECIALIST AGENT — DIRECT A2A TEST SUITE")

    if not verify_coding_agent_card(agent_url):
        sys.exit(1)

    test_prompts = [
        "write a Python implementation of binary search",
        "debug this Python code:\ndef add(a, b):\n    return a - b",
        "what is the time complexity of merge sort"
    ]

    for idx, prompt in enumerate(test_prompts, 1):
        print_banner(f"TEST CASE {idx}: '{prompt}'")
        res = send_coding_task(agent_url, prompt)
        display_coding_artifact(res)

    print_banner("ALL DIRECT CODING AGENT TESTS COMPLETED!")


if __name__ == "__main__":
    main()
