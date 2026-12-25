"""
A2A Client module for the Personal Orchestrator Agent.
Handles communication with specialist agents using the official a2a-sdk client components with multi-turn context support.

CLIENT-SIDE A2A PROTOCOL FLOW:
1. Agent Card Resolution: A2ACardResolver fetches the target agent's Agent Card manifest
   from GET /.well-known/agent-card.json to inspect capabilities and supported interfaces.
2. Transport Selection: create_client() matches supported interfaces (JSON-RPC / HTTP+JSON)
   and initializes an active A2A client transport.
3. SendMessageRequest Construction: Builds standard A2A message request containing user intent & conversational context.
4. Task Lifecycle Polling & Streaming: Sends message, streams task state transitions
   (SUBMITTED -> WORKING -> COMPLETED/FAILED), and retrieves output Artifact payloads.
"""

import json
import uuid
import logging
import httpx
from typing import Dict, Any, Tuple, List, Optional

from a2a.client import A2ACardResolver, create_client, ClientConfig
from a2a.types import Message, Part, Role, SendMessageRequest, AgentCard

from orchestrator.intent_parser import ParsedIntent
from orchestrator.context_manager import extract_context, format_context_for_agent

logger = logging.getLogger("orchestrator.a2a_client")


async def delegate_task_to_agent(
    agent_base_url: str, 
    parsed_intent: ParsedIntent,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
    timeout_seconds: float = 35.0,
    session_id: Optional[str] = None
) -> Tuple[str, List[str], Dict[str, Any]]:
    """
    Delegates a task to a specialist A2A agent with multi-turn conversational context.
    
    Args:
        agent_base_url: Base URL of target specialist agent (e.g. 'http://127.0.0.1:8000')
        parsed_intent: ParsedIntent object containing topic, mode, limit, capability
        conversation_history: Optional previous conversation turns for context
        timeout_seconds: HTTP client timeout
        session_id: Optional session identifier used to scope vector memory context
        
    Returns:
        Tuple of (final_task_state: str, state_transitions: List[str], artifact_data: Dict[str, Any])
    """
    state_transitions: List[str] = []
    final_state = "UNKNOWN"
    artifact_data: Dict[str, Any] = {}

    async with httpx.AsyncClient(timeout=timeout_seconds, follow_redirects=True) as httpx_client:
        # Step 1: Resolve Agent Card using A2ACardResolver
        logger.info(f"Resolving A2A Agent Card from {agent_base_url}...")
        try:
            resolver = A2ACardResolver(httpx_client=httpx_client, base_url=agent_base_url)
            agent_card: AgentCard = await resolver.get_agent_card()
            logger.info(f"Successfully resolved Agent Card for '{agent_card.name}' (v{agent_card.version})")
        except Exception as err:
            logger.error(f"Failed to resolve Agent Card at {agent_base_url}: {err}")
            return "FAILED", ["FAILED_CARD_RESOLUTION"], {
                "error": f"Specialist agent at {agent_base_url} is unreachable or invalid Agent Card."
            }

        # Step 2: Initialize A2A Client via create_client
        try:
            config = ClientConfig(httpx_client=httpx_client)
            client = await create_client(agent_card, client_config=config)
        except Exception as err:
            logger.error(f"Failed to create A2A Client for agent '{agent_card.name}': {err}")
            return "FAILED", ["FAILED_CLIENT_CREATION"], {
                "error": f"Failed to initialize A2A transport for agent at {agent_base_url}: {str(err)}"
            }

        # Step 3: Construct A2A SendMessageRequest
        context = extract_context(conversation_history, session_id=session_id)
        
        # Build prompt text with topic or contextualized instructions
        if parsed_intent.mode == "coding" or "weather" in parsed_intent.capability or "code" in parsed_intent.capability or "algorithm" in parsed_intent.capability:
            base_prompt = parsed_intent.topic if parsed_intent.topic else parsed_intent.raw_prompt
            prompt_text = format_context_for_agent(base_prompt, context)
        else:
            prompt_text = f"{parsed_intent.mode} papers on {parsed_intent.topic} limit {parsed_intent.limit}"
            if context.turns_count > 0:
                prompt_text = format_context_for_agent(prompt_text, context)

        message_id = f"msg-orch-{uuid.uuid4().hex[:8]}"

        request = SendMessageRequest(
            message=Message(
                message_id=message_id,
                role=Role.ROLE_USER,
                parts=[Part(text=prompt_text)]
            )
        )

        logger.info(f"Sending A2A SendMessageRequest to {agent_card.name}: '{prompt_text[:120]}...'")

        # Step 4: Stream/Await Task Response from Specialist Agent
        try:
            async for response in client.send_message(request):
                if hasattr(response, "task") and response.task:
                    task = response.task
                    current_state = task.status.state if hasattr(task.status, "state") else str(task.status)
                    
                    if isinstance(current_state, int):
                        from a2a.types import TaskState
                        state_name = TaskState.Name(current_state)
                    else:
                        state_name = str(current_state)

                    if not state_transitions or state_transitions[-1] != state_name:
                        state_transitions.append(state_name)
                        logger.info(f"A2A Task [{task.id}] Lifecycle State -> {state_name}")

                    final_state = state_name

                    # Extract Artifact payloads if present
                    if hasattr(task, "artifacts") and task.artifacts:
                        for artifact in task.artifacts:
                            for part in artifact.parts:
                                if getattr(part, "media_type", "") == "application/json" and getattr(part, "text", ""):
                                    try:
                                        artifact_data = json.loads(part.text)
                                        logger.info(f"Extracted A2A Artifact JSON successfully.")
                                    except json.JSONDecodeError as json_err:
                                        logger.warning(f"Failed to parse artifact JSON: {json_err}")

        except Exception as exec_err:
            logger.error(f"Error during A2A task delegation to {agent_base_url}: {exec_err}")
            state_transitions.append("TASK_ERROR")
            return "FAILED", state_transitions, {
                "error": f"Specialist agent execution failed or timed out: {str(exec_err)}"
            }

        return final_state, state_transitions, artifact_data
