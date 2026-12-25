"""
A2A Weather Specialist Agent implementation.
Defines AgentCard for weather-specialist-agent and implements WeatherAgentExecutor.
"""

import os
import re
import json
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

from weather_agent.models import WeatherTaskResult

logger = logging.getLogger("weather_agent.agent")


def build_weather_agent_card(host_url: str = "http://localhost:8004") -> AgentCard:
    """Constructs official A2A Agent Card for Weather Specialist Agent."""
    return AgentCard(
        name="weather-specialist-agent",
        description="AI specialist for weather information, current temperature, forecasts, and climate reports.",
        version="1.0.0",
        capabilities=AgentCapabilities(
            streaming=False,
            push_notifications=False
        ),
        supported_interfaces=[
            AgentInterface(protocol_binding="JSONRPC", url=f"{host_url}/rpc"),
            AgentInterface(protocol_binding="HTTP_JSON", url=f"{host_url}")
        ],
        skills=[
            AgentSkill(
                id="weather-information",
                name="Weather Information",
                description="Fetch weather forecasts, current temperature, precipitation, and climate info.",
                tags=["weather-information", "weather", "forecast", "climate"]
            )
        ]
    )


def extract_location(user_prompt: str) -> str:
    """Extracts city/location name from prompt."""
    prompt_clean = re.sub(r'[^\w\s]', '', user_prompt)
    prompt_lower = prompt_clean.lower()
    match = re.search(r'\b(?:in|at|for)\s+([a-zA-Z\s]+)', prompt_lower)
    if match:
        loc = match.group(1).strip()
        loc = re.sub(r'\b(forecast|weather|today|now|tomorrow|tonight|temperature|celsius|fahrenheit|whats|what|is|the|like|in|at|for)\b', '', loc).strip()
        if loc:
            return loc.title()

    # Fallback: clean all weather/stop words from the prompt
    cleaned = re.sub(r'\b(forecast|weather|today|now|tomorrow|tonight|temperature|celsius|fahrenheit|whats|what|is|the|like|in|at|for|please|tell|me|about|how)\b', '', prompt_lower).strip()
    if cleaned:
        return cleaned.title()

    return "San Francisco"


class WeatherAgentExecutor(AgentExecutor):
    """A2A Executor for Weather Specialist Agent."""

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task_id = context.task_id or "default-weather-task"
        logger.info(f"Starting Weather Specialist Agent execution for Task ID: {task_id}")

        # Step 1: Enqueue initial Task object (REQUIRED by A2A Protocol)
        initial_task = Task(
            id=task_id,
            context_id=context.context_id,
            status=TaskStatus(state=TaskState.TASK_STATE_WORKING)
        )
        await event_queue.enqueue_event(initial_task)

        try:
            user_prompt = context.get_user_input()
            location = extract_location(user_prompt)

            logger.info(f"Task {task_id} User Prompt: '{user_prompt}', Extracted Location: '{location}'")

            result_model = WeatherTaskResult(
                location=location,
                temperature="22°C / 72°F",
                condition="Partly Cloudy",
                humidity="48%",
                wind_speed="14 km/h",
                forecast=(
                    f"Simulated forecast for {location}: clear skies expected with "
                    "pleasant temperatures throughout the day (no live weather API configured)."
                ),
                simulated=True,
                data_source="simulated"
            )

            json_payload = result_model.model_dump_json(indent=2)

            # Step 2: Construct A2A Artifact
            artifact = Artifact(
                artifact_id=f"art-{task_id}",
                name="weather_report",
                description=f"Weather report for {location}",
                parts=[Part(media_type="application/json", text=json_payload)]
            )

            # Step 3: Emit TaskArtifactUpdateEvent
            await event_queue.enqueue_event(TaskArtifactUpdateEvent(task_id=task_id, artifact=artifact))

            # Step 4: Emit TaskStatusUpdateEvent -> COMPLETED
            logger.info(f"Task {task_id} completed successfully for location: {location}")
            await event_queue.enqueue_event(
                TaskStatusUpdateEvent(
                    task_id=task_id,
                    status=TaskStatus(state=TaskState.TASK_STATE_COMPLETED)
                )
            )

        except Exception as exc:
            logger.exception(f"Error executing weather task {task_id}: {exc}")
            err_model = WeatherTaskResult(
                location="Unknown",
                temperature="N/A",
                condition="Error",
                forecast="Failed to retrieve weather information.",
                simulated=False,
                data_source="error",
                error=str(exc)
            )
            artifact = Artifact(
                artifact_id=f"art-{task_id}",
                name="weather_report",
                parts=[Part(media_type="application/json", text=err_model.model_dump_json())]
            )
            await event_queue.enqueue_event(TaskArtifactUpdateEvent(task_id=task_id, artifact=artifact))
            await event_queue.enqueue_event(
                TaskStatusUpdateEvent(
                    task_id=task_id,
                    status=TaskStatus(state=TaskState.TASK_STATE_FAILED)
                )
            )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        task_id = context.task_id or "default-weather-task"
        logger.info(f"Cancelling Weather Task ID: {task_id}")
        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=task_id,
                status=TaskStatus(state=TaskState.TASK_STATE_CANCELED)
            )
        )
