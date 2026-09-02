"""
Intent Parser module for the Personal Orchestrator Agent.
Parses natural-language user requests into structured search, coding, weather, or general conversational parameters
using Vector Memory context and an LLM (Gemini / OpenAI / Anthropic) with a rule-based fallback parser.
"""

import os
import re
import json
import asyncio
import logging
from typing import Optional, Literal, List, Dict, Any
from pydantic import BaseModel, Field

from orchestrator.context_manager import extract_context, ConversationContext
from orchestrator.vector_memory import global_vector_memory

logger = logging.getLogger("orchestrator.intent_parser")


class ParsedIntent(BaseModel):
    """Structured intent representation extracted from user's natural language request."""
    topic: str = Field(..., description="Extracted core topic, keywords, code snippet, or conversational text")
    mode: Literal["famous", "recent", "author", "info", "coding", "chat"] = Field(
        "chat", 
        description="Task mode: 'famous', 'recent', 'coding', or 'chat'"
    )
    limit: int = Field(5, ge=1, le=50, description="Number of results requested if applicable")
    capability: str = Field(
        "general-chat", 
        description="Matched capability ('general-chat', 'paper-search', 'citation-lookup', 'topic-research', 'code-generation', 'code-debugging', 'code-review', 'code-explanation', 'algorithm-analysis', 'weather-information')"
    )
    raw_prompt: str = Field(..., description="Original user prompt string")
    context_summary: Optional[str] = Field(None, description="Summary of conversational context used")


def _rule_based_fallback_parser(
    user_prompt: str,
    context: Optional[ConversationContext] = None
) -> ParsedIntent:
    """
    Fallback parser using pattern matching and vector memory facts when no LLM API key is set or on API error.
    """
    text = user_prompt.strip()
    text_lower = text.lower()

    # Context enrichment for follow-up questions
    context_topic = context.last_topic if context else None
    context_code = context.last_code_snippet if context else None
    context_location = context.user_location if context else None
    context_user = context.user_name if context else None

    # 1. Detect Identity, Greetings, and General Conversational queries
    identity_and_greeting_patterns = [
        r'\b(who am i|what is my name|whats my name|what\'s my name|who i am|my name|do you remember me|do you know my name|tell me my name)\b',
        r'^(hi|hello|hey|hola|howdy|greetings|good\s+(morning|afternoon|evening|day))\b',
        r'\b(my name is|i am|i\'m|this is|call me)\s+[a-zA-Z]+',
        r'\b(who are you|what are you|what can you do|how are you|tell me a joke|thank you|thanks|bye|goodbye)\b',
        r'\b(nice to meet you|pleased to meet you)\b'
    ]
    for pattern in identity_and_greeting_patterns:
        if re.search(pattern, text_lower):
            return ParsedIntent(
                topic=text,
                mode="chat",
                limit=1,
                capability="general-chat",
                raw_prompt=user_prompt
            )

    # 2. Detect Weather Requests
    if re.search(r'\b(weather|temperature|forecast|climate|rain|snow|humidity|degrees|celsius|fahrenheit)\b', text_lower):
        loc_match = re.search(r'\b(?:in|at|for)\s+([a-zA-Z\s]+)', text_lower)
        topic = text
        if not loc_match and context_location:
            topic = f"{text} in {context_location}"
        return ParsedIntent(
            topic=topic,
            mode="coding",
            limit=1,
            capability="weather-information",
            raw_prompt=user_prompt
        )

    # 3. Detect Coding Requests
    is_coding = False
    cap = "code-generation"

    if re.search(r'\b(debug|fix|bug|broken|wrong|error|correct|issue)\b', text_lower) and ("code" in text_lower or "def " in text_lower or "fn" in text_lower or context_code):
        is_coding = True
        cap = "code-debugging"
    elif re.search(r'\b(review|check|audit|inspect|quality|vulnerabilit)\b', text_lower) and ("code" in text_lower or "def " in text_lower or context_code):
        is_coding = True
        cap = "code-review"
    elif re.search(r'\b(explain|how|walkthrough|understand|what does)\b', text_lower) and ("code" in text_lower or "def " in text_lower or "fn" in text_lower or "function" in text_lower or context_code):
        is_coding = True
        cap = "code-explanation"
    elif re.search(r'\b(time complexity|space complexity|complexity|big-o|big o)\b', text_lower):
        is_coding = True
        cap = "algorithm-analysis"
    elif re.search(r'\b(write|create|implement|build|code|generate|convert|translate|refactor)\b', text_lower) and ("code" in text_lower or "function" in text_lower or "algorithm" in text_lower or "python" in text_lower or "c++" in text_lower or "java" in text_lower or "javascript" in text_lower or context_code):
        is_coding = True
        cap = "code-generation"
    elif context_code and ("convert" in text_lower or "c++" in text_lower or "python" in text_lower or "java" in text_lower or "typescript" in text_lower or "javascript" in text_lower):
        is_coding = True
        cap = "code-generation"

    if is_coding:
        effective_topic = text
        if context_code and ("it" in text_lower or "this" in text_lower or "that" in text_lower or len(text) < 40):
            effective_topic = f"{text}\n\n```\n{context_code}\n```"

        return ParsedIntent(
            topic=effective_topic,
            mode="coding",
            limit=1,
            capability=cap,
            raw_prompt=user_prompt
        )

    # 4. Detect Paper Search Requests (ONLY if research paper keywords are explicitly present!)
    paper_keywords = [
        r'\b(paper|papers|research paper|arxiv|preprint|preprints|citation|citations|top cited|most cited|literature)\b',
        r'\b(find|search|fetch|lookup)\s+(research|papers|literature)\b'
    ]
    is_paper_search = any(re.search(pat, text_lower) for pat in paper_keywords)

    if is_paper_search:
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

        limit = 5
        limit_match = re.search(r'\b(?:limit|top|first|\b)\s*(\d+)\s*(?:papers|results)?\b', text, re.IGNORECASE)
        if limit_match:
            val = int(limit_match.group(1))
            if 1 <= val <= 50:
                limit = val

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

        if not cleaned_topic or cleaned_topic.lower() in ["it", "them", "that"]:
            cleaned_topic = context_topic if context_topic else user_prompt

        return ParsedIntent(
            topic=cleaned_topic,
            mode=mode,
            limit=limit,
            capability=capability,
            raw_prompt=user_prompt
        )

    # 5. Default to General Conversational Chat for anything else
    return ParsedIntent(
        topic=text,
        mode="chat",
        limit=1,
        capability="general-chat",
        raw_prompt=user_prompt
    )


async def parse_intent(
    user_prompt: str,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
    session_id: Optional[str] = None
) -> ParsedIntent:
    """
    Parses user prompt into a ParsedIntent object with full Vector Memory & multi-turn conversational context.
    """
    if not user_prompt or len(user_prompt.strip()) == 0:
        return ParsedIntent(
            topic="hello",
            mode="chat",
            limit=1,
            capability="general-chat",
            raw_prompt=user_prompt
        )

    # Fast-path for identity questions to prevent unnecessary external calls
    prompt_lower = user_prompt.lower().strip()
    if re.search(r'\b(who am i|what is my name|whats my name|what\'s my name|who i am|do you know my name|tell me my name)\b', prompt_lower):
        return ParsedIntent(
            topic=user_prompt,
            mode="chat",
            limit=1,
            capability="general-chat",
            raw_prompt=user_prompt
        )

    # Extract conversational context + vector memory
    sid = session_id or "default-session"
    context: ConversationContext = extract_context(conversation_history, query=user_prompt, session_id=sid)

    system_prompt = (
        "You are an intelligent Intent & Routing Classifier for a multi-agent system.\n"
        "Your job is to analyze the user's latest request in light of previous conversation history & vector memory facts, "
        "and determine whether this request needs a Specialist Agent or can be handled directly via General Conversational Reasoning.\n\n"
        "Routing Capabilities:\n"
        "1. 'general-chat':\n"
        "   - Use for greetings (e.g., 'hello', 'hi', 'I am Rudra'), questions about user identity ('who am I?', 'what is my name?'), "
        "     chit-chat, conceptual questions, general knowledge, or any prompt that does NOT specifically ask to search research papers, write/debug code, or look up weather.\n"
        "2. Paper Search Specialist capabilities (ONLY choose if user specifically asks for academic papers / literature / preprints):\n"
        "   - 'citation-lookup': for famous / top-cited academic papers (e.g. 'famous papers on transformers')\n"
        "   - 'topic-research': for recent papers / arXiv preprints\n"
        "   - 'paper-search': general academic paper search\n"
        "3. Coding Specialist Agent capabilities:\n"
        "   - 'code-generation': writing, creating, or converting code implementations\n"
        "   - 'code-debugging': fixing bugs, errors, or syntax issues\n"
        "   - 'code-review': inspecting code quality, security, or edge cases\n"
        "   - 'code-explanation': explaining code or algorithms step-by-step\n"
        "   - 'algorithm-analysis': Big-O time and space complexity analysis\n"
        "4. Weather Specialist Agent capability:\n"
        "   - 'weather-information': weather forecasts, temperature, precipitation for a location\n\n"
        "Return ONLY a raw JSON object with keys:\n"
        "- topic: core subject, code snippet, location, or conversational query\n"
        "- mode: 'famous' | 'recent' | 'coding' | 'chat'\n"
        "- limit: integer (default 5)\n"
        "- capability: one of the capability names above\n"
    )

    # Build prompt including conversation history & vector memory
    context_sections = []
    if context.vector_context_summary:
        context_sections.append(context.vector_context_summary)
    if context.user_name:
        context_sections.append(f"• User's Name: {context.user_name}")
    if context.turns_count > 0:
        context_sections.append(f"\n--- PREVIOUS CONVERSATION HISTORY ({context.turns_count} turns) ---\n{context.formatted_history}\n------------------------------------------")

    full_context_str = "\n".join(context_sections)
    full_user_content = f"{full_context_str}\n\nCURRENT USER REQUEST:\n{user_prompt}"

    # 1. Check Gemini
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key and gemini_key.strip():
        try:
            from google import genai
            client = genai.Client(api_key=gemini_key)
            prompt = f"{system_prompt}\n{full_user_content}"
            def _gen_intent():
                return client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                )
            response = await asyncio.to_thread(_gen_intent)
            if response and response.text:
                cleaned_text = response.text.strip()
                cleaned_text = re.sub(r'^```json\s*', '', cleaned_text)
                cleaned_text = re.sub(r'^```\s*', '', cleaned_text)
                cleaned_text = re.sub(r'\s*```$', '', cleaned_text).strip()
                
                data = json.loads(cleaned_text)
                cap = data.get("capability", "general-chat")
                mode = data.get("mode", "chat" if cap == "general-chat" else "famous")
                
                return ParsedIntent(
                    topic=data.get("topic", user_prompt),
                    mode=mode,
                    limit=int(data.get("limit", 5)),
                    capability=cap,
                    raw_prompt=user_prompt,
                    context_summary=f"Vector facts: user={context.user_name}, turns={context.turns_count}"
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
                    {"role": "user", "content": full_user_content}
                ],
                response_format={"type": "json_object"},
                max_tokens=150,
                temperature=0.1
            )
            content = response.choices[0].message.content
            if content:
                data = json.loads(content)
                cap = data.get("capability", "general-chat")
                mode = data.get("mode", "chat" if cap == "general-chat" else "famous")
                return ParsedIntent(
                    topic=data.get("topic", user_prompt),
                    mode=mode,
                    limit=int(data.get("limit", 5)),
                    capability=cap,
                    raw_prompt=user_prompt,
                    context_summary=f"Vector facts: user={context.user_name}, turns={context.turns_count}"
                )
        except Exception as e:
            logger.warning(f"OpenAI intent parsing failed: {e}. Falling back to rule-based parser.")

    # Fallback to rule-based parser with context
    return _rule_based_fallback_parser(user_prompt, context)
