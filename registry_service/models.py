"""
Database models and Pydantic schemas for the Dynamic Agent Registry Service.
"""

import uuid
from datetime import datetime, timezone
from typing import List, Optional, Any, Dict
from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, relationship
from pydantic import BaseModel, ConfigDict, Field

Base = declarative_base()

def utc_now() -> datetime:
    """Store UTC without an offset to match the existing DateTime columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AgentDB(Base):
    """SQLAlchemy model for registered A2A agents."""
    __tablename__ = "agents"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    url = Column(String(512), unique=True, nullable=False, index=True)
    status = Column(String(50), nullable=False, default="HEALTHY")
    agent_card = Column(Text, nullable=False)  # Serialized JSON string of Agent Card
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
    last_seen = Column(DateTime, default=utc_now)

    # Relationship to capabilities
    capabilities = relationship("CapabilityDB", back_populates="agent", cascade="all, delete-orphan")


class CapabilityDB(Base):
    """SQLAlchemy model for agent capabilities / skills."""
    __tablename__ = "agent_capabilities"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    agent_id = Column(String(36), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)
    capability = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)

    agent = relationship("AgentDB", back_populates="capabilities")


# --- Pydantic Schemas ---

class RegisterRequest(BaseModel):
    """Request payload for agent registration. Only URL is required."""
    url: str = Field(..., description="Base URL of the A2A agent (e.g. http://paper-search-agent:8000)")


class CapabilityResponse(BaseModel):
    capability: str
    description: Optional[str] = None


class AgentResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    url: str
    status: str
    agent_card: Dict[str, Any]
    capabilities: List[CapabilityResponse]
    created_at: datetime
    updated_at: datetime
    last_seen: datetime

    model_config = ConfigDict(from_attributes=True)


class DiscoveryResponse(BaseModel):
    capability: str
    agents: List[AgentResponse]
    urls: List[str]
