"""
Intent Parser module for the Personal Orchestrator Agent.
Parses natural-language user requests into structured search or coding parameters (topic, mode, limit, capability)
using an LLM (Gemini / OpenAI / Anthropic) with a rule-based fallback parser.
"""

import os
import re
import json
import asyncio
import logging
from typing import Optional, Literal
from pydantic import BaseModel, Field

logger = logging.getLogger("orchestrator.intent_parser")


class ParsedIntent(BaseModel):
    """Structured intent representation extracted from user's natural language request."""
    topic: str = Field(..., description="Extracted core topic, keywords, or code snippet")
    mode: Literal["famous", "recent", "author", "info", "coding"] = Field(
        "famous", 
        description="Task mode: 'famous', 'recent', or 'coding'"
    )
    limit: int = Field(5, ge=1, le=50, description="Number of results requested if applicable")
    capability: str = Field(
        "paper-search", 
        description="Matched agent capability ('paper-search', 'citation-lookup', 'topic-research', 'code-generation', 'code-debugging', 'code-review', 'code-explanation', 'algorithm-analysis')"
    )
    raw_prompt: str = Field(..., description="Original user prompt string")


def _rule_based_fallback_parser(user_prompt: str) -> ParsedIntent:
    """
    Fallback parser using pattern matching when no LLM API key is set or on API error.
    Recognizes paper search requests AND coding requests.
    """
    text = user_prompt.strip()
    text_lower = text.lower()

    # 1. Detect Weather Requests
    if re.search(r'\b(weather|temperature|forecast|climate|rain|snow|humidity|degrees|celsius|fahrenheit)\b', text_lower):
        return ParsedIntent(
            topic=text,
            mode="coding",
            limit=1,
            capability="weather-information",
            raw_prompt=user_prompt
        )

    # 2. Detect Coding Requests
    if re.search(r'\b(debug|fix|bug|broken|wrong|error|correct|issue)\b', text_lower) and ("code" in text_lower or "def " in text_lower or "fn" in text_lower or "function" in text_lower or "cpp" in text_lower or "python" in text_lower):
        return ParsedIntent(
            topic=text,
            mode="coding",
            limit=1,
            capability="code-debugging",
            raw_prompt=user_prompt
        )
    elif re.search(r'\b(write|create|implement|build|code|generate)\b', text_lower) and ("function" in text_lower or "algorithm" in text_lower or "implementation" in text_lower or "python" in text_lower or "c++" in text_lower or "java" in text_lower or "code" in text_lower):
        return ParsedIntent(
            topic=text,
            mode="coding",
            limit=1,
            capability="code-generation",
            raw_prompt=user_prompt
        )
    elif re.search(r'\b(review|check|audit|inspect|quality)\b', text_lower) and ("code" in text_lower or "def " in text_lower or "fn" in text_lower):
        return ParsedIntent(
            topic=text,
            mode="coding",
            limit=1,
            capability="code-review",
            raw_prompt=user_prompt
        )
    elif re.search(r'\b(explain|how|walkthrough|understand|what does)\b', text_lower) and ("code" in text_lower or "def " in text_lower or "fn" in text_lower or "function" in text_lower or "algorithm" in text_lower):
        return ParsedIntent(
            topic=text,
            mode="coding",
            limit=1,
            capability="code-explanation",
            raw_prompt=user_prompt
        )
    elif re.search(r'\b(time complexity|space complexity|complexity|big-o|big o)\b', text_lower):
        return ParsedIntent(
            topic=text,
            mode="coding",
            limit=1,
            capability="algorithm-analysis",
            raw_prompt=user_prompt
        )

    # 2. Detect Paper Search Requests
    mode = "famous"
    capability = "citation-lookup"
    
    if re.search(r'\b(recent|latest|new|newest|preprint|preprints)\b', text_lower):
        mode = "recent"
        capability = "topic-research"
    elif re.search(r'\b(famous|most cited|top cited|influential|impactful)\b', text_lower):
        mode = "famous"
        capability = "citation-lookup"
    else:
        capability = "paper-search"

    # Determine result limit
    limit = 5
    limit_match = re.search(r'\b(?:limit|top|first|\b)\s*(\d+)\s*(?:papers|results)?\b', text, re.IGNORECASE)
    if limit_match:
        val = int(limit_match.group(1))
        if 1 <= val <= 50:
            limit = val

    # Clean paper query keywords
    cleaned_topic = text
    patterns_to_remove = [
        r'^\s*(please\s+)?(find|search|show|get|give\s+me|fetch|what\s+are)\s+',
        r'\b(the\s+)?(most\s+)?(famous|most cited|top cited|recent|latest|newest|new)\s+papers\s+on\b',
        r'\b(the\s+)?(most\s+)?(famous|most cited|top cited|recent|latest|newest|new)\s+papers\s+about\b',
        r'\b(papers|info|information)\s+on\b',
        r'\b(papers|info|information)\s+about\b',
        r'\blimit\s+\d+\b',
        r'\btop\s+\d+\b'
    ]

    for pat in patterns_to_remove:
        cleaned_topic = re.sub(pat, '', cleaned_topic, flags=re.IGNORECASE).strip()

    if not cleaned_topic:
        cleaned_topic = user_prompt

    return ParsedIntent(
        topic=cleaned_topic,
        mode=mode,
        limit=limit,
        capability=capability,
        raw_prompt=user_prompt
    )


async def parse_intent(user_prompt: str) -> ParsedIntent:
    """
    Parses user prompt into a ParsedIntent object.
    Checks environment variables for LLM keys (Gemini, OpenAI, Anthropic)
    and falls back to rule-based parser if unconfigured or on error.
    """
    if not user_prompt or len(user_prompt.strip()) == 0:
        return ParsedIntent(
            topic="artificial intelligence",
            mode="famous",
            limit=5,
            capability="paper-search",
            raw_prompt=user_prompt
        )

    system_prompt = (
        "You are an intent parser for a multi-agent system. "
        "Analyze the user's request and classify the capability required.\n\n"
        "Capabilities available:\n"
        "1. Paper Search capabilities:\n"
        "   - 'citation-lookup': for famous / top-cited paper search requests\n"
        "   - 'topic-research': for recent papers / arXiv preprint requests\n"
        "   - 'paper-search': general paper search requests\n\n"
        "2. Coding Agent capabilities:\n"
        "   - 'code-generation': writing, creating, or implementing code functions/solutions\n"
        "   - 'code-debugging': debugging, fixing bugs, or correcting wrong code\n"
        "   - 'code-review': code quality inspection, vulnerability checking, edge case review\n"
        "   - 'code-explanation': explaining code snippets or algorithms step-by-step\n"
        "   - 'algorithm-analysis': analyzing time/space complexity or Big-O bounds\n\n"
        "3. Weather Agent capability:\n"
        "   - 'weather-information': weather forecasts, temperature, precipitation, climate info\n\n"
        "Return ONLY a raw JSON object with keys:\n"
        "- topic: core subject, code snippet, or query\n"
        "- mode: 'famous' | 'recent' | 'coding'\n"
        "- limit: integer (default 5)\n"
        "- capability: one of the capability names above\n"
    )

    # 1. Check Gemini
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key and gemini_key.strip():
        try:
            from google import genai
            client = genai.Client(api_key=gemini_key)
            prompt = f"{system_prompt}\n\nUser Request: {user_prompt}"
            def _gen_intent():
                return client.models.generate_content(
                    model="gemini-3.6-flash",
                    contents=prompt,
                )
            response = await asyncio.to_thread(_gen_intent)
            if response and response.text:
                cleaned_text = response.text.strip()
                cleaned_text = re.sub(r'^```json\s*', '', cleaned_text)
                cleaned_text = re.sub(r'^```\s*', '', cleaned_text)
                cleaned_text = re.sub(r'\s*```$', '', cleaned_text).strip()
                
                data = json.loads(cleaned_text)
                return ParsedIntent(
                    topic=data.get("topic", user_prompt),
                    mode=data.get("mode", "famous"),
                    limit=int(data.get("limit", 5)),
                    capability=data.get("capability", "paper-search"),
                    raw_prompt=user_prompt
                )
        except Exception as e:
            logger.warning(f"Gemini intent parsing failed: {e}. Falling back to rule-based parser.")

    # 2. Check OpenAI
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key and openai_key.strip():
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=openai_key)
            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                max_tokens=100,
                temperature=0.1
            )
            content = response.choices[0].message.content
            if content:
                data = json.loads(content)
                return ParsedIntent(
                    topic=data.get("topic", user_prompt),
                    mode=data.get("mode", "famous"),
                    limit=int(data.get("limit", 5)),
                    capability=data.get("capability", "paper-search"),
                    raw_prompt=user_prompt
                )
        except Exception as e:
            logger.warning(f"OpenAI intent parsing failed: {e}. Falling back to rule-based parser.")

    # Fallback to rule-based parser
    return _rule_based_fallback_parser(user_prompt)
