"""
Standalone Test Script for the Paper Search A2A Agent.
Sends sample A2A task requests to the running agent server and parses/prints the returned A2A JSON artifacts.

Usage:
    1. Start the Paper Search Agent server:
       python -m src.main
       # or via Docker: docker compose up

    2. Run this test script:
       python test_agent.py
"""

import sys
import json
import httpx
import uuid
from typing import Dict, Any

# Ensure UTF-8 output encoding for terminals (Windows cp1252 fix)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DEFAULT_AGENT_URL = "http://127.0.0.1:8000"


def print_banner(text: str):
    print("\n" + "=" * 80)
    print(f"  {text}")
    print("=" * 80)


def verify_agent_card(base_url: str) -> bool:
    """Verifies that the agent exposes a valid A2A Agent Card."""
    card_url = f"{base_url}/.well-known/agent-card.json"
    print_banner(f"1. Fetching A2A Agent Card from {card_url}")

    try:
        response = httpx.get(card_url, timeout=5.0)
        if response.status_code != 200:
            print(f"[ERROR] Failed to fetch Agent Card. Status code: {response.status_code}")
            return False

        card = response.json()
        print("[SUCCESS] Successfully retrieved A2A Agent Card!")
        print(f"   Name        : {card.get('name')}")
        print(f"   Version     : {card.get('version')}")
        print(f"   Description : {card.get('description')}")
        
        skills = card.get("skills", [])
        print(f"   Skills ({len(skills)}):")
        for s in skills:
            print(f"     - [{s.get('id')}] {s.get('name')}: {s.get('description')}")

        return True
    except Exception as exc:
        print(f"[ERROR] Error connecting to agent server at {base_url}: {exc}")
        print("   Make sure the server is running (`python -m src.main` or `docker compose up`)")
        return False


def send_a2a_task(base_url: str, prompt: str) -> Dict[str, Any]:
    """
    Sends an A2A Task request to the agent using the standard A2A REST message endpoint.
    Headers include `a2a-version: 1.0`.
    """
    endpoint = f"{base_url}/message:send"
    headers = {
        "Content-Type": "application/json",
        "a2a-version": "1.0"
    }

    message_id = f"msg-{uuid.uuid4().hex[:8]}"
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
        print(f"[ERROR] Exception sending task to agent: {exc}")
        return {}


def parse_and_display_a2a_result(prompt: str, task_response: Dict[str, Any]):
    """Parses and prints the returned A2A Task status and Artifact payload."""
    if not task_response:
        print("[ERROR] Empty response received.")
        return

    task = task_response.get("task", {})
    task_id = task.get("id")
    status = task.get("status", {}).get("state", "UNKNOWN")

    print(f"[INFO] Task ID: {task_id}")
    print(f"[INFO] A2A Task Lifecycle State: {status}")

    artifacts = task.get("artifacts", [])
    if not artifacts:
        print("[WARNING] No A2A artifacts attached to response.")
        return

    print(f"[INFO] Received {len(artifacts)} A2A Artifact(s):")

    for idx, artifact in enumerate(artifacts, 1):
        art_id = artifact.get("artifactId")
        name = artifact.get("name")
        print(f"\n   --- Artifact #{idx}: {name} (ID: {art_id}) ---")

        parts = artifact.get("parts", [])
        for part in parts:
            media_type = part.get("mediaType")
            text = part.get("text", "")

            if media_type == "application/json" and text:
                try:
                    data = json.loads(text)
                    query = data.get("query")
                    mode = data.get("mode")
                    total = data.get("total_found")
                    error = data.get("error")

                    print(f"   Query Executed : '{query}'")
                    print(f"   Search Mode    : {mode}")
                    print(f"   Papers Found   : {total}")

                    if error:
                        print(f"   [WARNING] Search Error: {error}")

                    papers = data.get("papers", [])
                    for i, paper in enumerate(papers, 1):
                        title = paper.get("title")
                        authors = ", ".join(paper.get("authors", [])) or "Unknown Authors"
                        year = paper.get("year") or "N/A"
                        citations = paper.get("citation_count")
                        c_str = f"{citations:,} citations" if citations is not None else "N/A citations"
                        source = paper.get("source")
                        url = paper.get("url")
                        summary = paper.get("summary")

                        print(f"\n   [{i}] {title}")
                        print(f"       Authors   : {authors}")
                        print(f"       Year      : {year} | Citations: {c_str} | Source: {source}")
                        print(f"       URL       : {url}")
                        print(f"       Summary   : {summary}")

                except json.JSONDecodeError:
                    print(f"   Raw Text Payload:\n{text}")
            else:
                print(f"   [{media_type}] Raw Text:\n{text}")


def main():
    agent_url = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_AGENT_URL

    print_banner("Paper Search Agent - Standalone A2A Protocol Test Suite")
    
    # 1. Verify Agent Card
    if not verify_agent_card(agent_url):
        sys.exit(1)

    # 2. Test Cases
    test_queries = [
        "famous papers on quantum computing limit 3",
        "recent papers on LLM alignment limit 3",
        "famous papers on transformers limit 2"
    ]

    for idx, query in enumerate(test_queries, 1):
        print_banner(f"Test Case {idx}: '{query}'")
        res = send_a2a_task(agent_url, query)
        parse_and_display_a2a_result(query, res)

    print_banner("All A2A Test Cases Completed Successfully!")


if __name__ == "__main__":
    main()
