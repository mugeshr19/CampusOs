from __future__ import annotations

import json
import logging
from datetime import date

from app.agents.academic.tools import Tool, build_tools
from app.agents.base import BaseAgent
from app.data.base import DataSource
from app.llm.base import LLMClient
from app.schemas.contracts import AgentName, AgentPayload, AgentTask, Intent

logger = logging.getLogger(__name__)

MAX_TOOL_ROUNDS = 4

SYSTEM_PROMPT = """You are the Academic Agent for a college student.
You answer questions about class timetables, courses, attendance, and exam dates.
Rules:
- Always call a tool to get facts. Never invent times, rooms, dates, or percentages.
- If a tool returns nothing, say so plainly.
- Keep answers short and factual.
Today's date is {today}."""


class AcademicAgent(BaseAgent):
    name = AgentName.ACADEMIC

    def __init__(self, source: DataSource, llm: LLMClient) -> None:
        self._llm = llm
        self._tools: dict[str, Tool] = {t.name: t for t in build_tools(source)}

    async def handle(self, task: AgentTask) -> AgentPayload:
        messages: list[dict] = [
            {"role": "system", "content": SYSTEM_PROMPT.format(today=date.today().isoformat())},
            {"role": "user", "content": _describe_task(task)},
        ]
        schemas = [t.to_ollama_schema() for t in self._tools.values()]

        items: list[str] = []
        for _ in range(MAX_TOOL_ROUNDS):
            response = await self._llm.chat(messages, tools=schemas)

            if not response.tool_calls:
                return AgentPayload(
                    summary=response.content.strip() or "No information found.",
                    items=items,
                )

            messages.append({
                "role": "assistant",
                "content": response.content or "",
                "tool_calls": [
                    {"function": {"name": c.name, "arguments": c.arguments}}
                    for c in response.tool_calls
                ],
            })

            for call in response.tool_calls:
                result = await self._run_tool(call.name, call.arguments)
                items.extend(_to_items(call.name, result))
                messages.append({
                    "role": "tool",
                    "content": json.dumps(result, default=str),
                })

        raise RuntimeError(f"academic agent exceeded {MAX_TOOL_ROUNDS} tool rounds")

    async def _run_tool(self, name: str, arguments: dict) -> object:
        tool = self._tools.get(name)
        if tool is None:
            raise ValueError(f"model requested unknown tool '{name}'")
        try:
            return await tool.run(**arguments)
        except TypeError as exc:
            # The model passed wrong or missing arguments. Report it back so the model can retry.
            return {"error": f"bad arguments for {name}: {exc}"}
        except ValueError as exc:
            return {"error": str(exc)}


def _describe_task(task: AgentTask) -> str:
    if task.intent is Intent.CLASS_SCHEDULE:
        day = task.parameters.get("day", "today")
        return f"What classes do I have {day}?"
    if task.intent is Intent.ATTENDANCE:
        return "What is my attendance?"
    if task.intent is Intent.ACADEMIC_CALENDAR:
        return "What exams are coming up?"
    if task.intent is Intent.COURSE_INFO:
        return f"Tell me about course {task.parameters.get('course_code', '')}."
    return task.parameters.get("question", "Help me with my academic schedule.")


def _to_items(tool_name: str, result: object) -> list[str]:
    """Turn tool results into readable lines. Done in code, so the model cannot alter them."""
    if isinstance(result, dict) and "error" in result:
        return []
    if tool_name == "get_timetable" and isinstance(result, list):
        return [f"{r['start']}-{r['end']}  {r['course_code']}  room {r['room']}" for r in result]
    if tool_name == "get_attendance" and isinstance(result, list):
        return [
            f"{r['course_code']}: {r['percentage']}% ({r['attended']}/{r['total_sessions'] - r['excused']})"
            if r["percentage"] is not None else f"{r['course_code']}: all sessions excused"
            for r in result
        ]
    if tool_name == "get_exam_calendar" and isinstance(result, list):
        return [f"{r['date']}  {r['title']}" for r in result]
    if tool_name == "get_course_info" and isinstance(result, dict):
        return [f"{result['code']}: {result['name']} ({result['instructor']})"]
    return []