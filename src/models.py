"""
Pydantic data models for the Paper Search Agent.
Includes data models for individual papers, search parameters, and structured result payload.
"""

from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class Paper(BaseModel):
    """Represents a single academic paper's metadata and AI summary."""
    title: str = Field(..., description="Full title of the paper")
    authors: List[str] = Field(default_factory=list, description="List of author names")
    year: Optional[int] = Field(None, description="Publication year")
    citation_count: Optional[int] = Field(None, description="Total citation count, if available")
    venue: Optional[str] = Field(None, description="Publication venue, journal, or conference name")
    url: str = Field(..., description="Canonical paper URL (Semantic Scholar link, arXiv link, or DOI)")
    abstract: Optional[str] = Field(None, description="Original abstract snippet")
    summary: str = Field(..., description="2-3 sentence AI-generated summary of the abstract")
    source: str = Field(..., description="Data source origin ('Semantic Scholar' or 'arXiv')")


class SearchRequestParams(BaseModel):
    """Parameters parsed from natural language prompt or structured A2A task input."""
    query: str = Field(..., description="Topic, search query, or keywords")
    mode: Literal["famous", "recent", "author", "info"] = Field(
        "famous", 
        description="Search mode: 'famous' (citation count descending) or 'recent' (publication date descending)"
    )
    limit: int = Field(5, ge=1, le=50, description="Maximum number of paper results to return")
    author: Optional[str] = Field(None, description="Specific author name filter, if requested")
    paper_title: Optional[str] = Field(None, description="Specific paper title for direct info lookup")


class PaperSearchResult(BaseModel):
    """Structured response payload included in the A2A Artifact."""
    query: str = Field(..., description="The query string executed")
    mode: str = Field(..., description="The search mode applied ('famous', 'recent', etc.)")
    total_found: int = Field(..., description="Number of papers returned")
    papers: List[Paper] = Field(default_factory=list, description="List of paper objects")
    error: Optional[str] = Field(None, description="Error message if paper search or API call failed gracefully")
