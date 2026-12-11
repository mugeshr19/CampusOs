import asyncio
from datetime import date, timedelta
from typing import Any

import pytest

from app.agents.academic.agent import MAX_TOOL_ROUNDS, AcademicAgent
from app.data.models import (
    AttendanceRecord,
    AttendanceStatus,
    CalendarCategory,
    CalendarEvent,
    Course,
    TimetableEntry,
)
from app.llm.base import LLMResponse, ToolCall
from app.schemas.contracts import AgentName, AgentTask, Intent


class FakeDataSource:
    """In-memory stand-in for the DataSource protocol."""

    async def get_course(self, code: str) -> Course | None:
        if code == "CS601":
            return Course(code="CS601", name="Operating Systems", instructor="Dr. Priya Raman")
        return None

    async def get_timetable(self, day: date) -> list[TimetableEntry]:
        if day.weekday() != 0:
            return []
        from datetime import time
        return [TimetableEntry(course_code="CS601", day_of_week=0,
                               start_time=time(9, 0), end_time=time(10, 0), room="A-204")]

    async def get_attendance(self, course_code: str | None = None) -> list[AttendanceRecord]:
        return [
            AttendanceRecord(course_code="CS601", session_date=date(2026, 11, d), status=AttendanceStatus.PRESENT)
            for d in (2, 4, 9)
        ] + [AttendanceRecord(course_code="CS601", session_date=date(2026, 11, 11), status=AttendanceStatus.ABSENT)]

    async def get_calendar(self, **kwargs: Any) -> list[CalendarEvent]:
        return [CalendarEvent(title="OS internal exam", event_date=date(2026, 12, 15),
                              category=CalendarCategory.EXAM, course_code="CS601")]

    async def list_assignments(self, **kwargs: Any):
        return []

    async def close(self) -> None:
        return None


class ScriptedLLM:
    """Returns pre-written responses in order, so each test controls the model's behaviour."""

    def __init__(self, responses: list[LLMResponse]) -> None:
        self._responses = list(responses)
        self.calls: list[list[dict]] = []

    async def chat(self, messages, tools=None) -> LLMResponse:
        self.calls.append(list(messages))
        if not self._responses:
            raise AssertionError("LLM called more times than scripted")
        return self._responses.pop(0)


def _task(intent: Intent, **params: Any) -> AgentTask:
    return AgentTask(request_id="r1", agent=AgentName.ACADEMIC, intent=intent, parameters=params)


def run(coro):
    return asyncio.run(coro)


def test_timetable_question_uses_tool_and_builds_items():
    llm = ScriptedLLM([
        LLMResponse(content="", tool_calls=[ToolCall(name="get_timetable", arguments={"day": "2026-12-14"})]),
        LLMResponse(content="You have one class on Monday."),
    ])
    agent = AcademicAgent(FakeDataSource(), llm)

    payload = run(agent.handle(_task(Intent.CLASS_SCHEDULE, day="2026-12-14")))

    assert payload.summary == "You have one class on Monday."
    assert payload.items == ["09:00-10:00  CS601  room A-204"]


def test_model_without_tool_call_returns_text_only():
    llm = ScriptedLLM([LLMResponse(content="I can help with that.")])
    payload = run(AcademicAgent(FakeDataSource(), llm).handle(_task(Intent.COURSE_INFO, course_code="CS601")))

    assert payload.summary == "I can help with that."
    assert payload.items == []


def test_attendance_percentage_comes_from_code_not_model():
    llm = ScriptedLLM([
        LLMResponse(content="", tool_calls=[ToolCall(name="get_attendance", arguments={"course_code": "CS601"})]),
        LLMResponse(content="Your attendance is 90 percent."),  # model guesses wrong
    ])
    payload = run(AcademicAgent(FakeDataSource(), llm).handle(_task(Intent.ATTENDANCE)))

    # The item line is computed by code: 3 present of 4 sessions = 75.0%
    assert payload.items == ["CS601: 75.0% (3/4)"]


def test_unknown_tool_is_reported_as_error_result():
    llm = ScriptedLLM([
        LLMResponse(content="", tool_calls=[ToolCall(name="delete_everything", arguments={})]),
    ])
    with pytest.raises(ValueError):
        run(AcademicAgent(FakeDataSource(), llm).handle(_task(Intent.CLASS_SCHEDULE)))


def test_bad_arguments_are_fed_back_not_raised():
    llm = ScriptedLLM([
        LLMResponse(content="", tool_calls=[ToolCall(name="get_timetable", arguments={"wrong": "x"})]),
        LLMResponse(content="I could not find that day."),
    ])
    payload = run(AcademicAgent(FakeDataSource(), llm).handle(_task(Intent.CLASS_SCHEDULE)))

    assert payload.items == []
    # The error went back to the model as a tool message.
    tool_messages = [m for m in llm.calls[1] if m["role"] == "tool"]
    assert "bad arguments" in tool_messages[0]["content"]


def test_tool_loop_is_bounded():
    endless = [
        LLMResponse(content="", tool_calls=[ToolCall(name="get_attendance", arguments={})])
        for _ in range(MAX_TOOL_ROUNDS + 1)
    ]
    with pytest.raises(RuntimeError):
        run(AcademicAgent(FakeDataSource(), ScriptedLLM(endless)).handle(_task(Intent.ATTENDANCE)))


def test_exam_calendar_tool_returns_exam_dates():
    llm = ScriptedLLM([
        LLMResponse(content="", tool_calls=[ToolCall(name="get_exam_calendar", arguments={})]),
        LLMResponse(content="You have an exam on 15 December."),
    ])
    payload = run(AcademicAgent(FakeDataSource(), llm).handle(_task(Intent.ACADEMIC_CALENDAR)))

    assert payload.items == ["2026-12-15  OS internal exam"]