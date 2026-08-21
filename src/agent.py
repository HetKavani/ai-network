"""
A2A Agent implementation for the Paper Search Agent.
Defines the A2A AgentCard and implements the PaperSearchAgentExecutor for handling A2A task lifecycles.

A2A PROTOCOL OVERVIEW:
- Agent Card: A standardized JSON manifest (served at /.well-known/agent-card.json) describing the
  agent's metadata, skills, capabilities, and interface requirements.
- AgentExecutor: The core execution handler that processes incoming task requests.
- EventQueue: Asynchronous queue where the executor emits task status events (e.g. SUBMITTED -> WORKING -> COMPLETED)
  and artifact events (delivering structured data payloads to calling orchestrators).
- Artifact: Structured data container (e.g. JSON, PDF, image) produced during task execution.
"""

import json
import re
import logging
from typing import Optional

from a2a.types import (
    AgentCard,
    AgentCapabilities,
    AgentSkill,
    AgentInterface,
    Task,
    TaskStatusUpdateEvent,
    TaskArtifactUpdateEvent,
    TaskStatus,
    TaskState,
    Artifact,
    Part
)
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue

from src.models import SearchRequestParams, PaperSearchResult
from src.search_service import search_papers

logger = logging.getLogger("paper_search_agent.agent")


def build_agent_card(host_url: str = "http://localhost:8000") -> AgentCard:
    """
    Constructs the official A2A Agent Card for discovery.
    
    Capabilities: 'paper-search', 'citation-lookup', 'topic-research'
    Exposed at: /.well-known/agent-card.json and /.well-known/agent.json
    """
    return AgentCard(
        name="paper-search-agent",
        description=(
            "A2A-compliant specialist agent for academic paper discovery, citation ranking, "
            "and AI abstract summarization using Semantic Scholar and arXiv APIs."
        ),
        version="1.0.0",
        capabilities=AgentCapabilities(
            streaming=False,
            push_notifications=False
        ),
        supported_interfaces=[
            AgentInterface(
                protocol_binding="JSONRPC",
                url=f"{host_url}/rpc"
            ),
            AgentInterface(
                protocol_binding="HTTP_JSON",
                url=f"{host_url}"
            )
        ],
        skills=[
            AgentSkill(
                id="paper-search",
                name="Paper Search",
                description="Search academic papers by topic with citation count ranking or recent preprint filtering.",
                tags=["paper-search", "citation-lookup", "topic-research"]
            ),
            AgentSkill(
                id="citation-lookup",
                name="Citation Lookup",
                description="Rank papers by citation count descending to identify seminal and highly influential works.",
                tags=["citation-lookup", "famous-papers"]
            ),
            AgentSkill(
                id="topic-research",
                name="Topic Research",
                description="Fetch the latest preprints and publication papers on a specific research topic from arXiv.",
                tags=["topic-research", "recent-papers"]
            )
        ]
    )


def parse_prompt_to_params(user_input: str, metadata: Optional[dict] = None) -> SearchRequestParams:
    """
    Parses natural language prompt and optional metadata into structured SearchRequestParams.
    
    Examples:
    - "famous papers on quantum computing" -> query="quantum computing", mode="famous"
    - "recent papers on LLM alignment limit 3" -> query="LLM alignment", mode="recent", limit=3
    - "papers by Attention Is All You Need authors" -> query="Attention Is All You Need", mode="famous"
    """
    # 1. Check if metadata explicitly provides structured params
    if metadata:
        query = metadata.get("query") or metadata.get("topic")
        mode = metadata.get("mode", "famous")
        limit = metadata.get("limit", 5)
        author = metadata.get("author")
        paper_title = metadata.get("paper_title")

        if query:
            if mode not in ["famous", "recent", "author", "info"]:
                mode = "famous"
            return SearchRequestParams(
                query=query,
                mode=mode,
                limit=int(limit),
                author=author,
                paper_title=paper_title
            )

    # 2. Parse natural language prompt
    text = user_input.strip()
    
    # Detect mode
    mode = "famous"
    if re.search(r'\b(recent|latest|new|newest|preprint|preprints)\b', text, re.IGNORECASE):
        mode = "recent"

    # Detect limit (e.g. "top 10", "limit 3", "5 papers")
    limit = 5
    limit_match = re.search(r'\b(?:limit|top|first|\b)\s*(\d+)\s*(?:papers|results)?\b', text, re.IGNORECASE)
    if limit_match:
        val = int(limit_match.group(1))
        if 1 <= val <= 50:
            limit = val

    # Clean query keywords
    cleaned_query = text
    patterns_to_remove = [
        r'^\s*(please\s+)?(find|search|show|get|give\s+me|fetch)\s+',
        r'\b(famous|most cited|top cited|recent|latest|newest|new)\s+papers\s+on\b',
        r'\b(famous|most cited|top cited|recent|latest|newest|new)\s+papers\s+about\b',
        r'\b(famous|most cited|top cited|recent|latest|newest|new)\s+papers\s+by\b',
        r'\b(papers|info|information)\s+on\b',
        r'\b(papers|info|information)\s+about\b',
        r'\blimit\s+\d+\b',
        r'\btop\s+\d+\b'
    ]

    for pat in patterns_to_remove:
        cleaned_query = re.sub(pat, '', cleaned_query, flags=re.IGNORECASE).strip()

    if not cleaned_query:
        cleaned_query = user_input  # Fallback to original text if regex cleaned everything

    return SearchRequestParams(
        query=cleaned_query,
        mode=mode,
        limit=limit
    )


class PaperSearchAgentExecutor(AgentExecutor):
    """
    A2A Agent Executor responsible for processing incoming task requests.
    
    A2A TASK LIFECYCLE MANAGEMENT:
    1. Reads incoming user prompt from RequestContext.
    2. Emits TaskStatusUpdateEvent -> TASK_STATE_WORKING to signal execution has started.
    3. Runs paper search and LLM abstract summarization.
    4. Constructs an A2A Artifact containing structured JSON payload.
    5. Emits TaskArtifactUpdateEvent -> delivers artifact to caller.
    6. Emits TaskStatusUpdateEvent -> TASK_STATE_COMPLETED (or TASK_STATE_FAILED).
    """

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        """Executes an A2A paper search task."""
        task_id = context.task_id or "default-task-id"
        logger.info(f"Starting execution for A2A Task ID: {task_id}")

        # Step 1: Enqueue the initial Task object (REQUIRED by A2A Protocol before events)
        initial_task = Task(
            id=task_id,
            context_id=context.context_id,
            status=TaskStatus(state=TaskState.TASK_STATE_WORKING)
        )
        await event_queue.enqueue_event(initial_task)

        try:
            # Step 2: Extract prompt text and metadata from context
            user_prompt = context.get_user_input()
            metadata = context.metadata
            logger.info(f"Task {task_id} User Prompt: '{user_prompt}'")

            # Parse query parameters
            search_params = parse_prompt_to_params(user_prompt, metadata)
            logger.info(f"Parsed params: query='{search_params.query}', mode='{search_params.mode}', limit={search_params.limit}")

            # Step 3: Perform paper search & LLM summarization
            search_result: PaperSearchResult = await search_papers(search_params)

            # Convert result to JSON string for the A2A Artifact payload
            json_payload = search_result.model_dump_json(indent=2)

            # Step 4: Construct A2A Artifact
            # A2A Artifacts allow agents to return structured programmatic data (JSON, files, images)
            # rather than plain unparsed chat strings.
            artifact = Artifact(
                artifact_id=f"art-{task_id}",
                name="paper_search_results",
                description=f"Structured paper search results for '{search_params.query}' ({search_params.mode} mode)",
                parts=[
                    Part(
                        media_type="application/json",
                        text=json_payload
                    )
                ]
            )

            # Step 5: Emit TaskArtifactUpdateEvent to deliver data payload
            await event_queue.enqueue_event(
                TaskArtifactUpdateEvent(
                    task_id=task_id,
                    artifact=artifact
                )
            )

            # Step 6: Transition task to COMPLETED or FAILED based on search outcome
            if search_result.error and search_result.total_found == 0:
                logger.warning(f"Task {task_id} failed with error: {search_result.error}")
                await event_queue.enqueue_event(
                    TaskStatusUpdateEvent(
                        task_id=task_id,
                        status=TaskStatus(state=TaskState.TASK_STATE_FAILED)
                    )
                )
            else:
                logger.info(f"Task {task_id} successfully completed. Found {search_result.total_found} papers.")
                await event_queue.enqueue_event(
                    TaskStatusUpdateEvent(
                        task_id=task_id,
                        status=TaskStatus(state=TaskState.TASK_STATE_COMPLETED)
                    )
                )

        except Exception as exc:
            logger.exception(f"Unhandled error during task {task_id} execution: {exc}")
            # Ensure task transitions to FAILED state if an unexpected error occurs
            await event_queue.enqueue_event(
                TaskStatusUpdateEvent(
                    task_id=task_id,
                    status=TaskStatus(state=TaskState.TASK_STATE_FAILED)
                )
            )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        """Handles A2A Task Cancellation request."""
        task_id = context.task_id or "default-task-id"
        logger.info(f"Cancelling A2A Task ID: {task_id}")
        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=task_id,
                status=TaskStatus(state=TaskState.TASK_STATE_CANCELED)
            )
        )
