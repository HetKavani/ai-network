"""
Formatter module for converting raw A2A JSON artifact data (paper search & coding results)
into clean, readable Markdown responses for users.
"""

from typing import Dict, Any, List


def format_orchestration_response(user_query: str, parsed_intent: Any, artifact_data: Dict[str, Any]) -> str:
    """
    Formats raw JSON artifact payloads (paper search or coding agent results)
    into a clean, human-readable markdown report.
    """
    if not artifact_data:
        return f"❌ Sorry, no results were returned from the specialist agent for query: '{user_query}'."

    # 1. Handle Weather Agent Artifact Format
    if "temperature" in artifact_data or "location" in artifact_data or parsed_intent.capability == "weather-information":
        return _format_weather_result(user_query, parsed_intent, artifact_data)

    # 2. Handle Coding Agent Artifact Format
    if "task_type" in artifact_data or parsed_intent.mode == "coding" or "corrected_code" in artifact_data:
        return _format_coding_result(user_query, parsed_intent, artifact_data)

    # 3. Handle Paper Search Agent Artifact Format
    return _format_paper_search_result(user_query, parsed_intent, artifact_data)


def _format_weather_result(user_query: str, parsed_intent: Any, data: Dict[str, Any]) -> str:
    """Formats Weather Specialist Agent JSON artifact into structured Markdown."""
    location = data.get("location", parsed_intent.topic or "Requested Location")
    temp = data.get("temperature", "N/A")
    condition = data.get("condition", "N/A")
    humidity = data.get("humidity", "N/A")
    wind = data.get("wind_speed", "N/A")
    forecast = data.get("forecast", "")
    simulated = bool(data.get("simulated", False))
    data_source = data.get("data_source")
    error = data.get("error")

    lines = []
    lines.append(f"## 🌤️ Weather Forecast for: **{location.title()}**")
    if simulated:
        lines.append("\n> ⚠️ **Simulated Data**: Placeholder weather report — no live weather provider is configured.\n")
    if error:
        lines.append(f"\n> ⚠️ **Error**: {error}\n")
    lines.append(f"- **Temperature**: `{temp}`")
    lines.append(f"- **Condition**: `{condition}`")
    lines.append(f"- **Humidity**: `{humidity}`")
    lines.append(f"- **Wind Speed**: `{wind}`")
    if data_source:
        lines.append(f"- **Data Source**: `{data_source}`")
    if forecast:
        lines.append(f"\n> **Forecast Summary**: {forecast}\n")
    return "\n".join(lines)


def _format_coding_result(user_query: str, parsed_intent: Any, data: Dict[str, Any]) -> str:
    """Formats Coding Specialist Agent JSON artifact into structured Markdown."""
    task_type = data.get("task_type", parsed_intent.capability or "coding-task")
    language = data.get("language", "python")
    analysis = data.get("analysis", "")
    issues: List[dict] = data.get("issues", [])
    solution = data.get("solution")
    corrected_code = data.get("corrected_code")
    tests: List[dict] = data.get("tests", [])
    complexity = data.get("complexity", {})
    error = data.get("error")

    lines = []
    lines.append(f"## 💻 Coding Specialist Result: **{task_type.replace('-', ' ').title()}**")
    lines.append(f"- **Language**: `{language.upper()}`")
    lines.append(f"- **Capability Executed**: `{task_type}`")

    if error:
        lines.append(f"\n> ⚠️ **Error**: {error}\n")
        return "\n".join(lines)

    lines.append("\n---\n")

    # Analysis section
    if analysis:
        lines.append("### 🔍 Analysis")
        lines.append(analysis)

    # Solution section
    if solution:
        lines.append("\n### 💡 Solution Approach")
        lines.append(solution)

    # Issues section
    if issues:
        lines.append("\n### 🐛 Identified Issues")
        for i, issue in enumerate(issues, 1):
            desc = issue.get("description", "Issue")
            loc = issue.get("location")
            sev = issue.get("severity", "medium").upper()
            badge = f"[`{sev}`]"
            loc_str = f" at `{loc}`" if loc else ""
            lines.append(f"{i}. {badge} **{desc}**{loc_str}")

    # Corrected Code section
    if corrected_code:
        lines.append(f"\n### 📝 Code Implementation (`{language.lower()}`)")
        lines.append(f"```{language.lower()}\n{corrected_code}\n```")

    # Tests section
    if tests:
        lines.append("\n### 🧪 Sandboxed Test Execution")
        for idx, t in enumerate(tests, 1):
            status = "✅ PASSED" if t.get("passed") else "❌ FAILED"
            lines.append(f"- **Test #{idx}** ({status}): Input: `{t.get('input')}` | Expected: `{t.get('expected')}` | Actual: `{t.get('actual')}`")

    # Complexity section
    if isinstance(complexity, dict) and (complexity.get("time") or complexity.get("space")):
        lines.append("\n### ⚡ Complexity Analysis")
        lines.append(f"- **Time Complexity**: `{complexity.get('time', 'N/A')}`")
        lines.append(f"- **Space Complexity**: `{complexity.get('space', 'N/A')}`")

    return "\n".join(lines)


def _format_paper_search_result(user_query: str, parsed_intent: Any, data: Dict[str, Any]) -> str:
    """Formats Paper Search Agent JSON artifact into structured Markdown."""
    query = data.get("query", parsed_intent.topic)
    mode = data.get("mode", parsed_intent.mode)
    total_found = data.get("total_found", 0)
    error = data.get("error")
    papers: List[dict] = data.get("papers", [])

    lines = []
    lines.append(f"## 📚 Research Paper Results for: **{query}**")
    lines.append(f"- **Search Mode**: {mode.capitalize()} papers")
    lines.append(f"- **Total Found**: {total_found}")
    
    if error:
        lines.append(f"\n> ⚠️ **Notice**: {error}\n")

    if not papers:
        lines.append("\nNo papers matching your criteria were found.")
        return "\n".join(lines)

    lines.append("\n---\n")

    for i, paper in enumerate(papers, 1):
        title = paper.get("title", "Untitled")
        authors = ", ".join(paper.get("authors", [])) or "Unknown Authors"
        year = paper.get("year") or "N/A"
        citations = paper.get("citation_count")
        citation_str = f"{citations:,} citations" if citations is not None else "arXiv Preprint"
        source = paper.get("source", "Data Source")
        url = paper.get("url", "")
        summary = paper.get("summary", "No summary available.")

        lines.append(f"### {i}. [{title}]({url})")
        lines.append(f"**Authors**: {authors}")
        lines.append(f"**Published**: {year} | **Impact**: {citation_str} | **Source**: {source}")
        lines.append(f"\n> **AI Summary**: {summary}\n")

    return "\n".join(lines)
