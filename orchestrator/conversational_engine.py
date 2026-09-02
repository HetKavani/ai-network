"""
Conversational Engine for the Personal Orchestrator Agent.
Directly handles greetings, user identity recall, general questions, explanations, and chit-chat
using Vector Memory context and LLM reasoning, with deterministic local fact recall.
"""

import os
import re
import asyncio
import logging
from typing import Optional, List, Dict, Any

from orchestrator.context_manager import extract_context, ConversationContext
from orchestrator.vector_memory import global_vector_memory

logger = logging.getLogger("orchestrator.conversational_engine")

SYSTEM_ORCHESTRATOR_PERSONA = (
    "You are the Personal Orchestrator for the A2A Multi-Agent Network — an intelligent, "
    "friendly, and knowledgeable AI assistant with complete conversational memory.\n\n"
    "Your network includes specialized A2A agents:\n"
    "1. 🧠 Paper Search Agent (Port 8000) — searches academic literature & arXiv preprints with citation impact ranking.\n"
    "2. 💻 Coding Specialist Agent (Port 8002) — handles code generation, debugging, review, & Big-O complexity analysis.\n"
    "3. 🌤️ Weather Specialist Agent (Port 8004) — fetches real-time weather forecasts and climate data.\n\n"
    "Your Memory & Conversational Guidelines:\n"
    "- If the user introduces themselves (e.g. 'I am Rudra'), greet them warmly by name and remember their identity.\n"
    "- If the user asks 'Who am I?' or 'What is my name?', answer directly using the known user facts in context.\n"
    "- If the user asks about previously discussed code, topics, or papers, refer back to the vector memories in context.\n"
    "- For general knowledge, reasoning, or conceptual explanations, answer directly with rich, clean Markdown.\n"
    "- If the user asks what you can do, guide them on both your general capabilities and your specialist agent network."
)


async def generate_conversational_response(
    query: str,
    history: Optional[List[Dict[str, Any]]] = None,
    session_id: Optional[str] = None
) -> str:
    """
    Generates a context-aware conversational response using Vector Memory + Gemini / OpenAI / rule fallback.
    """
    sid = session_id or "default-session"
    context: ConversationContext = extract_context(history, query=query, session_id=sid)
    profile = global_vector_memory.get_profile(sid)
    user_name = context.user_name or profile.user_name
    query_lower = query.lower().strip()

    # Direct Identity & Memory Recall Check (Fast & 100% reliable)
    is_identity_query = bool(re.search(
        r'\b(who am i|what is my name|whats my name|what\'s my name|do you know my name|do you remember my name|tell me my name|who i am|my name)\b',
        query_lower
    ))

    if is_identity_query:
        if user_name:
            return (
                f"👋 You are **{user_name}**!\n\n"
                f"I remember our conversation. How can I help you today, {user_name}?"
            )
        else:
            return (
                "You haven't told me your name yet! What should I call you?"
            )

    # Check for direct self-introduction
    name_intro_match = re.search(r'\b(?:my name is|i am|i\'m|this is|call me)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?)\b', query, re.IGNORECASE)
    if name_intro_match:
        extracted_name = name_intro_match.group(1).strip().title()
        if extracted_name.lower() not in ["a", "the", "looking", "here", "ready", "trying", "wondering", "asking", "sorry"]:
            return (
                f"👋 Hello **{extracted_name}**! Great to meet you!\n\n"
                f"I have saved your name to my memory. I am your **Personal Orchestrator** for the AI Agent Network. "
                f"I can help you directly with general questions, or automatically delegate to specialist agents:\n"
                f"- 🧠 **Paper Search**: Ask me to search academic literature or arXiv preprints.\n"
                f"- 💻 **Coding Specialist**: Ask me to write code, debug bugs, or analyze algorithm complexity.\n"
                f"- 🌤️ **Weather Specialist**: Ask me for weather forecasts around the world.\n\n"
                f"What would you like to work on today, {extracted_name}?"
            )

    # Build multi-turn context prompt for LLMs
    context_sections = []
    if context.vector_context_summary:
        context_sections.append(context.vector_context_summary)
    if user_name:
        context_sections.append(f"• User's Name: {user_name}")
    if context.turns_count > 0:
        context_sections.append(f"\n--- PREVIOUS CONVERSATION HISTORY ({context.turns_count} turns) ---\n{context.formatted_history}\n------------------------------------------")

    full_context_str = "\n".join(context_sections)
    full_prompt = (
        f"{SYSTEM_ORCHESTRATOR_PERSONA}\n\n"
        f"{full_context_str}\n\n"
        f"CURRENT USER QUERY: {query}\n\n"
        f"ASSISTANT RESPONSE:"
    )

    # 1. Try Gemini
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key and gemini_key.strip():
        try:
            from google import genai
            client = genai.Client(api_key=gemini_key)
            
            def _call_gemini():
                return client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=full_prompt
                )

            response = await asyncio.to_thread(_call_gemini)
            if response and response.text:
                return response.text.strip()
        except Exception as err:
            logger.warning(f"Gemini conversational response failed: {err}")

    # 2. Try OpenAI
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key and openai_key.strip():
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=openai_key)
            system_msg = SYSTEM_ORCHESTRATOR_PERSONA
            if full_context_str:
                system_msg += f"\n\nCURRENT CONTEXT & MEMORY:\n{full_context_str}"

            messages = [{"role": "system", "content": system_msg}]
            if history:
                for msg in history[-8:]:
                    role = msg.get("role") or msg.get("sender") or "user"
                    content = msg.get("content") or msg.get("text") or ""
                    if content.strip():
                        messages.append({"role": role if role in ["user", "assistant"] else "user", "content": content})
            messages.append({"role": "user", "content": query})

            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.7
            )
            content = response.choices[0].message.content
            if content:
                return content.strip()
        except Exception as err:
            logger.warning(f"OpenAI conversational response failed: {err}")

    # 3. Rule-based conversational fallback
    greeting_words = ["hi", "hello", "hey", "good morning", "good evening", "greetings", "hola"]
    if any(re.search(rf'\b{w}\b', query_lower) for w in greeting_words):
        greeting_user = f" **{user_name}**" if user_name else ""
        return (
            f"👋 **Hello{greeting_user}! Welcome to the A2A Agent Network.**\n\n"
            "I'm here to help you with research papers, software engineering, weather reports, or general questions. "
            "How can I assist you today?"
        )

    # General fallback acknowledging user by name if known
    user_prefix = f"Hello {user_name}! " if user_name else ""
    return (
        f"{user_prefix}I've received your request: *\"{query}\"*.\n\n"
        "I am ready to assist you. You can ask me general questions, or request tasks for our specialist agents:\n"
        "- 📚 **Research Papers**: e.g. *'find papers on transformers'*\n"
        "- 💻 **Coding & Debugging**: e.g. *'write a python binary search'* or *'debug this code'*\n"
        "- 🌤️ **Weather Reports**: e.g. *'what is the weather in Tokyo?'*"
    )
