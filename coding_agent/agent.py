"""
A2A Coding Specialist Agent implementation.
Defines the AgentCard for coding-specialist-agent and implements CodingAgentExecutor.

A2A PROTOCOL COMPLIANCE:
- Agent Card exposed at /.well-known/agent-card.json and /.well-known/agent.json
- Capabilities: code-generation, code-debugging, code-review, code-explanation, algorithm-analysis
- Task Lifecycle: Enqueues initial Task object -> TASK_STATE_WORKING -> emits Artifact -> TASK_STATE_COMPLETED
"""

import os
import re
import json
import asyncio
import logging
from typing import Optional, List, Tuple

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

from coding_agent.models import CodingTaskResult, CodeIssue, TestResult, ComplexityInfo
from coding_agent.tools.code_executor import execute_python_code_safely
from coding_agent.tools.code_analyzer import analyze_code_structure
from coding_agent.prompts import (
    CODE_DEBUGGING_PROMPT,
    CODE_GENERATION_PROMPT,
    CODE_REVIEW_PROMPT,
    CODE_EXPLANATION_PROMPT,
    ALGORITHM_ANALYSIS_PROMPT,
    SYSTEM_CODING_INSTRUCTIONS
)

logger = logging.getLogger("coding_agent.agent")


def build_coding_agent_card(host_url: str = "http://localhost:8002") -> AgentCard:
    """
    Constructs the official A2A Agent Card for the Coding Specialist Agent.
    """
    return AgentCard(
        name="coding-specialist-agent",
        description=(
            "AI specialist for software development, debugging, code review, "
            "code generation, and algorithm analysis."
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
                id="code-generation",
                name="Code Generation",
                description="Generate clean, efficient code implementations in Python, C++, Java, etc.",
                tags=["code-generation", "software-development"]
            ),
            AgentSkill(
                id="code-debugging",
                name="Code Debugging",
                description="Analyze and fix bugs, syntax errors, and logic flaws in code snippets.",
                tags=["code-debugging", "bug-fix"]
            ),
            AgentSkill(
                id="code-review",
                name="Code Review",
                description="Perform comprehensive code reviews for bugs, security vulnerabilities, and code quality.",
                tags=["code-review", "code-quality"]
            ),
            AgentSkill(
                id="code-explanation",
                name="Code Explanation",
                description="Explain algorithms, data structures, and code logic step-by-step.",
                tags=["code-explanation", "code-walkthrough"]
            ),
            AgentSkill(
                id="algorithm-analysis",
                name="Algorithm Analysis",
                description="Analyze time and space complexity using Big-O notation.",
                tags=["algorithm-analysis", "complexity-analysis"]
            )
        ]
    )


FOLLOW_UP_MARKER = "CURRENT USER FOLLOW-UP REQUEST:"


def extract_current_request(user_prompt: str) -> str:
    """Returns the latest user request when wrapped with conversation context."""
    if FOLLOW_UP_MARKER in user_prompt:
        return user_prompt.rsplit(FOLLOW_UP_MARKER, 1)[1].strip()
    return user_prompt


def detect_task_category(user_prompt: str) -> str:
    """Detects primary category of coding request."""
    text = extract_current_request(user_prompt).lower()
    if re.search(r'\b(debug|fix|bug|broken|wrong|error|correct|issue)\b', text):
        return "code-debugging"
    elif re.search(r'\b(write|create|implement|build|code|generate|solution)\b', text):
        return "code-generation"
    elif re.search(r'\b(review|check|audit|inspect|quality|vulnerabilit)\b', text):
        return "code-review"
    elif re.search(r'\b(explain|how|walkthrough|understand|what does)\b', text):
        return "code-explanation"
    elif re.search(r'\b(complexity|time complexity|space complexity|big-o|big o|algorithm)\b', text):
        return "algorithm-analysis"
    return "code-generation"


def _match_programming_language(text: str) -> Optional[str]:
    """Matches an explicit programming language mention using safe boundaries."""
    lowered = text.lower()
    if re.search(r'(?<!\w)c\+\+(?!\w)|\bcpp\b', lowered):
        return "cpp"
    if re.search(r'\bpython\b|\bpy\b', lowered):
        return "python"
    if re.search(r'\bjava\b', lowered) and not re.search(r'\bjavascript\b', lowered):
        return "java"
    if re.search(r'\bjavascript\b|\bjs\b|\btypescript\b', lowered):
        return "javascript"
    if re.search(r'\bgolang\b|\bgo language\b', lowered):
        return "go"
    return None


def detect_programming_language(user_prompt: str) -> str:
    """Detects programming language from the current request before falling back to context."""
    current_request = extract_current_request(user_prompt)
    detected = _match_programming_language(current_request)
    if detected:
        return detected
    if current_request != user_prompt:
        detected = _match_programming_language(user_prompt)
        if detected:
            return detected
    return "python"


async def query_llm_for_coding_task(prompt: str, system_instruction: str) -> Optional[dict]:
    """
    Queries Gemini API using GEMINI_API_KEY for coding task reasoning.
    Returns parsed JSON dictionary or None if LLM key is absent/fails.
    """
    gemini_key = os.getenv("GEMINI_API_KEY")
    if not gemini_key or not gemini_key.strip():
        logger.warning("GEMINI_API_KEY not configured. Using rule-based coding fallback.")
        return None

    full_prompt = f"{system_instruction}\n\nUSER REQUEST:\n{prompt}"

    try:
        from google import genai
        client = genai.Client(api_key=gemini_key)
        
        # Execute synchronous Gemini call in background thread so asyncio event loop is not blocked
        def _call_gemini():
            return client.models.generate_content(
                model="gemini-2.5-flash",
                contents=full_prompt
            )

        response = await asyncio.to_thread(_call_gemini)

        if response and response.text:
            cleaned_text = response.text.strip()
            cleaned_text = re.sub(r'^```json\s*', '', cleaned_text)
            cleaned_text = re.sub(r'^```\s*', '', cleaned_text)
            cleaned_text = re.sub(r'\s*```$', '', cleaned_text).strip()
            
            # Find JSON object bounds
            start_idx = cleaned_text.find('{')
            end_idx = cleaned_text.rfind('}')
            if start_idx != -1 and end_idx != -1:
                cleaned_text = cleaned_text[start_idx:end_idx+1]
                
            return json.loads(cleaned_text)

    except Exception as err:
        logger.error(f"Gemini API coding reasoning failed: {err}")
        return None


class CodingAgentExecutor(AgentExecutor):
    """
    A2A Agent Executor for the Coding Specialist Agent.
    Manages A2A Task lifecycle and delivers structured CodingTaskResult artifacts.
    """

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task_id = context.task_id or "default-coding-task"
        logger.info(f"Starting Coding Specialist Agent execution for Task ID: {task_id}")

        # Step 1: Enqueue initial Task object (REQUIRED by A2A Protocol before events)
        initial_task = Task(
            id=task_id,
            context_id=context.context_id,
            status=TaskStatus(state=TaskState.TASK_STATE_WORKING)
        )
        await event_queue.enqueue_event(initial_task)

        try:
            user_prompt = context.get_user_input()
            metadata = context.metadata
            logger.info(f"Task {task_id} User Prompt: '{user_prompt[:150]}...'")

            # Determine task category and language
            task_type = metadata.get("task_type") or detect_task_category(user_prompt)
            language = metadata.get("language") or detect_programming_language(user_prompt)

            logger.info(f"Task {task_id} Category: '{task_type}', Language: '{language}'")

            # Select system prompt
            prompt_map = {
                "code-debugging": CODE_DEBUGGING_PROMPT,
                "code-generation": CODE_GENERATION_PROMPT,
                "code-review": CODE_REVIEW_PROMPT,
                "code-explanation": CODE_EXPLANATION_PROMPT,
                "algorithm-analysis": ALGORITHM_ANALYSIS_PROMPT
            }
            system_instruction = prompt_map.get(task_type, CODE_GENERATION_PROMPT)

            # Query Gemini LLM
            llm_result = await query_llm_for_coding_task(user_prompt, system_instruction)

            # Build result object
            if llm_result and isinstance(llm_result, dict):
                analysis_text = llm_result.get("analysis", "Coding analysis completed.")
                solution_text = llm_result.get("solution")
                corrected_code = llm_result.get("corrected_code")

                issues_raw = llm_result.get("issues", [])
                issues_list = []
                if isinstance(issues_raw, list):
                    for item in issues_raw:
                        if isinstance(item, dict):
                            issues_list.append(
                                CodeIssue(
                                    description=item.get("description", "Code issue"),
                                    location=item.get("location"),
                                    severity=item.get("severity", "medium")
                                )
                            )

                comp_raw = llm_result.get("complexity", {})
                complexity_info = None
                if isinstance(comp_raw, dict) and comp_raw.get("time"):
                    complexity_info = ComplexityInfo(
                        time=comp_raw.get("time", "O(1)"),
                        space=comp_raw.get("space", "O(1)")
                    )

                result_model = CodingTaskResult(
                    task_type=task_type,
                    language=language,
                    analysis=analysis_text,
                    issues=issues_list,
                    solution=solution_text,
                    corrected_code=corrected_code,
                    complexity=complexity_info
                )
            else:
                # Fallback when LLM API key is unset or unavailable
                current_request = extract_current_request(user_prompt)
                analysis = analyze_code_structure(current_request, language)
                if task_type == "code-generation" and "def " not in current_request:
                    result_model = CodingTaskResult(
                        task_type=task_type,
                        language=language,
                        analysis=(
                            f"Code generation for {language} is unavailable because no LLM API key "
                            "(GEMINI_API_KEY) is configured. Configure GEMINI_API_KEY to generate code."
                        ),
                        solution=(
                            "Set GEMINI_API_KEY in your local environment and retry the request "
                            f"to generate {language} code."
                        ),
                        corrected_code=None,
                        complexity=None
                    )
                else:
                    result_model = CodingTaskResult(
                        task_type=task_type,
                        language=language,
                        analysis=(
                            f"Static analysis only (GEMINI_API_KEY is not configured) for {language} "
                            f"input ({analysis.get('line_count', 0)} lines). "
                            f"Functions found: {analysis.get('functions', [])}"
                        ),
                        solution=(
                            "Static structure analysis completed; configure GEMINI_API_KEY "
                            "for full AI reasoning."
                        ),
                        corrected_code=current_request if "def " in current_request else None,
                        complexity=ComplexityInfo(time="O(n)", space="O(1)")
                    )

            # Optional: Execute Python code safely in sandbox if python code is present
            if language == "python" and result_model.corrected_code:
                # Perform sandboxed test execution
                success, stdout, stderr, test_results = execute_python_code_safely(result_model.corrected_code)
                if test_results:
                    result_model.tests = test_results

            # Convert result model to JSON payload
            json_payload = result_model.model_dump_json(indent=2)

            # Step 2: Construct A2A Artifact
            artifact = Artifact(
                artifact_id=f"art-{task_id}",
                name="coding_task_results",
                description=f"Structured coding task result for '{task_type}' in {language}",
                parts=[
                    Part(
                        media_type="application/json",
                        text=json_payload
                    )
                ]
            )

            # Step 3: Emit TaskArtifactUpdateEvent
            await event_queue.enqueue_event(
                TaskArtifactUpdateEvent(
                    task_id=task_id,
                    artifact=artifact
                )
            )

            # Step 4: Emit TaskStatusUpdateEvent -> COMPLETED
            logger.info(f"Task {task_id} successfully completed. Category: {task_type}")
            await event_queue.enqueue_event(
                TaskStatusUpdateEvent(
                    task_id=task_id,
                    status=TaskStatus(state=TaskState.TASK_STATE_COMPLETED)
                )
            )

        except Exception as exc:
            logger.exception(f"Unhandled error during coding task {task_id} execution: {exc}")
            err_result = CodingTaskResult(
                task_type="code-generation",
                language="python",
                analysis="Failed to process coding request.",
                error=str(exc)
            )
            artifact = Artifact(
                artifact_id=f"art-{task_id}",
                name="coding_task_results",
                parts=[Part(media_type="application/json", text=err_result.model_dump_json())]
            )
            await event_queue.enqueue_event(TaskArtifactUpdateEvent(task_id=task_id, artifact=artifact))
            await event_queue.enqueue_event(
                TaskStatusUpdateEvent(
                    task_id=task_id,
                    status=TaskStatus(state=TaskState.TASK_STATE_FAILED)
                )
            )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        task_id = context.task_id or "default-coding-task"
        logger.info(f"Cancelling Coding Task ID: {task_id}")
        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=task_id,
                status=TaskStatus(state=TaskState.TASK_STATE_CANCELED)
            )
        )
