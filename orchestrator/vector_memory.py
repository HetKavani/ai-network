"""
Vector Memory & Semantic Context Store for the Personal Orchestrator Agent.
Provides semantic embedding generation, vector indexing, cosine similarity retrieval,
and persistent entity & identity fact extraction (e.g. user name, locations, code, topics).
Operates locally and deterministically with zero external API rate-limit bottlenecks.
"""

import os
import re
import math
import time
import logging
from typing import List, Dict, Any, Optional, Tuple
from pydantic import BaseModel, Field

logger = logging.getLogger("orchestrator.vector_memory")


class MemoryEntry(BaseModel):
    """Single vectorized memory record in the store."""
    id: str
    session_id: str
    role: str  # 'user', 'assistant', 'system', 'fact'
    text: str
    vector: List[float] = Field(default_factory=list)
    entities: Dict[str, Any] = Field(default_factory=dict)
    timestamp: float = Field(default_factory=time.time)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SessionFactProfile(BaseModel):
    """Structured identity & preference facts extracted from conversation."""
    user_name: Optional[str] = None
    user_location: Optional[str] = None
    active_programming_language: Optional[str] = None
    last_generated_code: Optional[str] = None
    last_algorithm_topic: Optional[str] = None
    last_researched_papers: List[str] = Field(default_factory=list)
    custom_facts: Dict[str, str] = Field(default_factory=dict)


class VectorEmbeddingEngine:
    """
    Lightweight, deterministic, high-dimensional semantic embedding engine.
    Uses subword character n-grams + word token hashing with L2 normalization
    to compute dense vector representations for semantic cosine similarity.
    """
    def __init__(self, dimension: int = 128):
        self.dimension = dimension

    def _tokenize(self, text: str) -> List[str]:
        cleaned = re.sub(r'[^\w\s]', ' ', text.lower())
        tokens = [w for w in cleaned.split() if len(w) > 0]
        # Generate character n-grams (3-grams and 4-grams) for subword semantic matching
        ngrams = []
        for word in tokens:
            ngrams.append(word)
            if len(word) >= 3:
                for i in range(len(word) - 2):
                    ngrams.append(word[i:i+3])
            if len(word) >= 4:
                for i in range(len(word) - 3):
                    ngrams.append(word[i:i+4])
        return ngrams

    def embed(self, text: str) -> List[float]:
        """Computes dense normalized embedding vector for input text."""
        vec = [0.0] * self.dimension
        if not text or not text.strip():
            return vec

        tokens = self._tokenize(text)
        if not tokens:
            return vec

        for token in tokens:
            # Deterministic hash to bucket
            h = hash(token)
            idx = abs(h) % self.dimension
            sign = 1.0 if (h & 1) == 0 else -1.0
            vec[idx] += sign * (1.0 + math.log(1.0 + len(token)))

        # L2 Normalization
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            vec = [x / norm for x in vec]

        return vec

    @staticmethod
    def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """Calculates cosine similarity between two normalized vectors."""
        if not vec1 or not vec2 or len(vec1) != len(vec2):
            return 0.0
        dot = sum(a * b for a, b in zip(vec1, vec2))
        return max(0.0, min(1.0, dot))


class VectorMemoryStore:
    """
    Multi-session Vector Memory Store with semantic search, entity tracking,
    and conversational context enrichment.
    """
    def __init__(self, vector_dim: int = 128):
        self.embedding_engine = VectorEmbeddingEngine(dimension=vector_dim)
        self.entries: Dict[str, List[MemoryEntry]] = {}  # session_id -> list of entries
        self.profiles: Dict[str, SessionFactProfile] = {}  # session_id -> profile
        self.global_profile = SessionFactProfile()

    def _get_or_create_profile(self, session_id: str) -> SessionFactProfile:
        if session_id not in self.profiles:
            self.profiles[session_id] = SessionFactProfile()
        return self.profiles[session_id]

    def extract_entities_and_update_facts(self, text: str, role: str, session_id: str) -> Dict[str, Any]:
        """
        Extracts key identity, technical, and domain facts from text and updates session profile.
        """
        extracted = {}
        profile = self._get_or_create_profile(session_id)
        text_clean = text.strip()
        text_lower = text_clean.lower()

        # 1. User Name Extraction (e.g. "my name is Rudra", "i am rudra kankotiya", "call me Rudra")
        if role == "user":
            name_patterns = [
                r'\b(?:my name is|i am|i\'m|this is|call me)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?)\b',
                r'\bname:\s*([A-Za-z]+(?:\s+[A-Za-z]+)?)\b'
            ]
            for pat in name_patterns:
                match = re.search(pat, text_clean, re.IGNORECASE)
                if match:
                    raw_name = match.group(1).strip()
                    # Filter out non-names like "happy", "looking for", "a developer"
                    if raw_name.lower() not in ["a", "the", "looking", "here", "ready", "trying", "wondering", "asking", "sorry"]:
                        formatted_name = raw_name.title()
                        profile.user_name = formatted_name
                        self.global_profile.user_name = formatted_name
                        extracted["user_name"] = formatted_name
                        logger.info(f"VectorMemory: Extracted and indexed user_name='{formatted_name}' for session '{session_id}'")
                        break

            # 2. Location Extraction (e.g. "i live in London", "weather in Tokyo")
            loc_patterns = [
                r'\b(?:i live in|i am in|i\'m in|located in|weather in|temperature in|forecast for)\s+([A-Za-z\s]+?)(?:\.|\?|,|$)',
            ]
            for pat in loc_patterns:
                match = re.search(pat, text_clean, re.IGNORECASE)
                if match:
                    loc = match.group(1).strip().title()
                    if loc and len(loc) > 2 and loc.lower() not in ["the", "this", "that"]:
                        profile.user_location = loc
                        self.global_profile.user_location = loc
                        extracted["user_location"] = loc
                        break

        # 3. Code Snippet Extraction
        code_blocks = re.findall(r'```([a-zA-Z0-9_+-]*)\n([\s\S]*?)```', text)
        if code_blocks:
            lang = code_blocks[-1][0] or "python"
            code = code_blocks[-1][1].strip()
            profile.active_programming_language = lang
            profile.last_generated_code = code
            extracted["programming_language"] = lang
            extracted["code_snippet_present"] = True

        # 4. Research Paper Extraction
        paper_matches = re.findall(r'(?:###\s*\d+\.\s*\[|^\d+\.\s*\*\*|Title:\s*)([^\]\*\n]+)', text, re.MULTILINE)
        if paper_matches:
            papers = [p.strip() for p in paper_matches[-5:]]
            profile.last_researched_papers = papers
            extracted["researched_papers"] = papers

        return extracted

    def add_memory(
        self,
        session_id: Optional[str],
        role: str,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> MemoryEntry:
        """
        Vectorizes and stores a message or fact in memory.
        """
        sid = session_id or "default-session"
        if sid not in self.entries:
            self.entries[sid] = []

        entities = self.extract_entities_and_update_facts(text, role, sid)
        vector = self.embedding_engine.embed(text)

        entry_id = f"mem-{sid}-{len(self.entries[sid])}-{int(time.time()*1000)}"
        entry = MemoryEntry(
            id=entry_id,
            session_id=sid,
            role=role,
            text=text,
            vector=vector,
            entities=entities,
            timestamp=time.time(),
            metadata=metadata or {}
        )

        self.entries[sid].append(entry)
        return entry

    def ingest_history_if_needed(self, session_id: Optional[str], history: Optional[List[Dict[str, Any]]]):
        """
        Ensures all turns in conversation history are vectorized and present in the memory store.
        """
        if not history:
            return

        sid = session_id or "default-session"
        existing_texts = set(e.text.strip() for e in self.entries.get(sid, []))

        for msg in history:
            role = msg.get("role") or msg.get("sender") or "user"
            content = (msg.get("content") or msg.get("text") or "").strip()
            if content and content not in existing_texts:
                self.add_memory(sid, role, content)
                existing_texts.add(content)

    def search_similar(
        self,
        query: str,
        session_id: Optional[str] = None,
        top_k: int = 4,
        min_score: float = 0.15
    ) -> List[Tuple[MemoryEntry, float]]:
        """
        Performs vector cosine similarity search over stored memories for the session.
        Returns top-k matching memory entries with similarity scores.
        """
        sid = session_id or "default-session"
        session_entries = self.entries.get(sid, [])
        if not session_entries:
            return []

        query_vec = self.embedding_engine.embed(query)
        scored: List[Tuple[MemoryEntry, float]] = []

        for entry in session_entries:
            score = self.embedding_engine.cosine_similarity(query_vec, entry.vector)
            
            # Boost score if query shares exact entities with entry
            profile = self.get_profile(sid)
            if profile.user_name and profile.user_name.lower() in entry.text.lower() and any(w in query.lower() for w in ["name", "who", "i am", "am i", "me"]):
                score = max(score, 0.95)

            if score >= min_score:
                scored.append((entry, score))

        # Sort descending by similarity score
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def get_profile(self, session_id: Optional[str] = None) -> SessionFactProfile:
        """Returns structured fact profile for the session (with global fallback)."""
        sid = session_id or "default-session"
        profile = self.profiles.get(sid)
        if not profile:
            return self.global_profile
        
        # Merge global profile defaults if session-specific is empty
        if not profile.user_name and self.global_profile.user_name:
            profile.user_name = self.global_profile.user_name
        if not profile.user_location and self.global_profile.user_location:
            profile.user_location = self.global_profile.user_location
        return profile

    def get_context_briefing(self, query: str, session_id: Optional[str] = None, top_k: int = 4) -> Dict[str, Any]:
        """
        Generates a comprehensive context payload containing:
        - Structured facts (User name, location, active code, etc.)
        - Top semantically relevant vector memories
        - Formatted memory summary string for prompt injection
        """
        sid = session_id or "default-session"
        profile = self.get_profile(sid)
        similar_memories = self.search_similar(query, session_id=sid, top_k=top_k)

        fact_items = []
        if profile.user_name:
            fact_items.append(f"• User's Name: {profile.user_name}")
        if profile.user_location:
            fact_items.append(f"• User's Location: {profile.user_location}")
        if profile.active_programming_language:
            fact_items.append(f"• Active Code Language: {profile.active_programming_language}")
        if profile.last_researched_papers:
            fact_items.append(f"• Recent Papers: {', '.join(profile.last_researched_papers[:3])}")

        memory_lines = []
        for entry, score in similar_memories:
            role_label = "User" if entry.role == "user" else "Assistant"
            snippet = entry.text[:220].replace('\n', ' ')
            memory_lines.append(f"- [{role_label} | rel={score:.2f}]: {snippet}")

        formatted_context = ""
        if fact_items:
            formatted_context += "### 🧠 KNOWN USER FACTS:\n" + "\n".join(fact_items) + "\n\n"
        if memory_lines:
            formatted_context += "### 🔍 RELEVANT VECTOR MEMORIES:\n" + "\n".join(memory_lines) + "\n"

        return {
            "profile": profile,
            "facts": fact_items,
            "similar_memories": similar_memories,
            "formatted_context": formatted_context.strip(),
            "user_name": profile.user_name,
            "user_location": profile.user_location,
            "last_code": profile.last_generated_code,
            "last_lang": profile.active_programming_language
        }


# Global singleton Vector Memory Store instance
global_vector_memory = VectorMemoryStore()
