"""Offline tests for simulated weather disclosure and upstream provider failures."""

import json
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from a2a.types import TaskArtifactUpdateEvent, TaskState, TaskStatusUpdateEvent

from orchestrator.formatter import format_orchestration_response
from src.models import SearchRequestParams
from src.search_service import search_papers
from weather_agent.agent import WeatherAgentExecutor


class _RecordingEventQueue:
    def __init__(self):
        self.events = []

    async def enqueue_event(self, event) -> None:
        self.events.append(event)


class _FakeRequestContext:
    def __init__(self, user_input: str, task_id: str = "weather-task-1"):
        self._user_input = user_input
        self.task_id = task_id
        self.context_id = "ctx-weather-1"

    def get_user_input(self) -> str:
        return self._user_input


class WeatherDisclosureTests(IsolatedAsyncioTestCase):
    async def test_weather_response_marks_simulated_data_in_artifact_and_markdown(self):
        queue = _RecordingEventQueue()
        executor = WeatherAgentExecutor()

        await executor.execute(_FakeRequestContext("what is the weather in London?"), queue)

        artifact_event = next(e for e in queue.events if isinstance(e, TaskArtifactUpdateEvent))
        payload = json.loads(artifact_event.artifact.parts[0].text)

        self.assertTrue(payload["simulated"])
        self.assertEqual(payload["data_source"], "simulated")
        self.assertIn("simulated", payload["forecast"].lower())

        intent = SimpleNamespace(capability="weather-information", mode="coding", topic="London")
        markdown = format_orchestration_response("what is the weather in London?", intent, payload)
        self.assertIn("Simulated Data", markdown)
        self.assertIn("simulated", markdown.lower())

        status_events = [e for e in queue.events if isinstance(e, TaskStatusUpdateEvent)]
        self.assertEqual(status_events[-1].status.state, TaskState.TASK_STATE_COMPLETED)

    async def test_weather_executor_emits_failed_state_on_exception(self):
        queue = _RecordingEventQueue()
        executor = WeatherAgentExecutor()

        with patch("weather_agent.agent.extract_location", side_effect=RuntimeError("boom")):
            await executor.execute(_FakeRequestContext("weather in Paris"), queue)

        artifact_event = next(e for e in queue.events if isinstance(e, TaskArtifactUpdateEvent))
        payload = json.loads(artifact_event.artifact.parts[0].text)

        self.assertFalse(payload["simulated"])
        self.assertEqual(payload["data_source"], "error")
        self.assertEqual(payload["error"], "boom")

        status_events = [e for e in queue.events if isinstance(e, TaskStatusUpdateEvent)]
        self.assertEqual(status_events[-1].status.state, TaskState.TASK_STATE_FAILED)


class PaperProviderFailureTests(IsolatedAsyncioTestCase):
    async def test_semantic_scholar_failure_falls_back_to_arxiv(self):
        arxiv_item = {
            "title": "Fallback Paper",
            "authors": ["A. Researcher"],
            "year": 2025,
            "citation_count": None,
            "venue": "arXiv Preprint",
            "url": "https://arxiv.org/abs/2501.00001",
            "abstract": "Fallback abstract.",
            "source": "arXiv",
        }
        params = SearchRequestParams(query="transformers", mode="famous", limit=1)

        with (
            patch(
                "src.search_service.search_semantic_scholar",
                new=AsyncMock(side_effect=RuntimeError("Semantic Scholar API rate limit encountered.")),
            ),
            patch("src.search_service.search_arxiv", new=AsyncMock(return_value=[arxiv_item])),
            patch("src.search_service.summarize_abstract", new=AsyncMock(return_value="Short summary.")),
        ):
            result = await search_papers(params)

        self.assertIsNone(result.error)
        self.assertEqual(result.total_found, 1)
        self.assertEqual(result.papers[0].source, "arXiv")

    async def test_arxiv_failure_falls_back_to_semantic_scholar(self):
        ss_item = {
            "title": "SS Fallback Paper",
            "authors": ["B. Researcher"],
            "year": 2024,
            "citation_count": 42,
            "venue": "NeurIPS",
            "url": "https://example.org/paper",
            "abstract": "Semantic Scholar abstract.",
            "source": "Semantic Scholar",
        }
        params = SearchRequestParams(query="transformers", mode="recent", limit=1)

        with (
            patch(
                "src.search_service.search_arxiv",
                new=AsyncMock(side_effect=RuntimeError("arXiv API connection timed out.")),
            ),
            patch("src.search_service.search_semantic_scholar", new=AsyncMock(return_value=[ss_item])),
            patch("src.search_service.summarize_abstract", new=AsyncMock(return_value="Short summary.")),
        ):
            result = await search_papers(params)

        self.assertIsNone(result.error)
        self.assertEqual(result.total_found, 1)
        self.assertEqual(result.papers[0].source, "Semantic Scholar")

    async def test_both_providers_failing_sets_error_message(self):
        params = SearchRequestParams(query="transformers", mode="famous", limit=1)

        with (
            patch(
                "src.search_service.search_semantic_scholar",
                new=AsyncMock(side_effect=RuntimeError("HTTP 500")),
            ),
            patch(
                "src.search_service.search_arxiv",
                new=AsyncMock(side_effect=RuntimeError("arXiv API connection timed out.")),
            ),
        ):
            result = await search_papers(params)

        self.assertEqual(result.total_found, 0)
        self.assertEqual(result.papers, [])
        self.assertIsNotNone(result.error)
        self.assertIn("Failed to retrieve papers", result.error)
