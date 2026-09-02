"""
Context Management module for the Personal Orchestrator Agent.
Integrates sliding-window history with Vector Memory & Semantic Retrieval,
entity tracking, user identity facts, and context-aware prompt enrichment for specialist A2A agents.
"""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from pydantic import BaseModel, Field

from orchestrator.vector_memory import global_vector_memory, SessionFactProfile

logger = logging.getLogger("orchestrator.context_manager")


class ChatMessage(BaseModel):
    role: str = Field(..., description="'user' or 'assistant'")
    content: str = Field(..., description="Message text content")
    agent_metadata: Optional[Dict[str, Any]] = Field(default=None, description="Metadata of agent if assistant")


class ConversationContext(BaseModel):
    """Extracted contextual summary of previous conversation turns and vector memory."""
    formatted_history: str = ""
    user_name: Optional[str] = None
    user_location: Optional[str] = None
    last_topic: Optional[str] = None
    last_code_snippet: Optional[str] = None
    last_language: Optional[str] = None
    last_papers: List[str] = []
    vector_context_summary: str = ""
    turns_count: int = 0


def trim_history(history: Optional[List[Dict[str, Any]]], max_turns: int = 10) -> List[Dict[str, str]]:
    """
    Trims conversation history to a sliding window of the most recent turns.
    Prevents context window overflow while preserving critical recent interactions.
    """
    if not history:
        return []

    trimmed = history[-max_turns:]
    clean_history = []
    for msg in trimmed:
        role = msg.get("role") or msg.get("sender") or "user"
        content = msg.get("content") or msg.get("text") or ""
        if content.strip():
            clean_history.append({"role": role, "content": content.strip()})

    return clean_history


def extract_context(
    history: Optional[List[Dict[str, Any]]],
    query: Optional[str] = None,
    session_id: Optional[str] = None
) -> ConversationContext:
    """
    Analyzes conversation history and queries Vector Memory store to extract relevant state:
    - User identity (e.g. user_name)
    - Active coding language & code blocks
    - Semantically relevant vector memories
    - Research paper topics & titles
    - Weather locations queried
    """
    sid = session_id or "default-session"

    # Ingest history into Vector Memory store if not already present
    if history:
        global_vector_memory.ingest_history_if_needed(sid, history)

    clean_history = trim_history(history, max_turns=8)
    
    # Also inspect current clean history for immediate updates
    lines = []
    last_code = None
    last_lang = None
    last_location = None
    last_papers = []
    last_topic = None
    user_name = None

    for msg in clean_history:
        role = "User" if msg["role"] == "user" else "Assistant"
        content = msg["content"]
        lines.append(f"{role}: {content}")

        # Extract name if user explicitly introduced themselves
        if msg["role"] == "user":
            name_match = re.search(r'\b(?:my name is|i am|i\'m|this is|call me)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?)\b', content, re.IGNORECASE)
            if name_match:
                raw_n = name_match.group(1).strip()
                if raw_n.lower() not in ["a", "the", "looking", "here", "ready", "trying", "wondering", "asking", "sorry"]:
                    user_name = raw_n.title()

        # Check for code blocks in history
        code_blocks = re.findall(r'```([a-zA-Z0-9_+-]*)\n([\s\S]*?)```', content)
        if code_blocks:
            last_lang = code_blocks[-1][0] or "python"
            last_code = code_blocks[-1][1].strip()

        # Check for weather location mentions
        loc_match = re.search(r'\b(?:in|at|for)\s+([A-Za-z\s]+?)(?:\.|\?|,|$)', content)
        if loc_match:
            loc = loc_match.group(1).strip().title()
            if loc and len(loc) > 2 and loc.lower() not in ["the", "this", "that"]:
                last_location = loc

        # Check for paper titles
        paper_matches = re.findall(r'(?:###\s*\d+\.\s*\[|^\d+\.\s*\*\*|Title:\s*)([^\]\*\n]+)', content, re.MULTILINE)
        if paper_matches:
            last_papers = [p.strip() for p in paper_matches[-5:]]

    # Check vector profile if not found directly in current window
    profile = global_vector_memory.get_profile(sid)
    if not user_name:
        user_name = profile.user_name
    if not last_location:
        last_location = profile.user_location
    if not last_code:
        last_code = profile.last_generated_code
    if not last_lang:
        last_lang = profile.active_programming_language
    if not last_papers:
        last_papers = profile.last_researched_papers

    # Query Vector Memory if query is provided
    vector_summary = ""
    if query:
        briefing = global_vector_memory.get_context_briefing(query, session_id=sid, top_k=4)
        vector_summary = briefing["formatted_context"]

    # Detect recent topic from earlier user messages
    for msg in reversed(clean_history):
        if msg["role"] == "user":
            last_topic = msg["content"]
            break

    formatted_history = "\n".join(lines)
    return ConversationContext(
        formatted_history=formatted_history,
        user_name=user_name,
        user_location=last_location,
        last_topic=last_topic,
        last_code_snippet=last_code,
        last_language=last_lang,
        last_papers=last_papers,
        vector_context_summary=vector_summary,
        turns_count=len(clean_history)
    )


def format_context_for_agent(query: str, context: ConversationContext) -> str:
    """
    Enriches user query with explicit contextual references and vector memory facts when history exists.
    """
    if context.turns_count == 0 and not context.vector_context_summary:
        return query

    sections = []
    if context.vector_context_summary:
        sections.append(context.vector_context_summary)

    if context.turns_count > 0 and context.formatted_history:
        sections.append(
            f"[CONVERSATION CONTEXT - Previous Turns ({context.turns_count} messages)]:\n"
            f"{context.formatted_history}"
        )

    sections.append(
        f"----------------------------------------\n"
        f"CURRENT USER FOLLOW-UP REQUEST:\n"
        f"{query}"
    )

    return "\n\n".join(sections)
