"""
LLM Summarizer module for generating concise 2-3 sentence summaries of paper abstracts.
Dynamically checks environment variables for API keys (Gemini, OpenAI, Anthropic)
and provides an extractive text fallback if no API key is present or on API error.
"""

import os
import re
import logging
from typing import Optional

logger = logging.getLogger("paper_search_agent.llm_summarizer")


def _extractive_fallback_summary(abstract: str, title: str) -> str:
    """
    Fallback summarizer when no LLM API key is configured or API call fails.
    Extracts key sentences from abstract to produce a clean 2-3 sentence summary.
    """
    if not abstract or len(abstract.strip()) == 0:
        return f"This paper titled '{title}' explores key concepts in the field. Full abstract text was not provided in the source metadata."

    # Clean text whitespace
    cleaned = re.sub(r'\s+', ' ', abstract).strip()
    
    # Split into sentences using punctuation boundaries
    sentences = re.split(r'(?<=[.!?]) +', cleaned)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 15]

    if not sentences:
        return f"The paper '{title}' investigates relevant methodology and findings in this domain."

    if len(sentences) == 1:
        return sentences[0]
    elif len(sentences) == 2:
        return " ".join(sentences[:2])
    else:
        # Take first 2-3 key sentences
        summary_sentences = [sentences[0]]
        if len(sentences) >= 2:
            summary_sentences.append(sentences[1])
        if len(sentences) >= 3 and sum(len(s) for s in summary_sentences) < 250:
            summary_sentences.append(sentences[2])
            
        return " ".join(summary_sentences)


async def summarize_abstract(abstract: str, title: str) -> str:
    """
    Generate a 2-3 sentence summary of a paper abstract using an LLM.
    
    Checks environment variables in order:
    1. GEMINI_API_KEY -> Google Gemini API
    2. OPENAI_API_KEY -> OpenAI API
    3. ANTHROPIC_API_KEY -> Anthropic API
    Fallback: Extractive summary
    """
    if not abstract or len(abstract.strip()) == 0:
        return f"No abstract available for '{title}' to summarize."

    prompt = (
        f"You are an academic research assistant. Provide a concise, clear 2 to 3 sentence summary "
        f"of the following paper abstract. Do not include introductory filler like 'Here is a summary'.\n\n"
        f"Title: {title}\n"
        f"Abstract: {abstract}"
    )

    # 1. Check Gemini
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key and gemini_key.strip():
        try:
            from google import genai
            client = genai.Client(api_key=gemini_key)
            def _gen():
                return client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                )
            response = await asyncio.to_thread(_gen)
            if response and response.text:
                return response.text.strip()
        except ImportError:
            logger.debug("google-genai SDK not installed.")
        except Exception as e:
            logger.warning(f"Gemini API summarization failed: {e}. Falling back...")

    # 2. Check OpenAI
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key and openai_key.strip():
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=openai_key)
            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a concise academic paper abstract summarizer."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=150,
                temperature=0.3
            )
            content = response.choices[0].message.content
            if content:
                return content.strip()
        except ImportError:
            logger.debug("openai SDK not installed.")
        except Exception as e:
            logger.warning(f"OpenAI API summarization failed: {e}. Falling back...")

    # 3. Check Anthropic
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if anthropic_key and anthropic_key.strip():
        try:
            from anthropic import AsyncAnthropic
            client = AsyncAnthropic(api_key=anthropic_key)
            response = await client.messages.create(
                model="claude-3-5-haiku-20241022",
                max_tokens=150,
                temperature=0.3,
                messages=[{"role": "user", "content": prompt}]
            )
            if response.content and len(response.content) > 0:
                return response.content[0].text.strip()
        except ImportError:
            logger.debug("anthropic SDK not installed.")
        except Exception as e:
            logger.warning(f"Anthropic API summarization failed: {e}. Falling back...")

    # 4. Fallback if no LLM key or LLM call failed
    return _extractive_fallback_summary(abstract, title)
