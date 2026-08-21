"""
Search service module integrating Semantic Scholar Graph API and arXiv API.
Handles API requests, rate limiting, error recovery, sorting, and paper metadata extraction.
"""

import httpx
import logging
import xml.etree.ElementTree as ET
from typing import List, Optional
from datetime import datetime

from src.models import Paper, SearchRequestParams, PaperSearchResult
from src.llm_summarizer import summarize_abstract

logger = logging.getLogger("paper_search_agent.search_service")

SEMANTIC_SCHOLAR_SEARCH_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
ARXIV_API_URL = "https://export.arxiv.org/api/query"


async def search_semantic_scholar(
    query: str, 
    limit: int = 5, 
    sort_by_citations: bool = True
) -> List[dict]:
    """
    Search Semantic Scholar Graph API.
    Request fields: title, abstract, year, authors, citationCount, url, venue
    """
    # Fetch a slightly larger batch to allow sorting and filtering out empty entries
    fetch_limit = min(limit * 3, 50)
    params = {
        "query": query,
        "limit": fetch_limit,
        "fields": "title,abstract,year,authors,citationCount,url,venue,externalIds"
    }

    headers = {
        "User-Agent": "PaperSearchAgent/1.0 (A2A Protocol Specialist Agent)"
    }

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.get(SEMANTIC_SCHOLAR_SEARCH_URL, params=params, headers=headers)
            
            if response.status_code == 429:
                logger.warning("Semantic Scholar API rate limit hit (HTTP 429).")
                raise RuntimeError("Semantic Scholar API rate limit encountered. Please try again in a few seconds.")
            
            if response.status_code != 200:
                logger.error(f"Semantic Scholar API HTTP error {response.status_code}: {response.text}")
                raise RuntimeError(f"Semantic Scholar API error (HTTP {response.status_code}).")

            data = response.json()
            raw_papers = data.get("data", [])

            processed = []
            for item in raw_papers:
                title = item.get("title")
                if not title:
                    continue
                
                authors = [a.get("name", "") for a in item.get("authors", []) if a.get("name")]
                year = item.get("year")
                citation_count = item.get("citationCount") or 0
                venue = item.get("venue") or ""
                url = item.get("url")
                if not url:
                    ext_ids = item.get("externalIds") or {}
                    if ext_ids.get("DOI"):
                        url = f"https://doi.org/{ext_ids['DOI']}"
                    elif ext_ids.get("ArXiv"):
                        url = f"https://arxiv.org/abs/{ext_ids['ArXiv']}"
                    else:
                        url = f"https://www.semanticscholar.org/paper/{item.get('paperId', '')}"

                abstract = item.get("abstract") or ""

                processed.append({
                    "title": title,
                    "authors": authors,
                    "year": year,
                    "citation_count": citation_count,
                    "venue": venue,
                    "url": url,
                    "abstract": abstract,
                    "source": "Semantic Scholar"
                })

            if sort_by_citations:
                processed.sort(key=lambda x: x["citation_count"], reverse=True)
            else:
                processed.sort(key=lambda x: (x["year"] or 0), reverse=True)

            return processed[:limit]

    except httpx.TimeoutException:
        logger.error("Semantic Scholar API timeout.")
        raise RuntimeError("Semantic Scholar API connection timed out.")
    except Exception as e:
        logger.error(f"Error querying Semantic Scholar: {e}")
        raise


async def search_arxiv(query: str, limit: int = 5) -> List[dict]:
    """
    Search arXiv API for recent papers and preprints.
    Parses Atom XML feed.
    """
    # Clean query for arXiv search syntax
    clean_query = query.replace('"', '').strip()
    arxiv_query = f"all:{clean_query}"
    
    params = {
        "search_query": arxiv_query,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
        "max_results": limit
    }

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            response = await client.get(ARXIV_API_URL, params=params)
            
            if response.status_code != 200:
                logger.error(f"arXiv API HTTP error {response.status_code}")
                raise RuntimeError(f"arXiv API error (HTTP {response.status_code}).")

            # Atom XML namespaces
            ns = {
                'atom': 'http://www.w3.org/2005/Atom',
                'arxiv': 'http://arxiv.org/schemas/atom'
            }

            root = ET.fromstring(response.text)
            processed = []

            for entry in root.findall('atom:entry', ns):
                title_elem = entry.find('atom:title', ns)
                title = title_elem.text.strip().replace('\n', ' ') if title_elem is not None and title_elem.text else "Untitled"
                
                abstract_elem = entry.find('atom:summary', ns)
                abstract = abstract_elem.text.strip().replace('\n', ' ') if abstract_elem is not None and abstract_elem.text else ""

                published_elem = entry.find('atom:published', ns)
                published_str = published_elem.text if published_elem is not None else ""
                year = None
                if published_str:
                    try:
                        year = datetime.strptime(published_str[:10], "%Y-%m-%d").year
                    except ValueError:
                        pass

                authors = []
                for author_elem in entry.findall('atom:author', ns):
                    name_elem = author_elem.find('atom:name', ns)
                    if name_elem is not None and name_elem.text:
                        authors.append(name_elem.text.strip())

                id_elem = entry.find('atom:id', ns)
                url = id_elem.text.strip() if id_elem is not None and id_elem.text else f"https://arxiv.org/abs/{title}"

                processed.append({
                    "title": title,
                    "authors": authors,
                    "year": year,
                    "citation_count": None,  # arXiv API does not track citation counts
                    "venue": "arXiv Preprint",
                    "url": url,
                    "abstract": abstract,
                    "source": "arXiv"
                })

            return processed

    except httpx.TimeoutException:
        logger.error("arXiv API timeout.")
        raise RuntimeError("arXiv API connection timed out.")
    except Exception as e:
        logger.error(f"Error querying arXiv API: {e}")
        raise


async def search_papers(params: SearchRequestParams) -> PaperSearchResult:
    """
    High-level orchestrator for paper search.
    Executes search according to mode ('famous' vs 'recent'), generates LLM summaries,
    and returns a PaperSearchResult.
    """
    raw_results = []
    error_msg: Optional[str] = None

    try:
        if params.mode == "recent":
            # For recent papers, prefer arXiv API (has immediate same-day preprints)
            try:
                raw_results = await search_arxiv(params.query, limit=params.limit)
            except Exception as arxiv_err:
                logger.warning(f"arXiv search failed: {arxiv_err}. Falling back to Semantic Scholar by year...")
                raw_results = await search_semantic_scholar(
                    params.query, 
                    limit=params.limit, 
                    sort_by_citations=False
                )
        else:
            # Default / 'famous' mode -> Semantic Scholar sorted by citations descending
            try:
                raw_results = await search_semantic_scholar(
                    params.query, 
                    limit=params.limit, 
                    sort_by_citations=True
                )
            except Exception as ss_err:
                logger.warning(f"Semantic Scholar search failed: {ss_err}. Attempting arXiv fallback...")
                raw_results = await search_arxiv(params.query, limit=params.limit)

    except Exception as general_err:
        error_msg = f"Failed to retrieve papers: {str(general_err)}"
        logger.error(f"Paper search failed for query '{params.query}': {general_err}")

    # Build paper models and generate summaries
    paper_objects: List[Paper] = []
    for item in raw_results:
        # Generate 2-3 sentence AI summary of abstract
        summary = await summarize_abstract(item["abstract"], item["title"])

        paper = Paper(
            title=item["title"],
            authors=item["authors"],
            year=item["year"],
            citation_count=item["citation_count"],
            venue=item["venue"],
            url=item["url"],
            abstract=item["abstract"][:300] + "..." if item["abstract"] else None,
            summary=summary,
            source=item["source"]
        )
        paper_objects.append(paper)

    return PaperSearchResult(
        query=params.query,
        mode=params.mode,
        total_found=len(paper_objects),
        papers=paper_objects,
        error=error_msg
    )
