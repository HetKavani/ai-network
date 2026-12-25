"""Offline regression tests for coding language detection and keyless fallback (issue #12)."""

import json
import os
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from a2a.types import TaskArtifactUpdateEvent, TaskState, TaskStatusUpdateEvent

from coding_agent.agent import (
    CodingAgentExecutor,
    detect_programming_language,
    detect_task_category,
)
from orchestrator.context_manager import ConversationContext, format_context_for_agent


class _RecordingEventQueue:
    def __init__(self):
        self.events = []

    async def enqueue_event(self, event) -> None:
        self.events.append(event)


class _FakeRequestContext:
    def __init__(self, user_input: str, metadata=None, task_id: str = "task-1"):
        self._user_input = user_input
        self.metadata = metadata or {}
        self.task_id = task_id
        self.context_id = "ctx-1"

    def get_user_input(self) -> str:
        return self._user_input


class CodingLanguageAndFallbackTests(IsolatedAsyncioTestCase):
    def test_explicit_python_overrides_cpp_in_conversation_context(self):
        history = (
            "Assistant: You can ask follow-up questions like "
            "'What is its time complexity?' or 'Now convert it to C++'."
        )
        ctx = ConversationContext(formatted_history=history, turns_count=1)
        wrapped = format_context_for_agent(
            "Write a Python function to check if a number is prime",
            ctx,
        )

        self.assertEqual(detect_programming_language(wrapped), "python")
        self.assertEqual(detect_task_category(wrapped), "code-generation")

    def test_word_boundary_matching_avoids_substring_false_positives(self):
        self.assertEqual(detect_programming_language("copy this happy text"), "python")
        self.assertEqual(detect_programming_language("write a cpp helper"), "cpp")
        self.assertEqual(detect_programming_language("write a C++ helper"), "cpp")
        self.assertEqual(detect_programming_language("write a Java class"), "java")
        self.assertEqual(detect_programming_language("write a JavaScript function"), "javascript")

    async def test_keyless_coding_generation_preserves_python_and_explains_unavailable(self):
        history = (
            "Assistant: Try asking 'Now convert it to C++' after generating code."
        )
        ctx = ConversationContext(formatted_history=history, turns_count=1)
        wrapped = format_context_for_agent(
            "Write a Python function to check if a number is prime",
            ctx,
        )

        queue = _RecordingEventQueue()
        executor = CodingAgentExecutor()

        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
            await executor.execute(_FakeRequestContext(wrapped), queue)

        artifact_event = next(e for e in queue.events if isinstance(e, TaskArtifactUpdateEvent))
        payload = json.loads(artifact_event.artifact.parts[0].text)

        self.assertEqual(payload["task_type"], "code-generation")
        self.assertEqual(payload["language"], "python")
        self.assertIsNone(payload["corrected_code"])
        self.assertIn("GEMINI_API_KEY", payload["analysis"])
        self.assertIn("unavailable", payload["analysis"].lower())

        status_events = [e for e in queue.events if isinstance(e, TaskStatusUpdateEvent)]
        self.assertEqual(status_events[-1].status.state, TaskState.TASK_STATE_COMPLETED)

    async def test_keyless_static_analysis_runs_for_submitted_python_snippet(self):
        snippet = "def add(a, b):\n    return a + b"
        queue = _RecordingEventQueue()
        executor = CodingAgentExecutor()

        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
            await executor.execute(_FakeRequestContext(snippet), queue)

        artifact_event = next(e for e in queue.events if isinstance(e, TaskArtifactUpdateEvent))
        payload = json.loads(artifact_event.artifact.parts[0].text)

        self.assertEqual(payload["language"], "python")
        self.assertIn("Static analysis only", payload["analysis"])
        self.assertIn("add", payload["analysis"])
